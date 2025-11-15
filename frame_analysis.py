import os
import re
import subprocess
import time
import base64
import io
from pathlib import Path
from PIL import Image
from openai import OpenAI

def extract_frames(video_path, output_dir, video_name):
    """
    Extracts frames from a video using ffmpeg based on video length.
    
    Sampling rate is determined as follows:
    - Videos under 60 seconds: 1 frame every 2 seconds
    - Videos 60s to 1 hour: 1 frame every X seconds, where X = video length in minutes
    - Videos over 1 hour: 1 frame every 60 seconds
    
    Args:
        video_path: Path to the video file
        output_dir: Directory to save extracted frames
        video_name: Name of the video (used for filename prefix)
        
    Returns:
        Path to the frames directory
    """
    frames_output_dir = os.path.join(output_dir, "frames")
    os.makedirs(frames_output_dir, exist_ok=True)
    
    # Get video duration using ffprobe
    duration_cmd = [
        "ffprobe", 
        "-v", "error", 
        "-show_entries", "format=duration", 
        "-of", "default=noprint_wrappers=1:nokey=1", 
        str(video_path)
    ]
    
    try:
        video_duration = float(subprocess.check_output(duration_cmd, text=True).strip())
        print(f"Video duration: {video_duration:.2f} seconds")
    except Exception as e:
        print(f"Error getting video duration: {e}")
        video_duration = 0
    
    # Calculate appropriate frame sampling rate based on duration
    if video_duration <= 0:
        # Fallback if duration cannot be determined
        frame_rate = "1/2"  # Default: 1 frame every 2 seconds
        print("Could not determine video duration. Using default 1 frame per 2 seconds.")
    elif video_duration < 60:
        # For short videos under 60 seconds: 1 frame every 2 seconds
        frame_rate = "1/2"
        print("Short video: Extracting 1 frame every 2 seconds")
    elif video_duration <= 3600:  # 1 hour
        # For medium videos: Take a frame every X seconds, where X = video length in minutes
        video_length_minutes = video_duration / 60
        
        # Interval in seconds = video length in minutes
        # For a 10-minute video, take a frame every 10 seconds
        # For a 30-minute video, take a frame every 30 seconds
        frame_interval = video_length_minutes
        
        # Ensure interval is at least 2 seconds for reasonable sampling
        frame_interval = max(2, frame_interval)
        
        frame_rate = f"1/{frame_interval}"
        
        # Calculate approximate number of frames for logging
        approx_frames = int(video_duration / frame_interval)
        
        print(f"Medium-length video: {video_length_minutes:.1f} minutes, extracting 1 frame every {frame_interval:.1f} seconds (approximately {approx_frames} frames)")
    else:
        # For very long videos: 1 frame every 60 seconds
        frame_rate = "1/60"
        print("Long video: Extracting 1 frame every 60 seconds")
    
    # Extract frames using the calculated frame rate
    frames_path_pattern = os.path.join(frames_output_dir, f"{video_name}_frame_%04d.png")
    
    # Ensure video_path is a string
    video_path_str = str(video_path)

    # Extract frames with ffmpeg using calculated frame rate
    ffmpeg_cmd = [
        "ffmpeg",
        "-i", video_path_str,
        "-vf", f"fps={frame_rate}",
        frames_path_pattern
    ]
    print(f"Running ffmpeg to extract frames: {' '.join(ffmpeg_cmd)}")
    try:
        subprocess.run(ffmpeg_cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        print(f"ffmpeg error: {e.stderr}")
        raise
    
    return frames_output_dir

def analyze_frames_with_gpt(frames_dir, output_file, video_name, product_config=None, model="gpt-4o-mini"):
    """
    Analyze extracted frames using GPT-4o mini vision capabilities.
    
    Args:
        frames_dir: Directory containing extracted frames
        output_file: Path to save the analysis results
        video_name: Name of the video being analyzed
        product_config: Optional product configuration for product placement analysis
        model: OpenAI model to use for analysis
    
    Returns:
        Path to the output file
    """
    print(f"Analyzing frames with {model}...")
    
    # Get OpenAI API key from environment
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    
    # Get all frame files sorted by number
    frame_files = sorted(
        list(Path(frames_dir).glob(f"{video_name}_frame_*.png")),
        key=lambda x: int(re.search(r'_frame_(\d+)\.png$', str(x)).group(1))
    )
    
    if not frame_files:
        print("No frames found for analysis.")
        with open(output_file, "w", encoding="utf-8") as f:
            f.write("No frames were extracted for analysis.")
        return output_file
    
    # Prepare system prompt based on whether we're doing product placement analysis
    if product_config:
        # Product placement analysis prompt
        system_prompt = f"""You are a product placement analyst. Analyze this frame for: 
1) Presence and size of {product_config.get('product_name', 'the product')} (estimate % of screen area)
2) Visual clutter score (1-10, where 1=clean, 10=very cluttered)
3) Product visibility/readability (1-10)
4) Product placement quality (1-10)

Return ONLY a JSON object with: {{"product_present": boolean, "product_size_percent": float, "clutter_score": int, "visibility_score": int, "placement_quality": int, "notes": string}}"""
    else:
        # General content analysis prompt
        system_prompt = "You are a video content analyst specializing in identifying visual elements that affect viewer engagement. Analyze what's in this frame from a YouTube video, focusing on: 1) Main visual elements, 2) Text/captions/graphics, 3) Visual composition and quality, 4) Potential issues that might cause viewer drop-off. Be concise but thorough."
    
    all_analyses = []
    
    # Process all extracted frames
    for frame_file in frame_files:
        try:
            # Extract frame number from filename for reference
            frame_num = int(re.search(r'_frame_(\d+)\.png$', str(frame_file)).group(1))
            
            # Resize image to low resolution before sending to API
            with Image.open(frame_file) as img:
                # Calculate aspect ratio
                width, height = img.size
                aspect_ratio = width / height
                
                # Resize to low resolution while maintaining aspect ratio
                if width > height:
                    new_width = 512
                    new_height = int(512 / aspect_ratio)
                else:
                    new_height = 512
                    new_width = int(512 * aspect_ratio)
                    
                # Resize image
                low_res_img = img.resize((new_width, new_height), Image.LANCZOS)
                
                # Save to temporary buffer
                img_buffer = io.BytesIO()
                low_res_img.save(img_buffer, format="PNG")
                img_buffer.seek(0)
                
                # Convert to base64
                base64_image = base64.b64encode(img_buffer.read()).decode('utf-8')
            
            # Get timestamp based on frame number and sampling rate
            timestamp_match = re.search(r'_timestamp_(\d+)s', str(frame_file))
            if timestamp_match:
                time_seconds = int(timestamp_match.group(1))
            else:
                # Fallback to frame number if timestamp not in filename
                time_seconds = frame_num
            
            # Prepare user message based on analysis type
            if product_config:
                user_message = f"This is frame #{frame_num} at approximately {time_seconds} seconds. Look for {product_config.get('product_name', 'the product')} and analyze its placement effectiveness."
            else:
                user_message = f"This is frame #{frame_num} at approximately {time_seconds} seconds into the video. Analyze what's shown and how it might impact viewer engagement."
            
            # Call OpenAI API with the image
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": user_message},
                            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64_image}"}}
                        ]
                    }
                ],
                max_tokens=300
            )
            
            # Extract the analysis
            analysis = response.choices[0].message.content
            
            # Add to results
            all_analyses.append(f"--- Frame: {frame_file.name} (Time: {time_seconds}s) ---\n{analysis}\n")
            
            # Add a small delay to avoid rate limits
            time.sleep(0.5)
            
            print(f"Analyzed frame {frame_num} at {time_seconds}s")
            
        except Exception as e:
            print(f"Error analyzing frame {frame_file}: {e}")
            all_analyses.append(f"--- Frame: {frame_file.name} ---\nError during analysis: {str(e)}\n")
    
    # Write all analyses to file
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n\n".join(all_analyses))
    
    print(f"Frame analysis with {model} saved to: {output_file}")
    return output_file

def process_video_frames(video_path, output_dir, video_name, product_config=None, max_duration=None):
    """
    Extract frames from video and analyze them with GPT-4o mini.
    This is the main function that handles the full process.
    
    Args:
        video_path: Path to the video file
        output_dir: Base directory for outputs
        video_name: Name of the video
        product_config: Optional product configuration for product placement analysis
        max_duration: Optional maximum duration to analyze (for testing)
        
    Returns:
        Path to the analysis output file
    """
    # Step 1: Extract frames from video
    frames_dir = extract_frames(video_path, output_dir, video_name)
    
    # Step 2: Analyze frames with GPT
    analysis_output_file = os.path.join(output_dir, f"{video_name}_frame_analysis.txt")
    return analyze_frames_with_gpt(frames_dir, analysis_output_file, video_name, product_config)

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Extract and analyze video frames using GPT-4o mini")
    parser.add_argument("video_path", help="Path to the video file")
    parser.add_argument("--output_dir", default="outputs", help="Directory to save outputs")
    parser.add_argument("--video_name", help="Video name (if not provided, extracted from filename)")
    
    args = parser.parse_args()
    
    # If video_name not provided, extract from filename
    if not args.video_name:
        args.video_name = os.path.basename(args.video_path).split('.')[0]
    
    # Create output directory for this video
    video_output_dir = os.path.join(args.output_dir, args.video_name)
    os.makedirs(video_output_dir, exist_ok=True)
    
    # Process the video frames
    analysis_path = process_video_frames(args.video_path, video_output_dir, args.video_name)
    print(f"Frame analysis saved to: {analysis_path}") 