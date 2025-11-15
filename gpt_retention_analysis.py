import os
import json
import re
from openai import OpenAI
from datetime import timedelta
import sys # Import sys to access command-line arguments

# Set your OpenAI API key from environment variable
# For openai>=1.0.0, use the new client interface
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# --- Get paths and model from command-line arguments ---
if len(sys.argv) < 4:
    print("Usage: python gpt_retention_analysis.py <video_output_dir> <video_name> <gpt_model>")
    sys.exit(1)

VIDEO_OUTPUT_DIR = sys.argv[1]
VIDEO_NAME = sys.argv[2]
GPT_MODEL = sys.argv[3]

RETENTION_JSON_PATH = os.path.join(VIDEO_OUTPUT_DIR, f"{VIDEO_NAME}_retention_by_ms.json")
TRANSCRIPT_JSON_PATH = os.path.join(VIDEO_OUTPUT_DIR, f"{VIDEO_NAME}.json")
OUTPUT_MD_PATH = os.path.join(VIDEO_OUTPUT_DIR, "gpt_retention_analysis.md")
# Update path to GPT frame analysis results file instead of OCR
FRAME_ANALYSIS_PATH = os.path.join(VIDEO_OUTPUT_DIR, f"{VIDEO_NAME}_frame_analysis.txt")
# --- End of argument parsing ---

CHUNK_SIZE_SECONDS = 5
TOP_N = 6

# --- Helper function to write report and exit ---
def write_report_and_exit(markdown_content):
    with open(OUTPUT_MD_PATH, "w", encoding="utf-8") as f:
        f.write("# YouTube Retention Analysis Report\n\n")
        f.write(markdown_content)
        f.write("\n")
    print(f"Done! Report saved to {OUTPUT_MD_PATH}")
    sys.exit(0)

# --- 1. Load Transcript Data & Get Video Duration ---
video_duration_s = 0
try:
    with open(TRANSCRIPT_JSON_PATH, "r", encoding="utf-8") as f:
        transcript_data = json.load(f)
    if transcript_data.get("segments"):
        video_duration_s = transcript_data["segments"][-1]["end"]
    else:
        # Fallback if segments are empty or not structured as expected, check overall duration if whisper provides it
        # For now, if no segments, we can't reliably get duration this way.
        print("Warning: Could not determine video duration from transcript segments.")
        # Attempt to find 'duration' key if whisperX or similar provides it at top level
        if 'duration' in transcript_data:
            video_duration_s = transcript_data['duration']
        else:
             write_report_and_exit("Could not determine video duration from transcript. Cannot process retention data.")
    if video_duration_s <= 0:
        write_report_and_exit("Video duration from transcript is zero or invalid. Cannot process retention data.")
except FileNotFoundError:
    write_report_and_exit(f"Transcript file not found: {TRANSCRIPT_JSON_PATH}. Cannot determine video duration.")
except Exception as e:
    write_report_and_exit(f"Error loading or parsing transcript for duration: {str(e)}")

video_duration_ms = video_duration_s * 1000

# --- 2. Load and Process Retention Data ---
processed_retention_points = []
try:
    with open(RETENTION_JSON_PATH, "r", encoding="utf-8") as f:
        raw_retention_data = json.load(f)

    column_headers_list = raw_retention_data.get("columnHeaders", [])
    retention_rows = raw_retention_data.get("rows", [])

    if not retention_rows:
        print("No retention data rows found in the JSON file.")
        # This will lead to empty chunks and a report stating no data or minimal findings
    else:
        header_names = [h['name'] for h in column_headers_list]
        try:
            elapsed_time_ratio_idx = header_names.index("elapsedVideoTimeRatio")
            audience_watch_ratio_idx = header_names.index("audienceWatchRatio")
        except ValueError:
            error_msg = "Required headers ('elapsedVideoTimeRatio' or 'audienceWatchRatio') not found in retention data."
            print(error_msg)
            write_report_and_exit(error_msg)

        for row in retention_rows:
            try:
                elapsed_ratio = row[elapsed_time_ratio_idx]
                # Ensure elapsed_ratio is float, sometimes API might return it as int like 0
                elapsed_ratio = float(elapsed_ratio)
                time_ms = elapsed_ratio * video_duration_ms
                
                watch_ratio = row[audience_watch_ratio_idx]
                # Ensure watch_ratio is float
                watch_ratio = float(watch_ratio)

                processed_retention_points.append({"time_ms": time_ms, "audienceWatchRatio": watch_ratio})
            except (IndexError, TypeError, ValueError) as e:
                print(f"Skipping retention row due to data error: {row} - {str(e)}")
                continue
        
        if not processed_retention_points and retention_rows: # All rows failed processing
             write_report_and_exit("All retention data rows failed processing. Check data format.")


except FileNotFoundError:
    print(f"Retention data file not found: {RETENTION_JSON_PATH}")
    # This will lead to empty chunks and a report stating no data
except json.JSONDecodeError:
    error_msg = f"Error decoding JSON from retention data file: {RETENTION_JSON_PATH}"
    print(error_msg)
    write_report_and_exit(error_msg)
except Exception as e: # Catch any other unexpected error during retention processing
    error_msg = f"An unexpected error occurred processing retention data: {str(e)}"
    print(error_msg)
    write_report_and_exit(error_msg)


# --- Original script logic from here, using processed_retention_points ---
# Load transcript data (again, for word extraction - this could be optimized by passing words around)
try:
    with open(TRANSCRIPT_JSON_PATH, "r", encoding="utf-8") as f: # Use utf-8
        transcript = json.load(f)
except FileNotFoundError:
    # If transcript is essential for chunk words and it's missing here (though checked for duration)
    # then we might have an issue. For now, assume it exists if duration was found.
    # Or, make get_words_in_range robust to missing transcript.
    transcript = {"segments": []} # Provide a default empty structure
    print(f"Warning: Transcript file {TRANSCRIPT_JSON_PATH} not found for word extraction. Excerpts will be empty.")


# Extract word-level timestamps from transcript
words = []
for segment in transcript.get("segments", []):
    for w in segment.get("words", []):
        words.append({
            "start": w["start"],
            "end": w["end"],
            "word": w["word"]
        })

def get_words_in_range(start_s, end_s):
    if not words: # If transcript was missing or had no words
        return "[Transcript not available for excerpt]"
    return " ".join(
        w["word"]
        for w in words
        if w["start"] < end_s and w["end"] > start_s # Ensure w["start"] and w["end"] exist
    ).strip()

# --- Begin new Frame Analysis loading and processing section ---
# Function to load and parse frame analysis data from GPT-4o mini
def load_frame_analysis_data(analysis_file_path):
    try:
        if not os.path.exists(analysis_file_path):
            print(f"Frame analysis file not found: {analysis_file_path}")
            return {}
            
        with open(analysis_file_path, 'r', encoding='utf-8') as file:
            content = file.read()
            
        # Parse frame analysis data - format looks like "--- Frame: {video_name}_frame_0001.png (Time: Xs) ---\nAnalysis content\n"
        frame_data = {}
        frame_blocks = re.split(r'---\s+Frame:\s+', content)
        
        for block in frame_blocks:
            if not block.strip():
                continue
                
            # Extract frame number, time, and analysis
            match = re.match(r'(.+?)_frame_(\d+)\.png\s+\(Time:\s+(\d+)s\)\s+---\s*\n(.*)', block, re.DOTALL)
            if match:
                frame_num = int(match.group(2))
                time_seconds = int(match.group(3))
                analysis_text = match.group(4).strip()
                
                frame_data[time_seconds * 1000] = {  # Convert to milliseconds
                    'frame_num': frame_num,
                    'analysis': analysis_text,
                    'time_ms': time_seconds * 1000
                }
        
        return frame_data
    except Exception as e:
        print(f"Error loading frame analysis data: {str(e)}")
        return {}

# Load frame analysis data
frame_analysis_data = load_frame_analysis_data(FRAME_ANALYSIS_PATH)
print(f"Loaded frame analysis data for {len(frame_analysis_data)} frames.")

# Function to get frame analysis within a time range
def get_frame_analysis_in_range(start_ms, end_ms):
    relevant_frames = []
    
    for time_ms, frame_info in frame_analysis_data.items():
        if start_ms <= time_ms < end_ms and frame_info['analysis']:
            relevant_frames.append(frame_info)
    
    # Sort by time
    relevant_frames.sort(key=lambda x: x['time_ms'])
    
    # Return formatted analysis text or empty if none found
    if not relevant_frames:
        return ""
    
    return " | ".join([
        f"Frame {f['frame_num']} ({f['time_ms']/1000:.1f}s): {f['analysis']}"
        for f in relevant_frames if f['analysis']
    ])
# --- End new frame analysis section ---

# Chunk retention data by CHUNK_SIZE_SECONDS
chunks = []
if processed_retention_points: # Use the processed data
    # Ensure processed_retention_points is sorted by time_ms if not already guaranteed
    processed_retention_points.sort(key=lambda x: x["time_ms"])
    
    max_time_ms = processed_retention_points[-1]["time_ms"]
    chunk_start = 0.0 # Start with float
    while chunk_start < max_time_ms:
        chunk_end = chunk_start + (CHUNK_SIZE_SECONDS * 1000.0)
        current_chunk_points = [ # Renamed to avoid conflict
            r for r in processed_retention_points
            if chunk_start <= r["time_ms"] < chunk_end
        ]
        
        # Convert chunk_start/end from ms to s for get_words_in_range
        chunk_words = get_words_in_range(chunk_start / 1000.0, chunk_end / 1000.0)
        
        avg_retention = (
            sum(r["audienceWatchRatio"] for r in current_chunk_points) / len(current_chunk_points)
            if current_chunk_points else None
        )
        
        # Add frame analysis within this chunk's time range
        frame_analysis = get_frame_analysis_in_range(chunk_start, chunk_end)
        
        chunks.append({
            "start_ms": chunk_start,
            "end_ms": chunk_end,
            "words": chunk_words,
            "frame_analysis": frame_analysis,  # Add frame analysis to the chunk data
            "avg_retention": avg_retention,
            "point_count": len(current_chunk_points) # For debugging
        })
        chunk_start = chunk_end
else:
    print("No processed retention points available to create chunks.")


# 1) Compute retention drops between adjacent chunks
if chunks:
    for i in range(len(chunks) - 1):
        before = chunks[i]["avg_retention"]
        after = chunks[i+1]["avg_retention"]
        
        # Handle None values for avg_retention if a chunk had no data points
        if before is not None and after is not None:
            chunks[i]["drop_pp"] = before - after
        else:
            chunks[i]["drop_pp"] = 0 # Or None, or handle as per desired logic for missing data

# 2) Sort by largest drop and take top N
drops_sorted = sorted(
    [c for c in chunks if c.get("drop_pp") is not None and c.get("avg_retention") is not None], # Ensure avg_retention was calculated
    key=lambda c: c["drop_pp"],
    reverse=True
)
top_segments = drops_sorted[:TOP_N]

# 3) Build a Markdown table of top drops
table_md = ""
if not top_segments:
    table_md = "No significant retention drops found or insufficient data to analyze drops."
    if not processed_retention_points:
        table_md = "No retention data was available to analyze."
    elif not chunks:
        table_md = "Retention data was available but could not be chunked for analysis (e.g. video too short, or no points)."

else:
    table_md = (
        "| Segment | Time Window | Drop (pp) | Transcript Text | Visual Analysis |\n"
        "|:-------:|:-----------:|:---------:|:----------------|:----------------|\n"
    )
    for idx, seg in enumerate(top_segments, start=1):
        # Format timedelta to avoid microseconds if they are all zero
        start_td = timedelta(milliseconds=seg["start_ms"])
        end_td = timedelta(milliseconds=seg["end_ms"])
        
        start_str = str(start_td).split('.')[0] if start_td.microseconds == 0 else str(start_td)[:-3] # remove last 3 for ms
        end_str = str(end_td).split('.')[0] if end_td.microseconds == 0 else str(end_td)[:-3]

        drop = round(seg["drop_pp"], 2) # Using 2 decimal places for pp
        
        # Get transcript text with length limits
        transcript_text = seg.get("words", "") # Ensure 'words' key exists
        transcript_display = (transcript_text[:80] + "…") if len(transcript_text) > 80 else transcript_text
        
        # Get frame analysis with length limits
        frame_analysis = seg.get("frame_analysis", "")
        frame_display = (frame_analysis[:150] + "…") if len(frame_analysis) > 150 else frame_analysis
        if not frame_display:
            frame_display = "*No visual analysis available*"
        
        table_md += f"| {idx} | {start_str}–{end_str} | {drop} | {transcript_display} | {frame_display} |\n"

# 4) Prepare a single prompt for high-level analysis
prompt_intro = "You are an expert in YouTube video analytics and audience engagement, with deep knowledge of both audio and visual content analysis."
if not top_segments and not processed_retention_points:
    prompt = f"""{prompt_intro}
The video analysis could not be completed because no audience retention data was available for this video.
Please provide a generic statement about the importance of audience retention for YouTube videos and suggest common reasons why retention data might be unavailable (e.g., new video, very low views, privacy settings)."""
elif not top_segments:
    prompt = f"""{prompt_intro}
Analysis of the video's audience retention data did not identify any significant drop-off points according to the defined criteria, or the video was too short / had too few data points for a detailed chunk analysis. This could indicate very stable retention or that any drops were below the threshold for being flagged.
Please provide:
- A brief interpretation of what it means if no major drop-offs are detected.
- General advice for maintaining high audience retention on YouTube.
"""
else:
    prompt = f"""{prompt_intro}
Below is a table of the top {len(top_segments)} biggest audience drop‐off moments in a video, including both what was being said (transcript) and detailed visual analysis of frames at those timestamps:

{table_md}

Please draft:
1. A "Key findings" bullet list analyzing how both audio content and visual elements may be contributing to viewer drop-off.
2. An "Interpretation" paragraph that examines the relationship between spoken content, visual presentation, and audience retention.
3. Three actionable, specific "Recommendations" to improve retention based on these drop-offs, addressing both content and visual aspects.

Note: Pay attention to how visual composition, on-screen elements, visual quality, and other factors might affect viewer engagement alongside the spoken content.
"""

# 5) Call the OpenAI API once
try:
    response = client.chat.completions.create(
        model=GPT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=700 # Increased tokens for potentially more detailed reports
    )
    report_body = response.choices[0].message.content.strip()
except Exception as e:
    report_body = f"Error calling OpenAI API: {str(e)}\nPrompt used:\n{prompt}"
    print(report_body)


# 6) Write the single, cohesive Markdown report
write_report_and_exit(report_body) 