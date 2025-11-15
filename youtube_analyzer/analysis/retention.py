"""
YouTube video retention analysis module.
Analyzes retention data and correlates it with visual content and transcripts.
"""

import os
import json
import sys
from pathlib import Path
import subprocess

# Import helpers
from youtube_analyzer.utils.helpers import ensure_directory, load_json, save_json

def run_retention_analysis(video_output_dir, video_name, gpt_model="gpt-4-turbo"):
    """
    Run GPT-powered retention analysis.
    
    Args:
        video_output_dir: Directory containing video output files (transcript, retention data)
        video_name: Name of the video
        gpt_model: OpenAI model to use for analysis
        
    Returns:
        Path to the analysis report
    """
    # Full path to the output report
    output_path = os.path.join(video_output_dir, "retention_analysis.md")
    
    print(f"Running retention analysis with {gpt_model}...")
    
    # Check for required files
    retention_file = find_retention_data(video_output_dir)
    transcript_file = find_transcript_file(video_output_dir)
    frame_analysis_file = find_frame_analysis_file(video_output_dir)
    
    if not retention_file:
        print("Warning: No retention data found. Analysis will be limited.")
    
    if not transcript_file:
        print("Warning: No transcript found. Analysis will be limited.")
    
    # Prepare analysis
    retention_data = {}
    if retention_file:
        retention_data = load_json(retention_file)
    
    transcript_text = ""
    if transcript_file:
        with open(transcript_file, 'r', encoding='utf-8') as f:
            transcript_text = f.read()
    
    frame_analysis = ""
    if frame_analysis_file:
        with open(frame_analysis_file, 'r', encoding='utf-8') as f:
            frame_analysis = f.read()
    
    # Call OpenAI to analyze the data
    from openai import OpenAI
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    
    # Prepare system message
    system_msg = """
    You are a YouTube content analysis expert. Analyze the provided data:
    1. Retention data (showing where viewers drop off)
    2. Video transcript
    3. Frame analysis
    
    Identify:
    - Key points where viewer retention drops
    - Correlations between drops and visual/audio content
    - Potential improvements for future videos
    - Overall engagement assessment
    
    Format your analysis as Markdown with clear sections and bullet points.
    """
    
    # Prepare user message
    user_msg = f"""
    ## Video Details
    
    Title: {video_name}
    
    ## Retention Data
    
    ```json
    {json.dumps(retention_data, indent=2) if retention_data else "No retention data available"}
    ```
    
    ## Transcript
    
    ```
    {transcript_text[:2000] if transcript_text else "No transcript available"}
    ```
    
    ## Frame Analysis Samples
    
    ```
    {frame_analysis[:4000] if frame_analysis else "No frame analysis available"}
    ```
    
    Please provide a comprehensive analysis of this video, identifying key engagement issues and making recommendations for improvement.
    """
    
    try:
        response = client.chat.completions.create(
            model=gpt_model,
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg}
            ],
            max_tokens=2000
        )
        
        analysis = response.choices[0].message.content
        
        # Save the analysis to file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(f"# Retention Analysis for {video_name}\n\n")
            f.write(analysis)
        
        print(f"Retention analysis complete. Report saved to {output_path}")
        
    except Exception as e:
        print(f"Error during GPT analysis: {e}")
        return None
    
    return output_path

def find_retention_data(video_dir):
    """
    Find retention data file in the video directory.
    
    Args:
        video_dir: Video output directory
        
    Returns:
        Path to retention data file or None if not found
    """
    retention_files = list(Path(video_dir).glob("*retention*.json"))
    
    if retention_files:
        return str(retention_files[0])
    return None

def find_transcript_file(video_dir):
    """
    Find transcript file in the video directory.
    
    Args:
        video_dir: Video output directory
        
    Returns:
        Path to transcript file or None if not found
    """
    txt_files = list(Path(video_dir).glob("*.txt"))
    
    # Prefer files with "transcript" in the name
    for file in txt_files:
        if "transcript" in file.name.lower():
            return str(file)
    
    # Otherwise return any .txt file
    if txt_files:
        return str(txt_files[0])
    
    return None

def find_frame_analysis_file(video_dir):
    """
    Find frame analysis file in the video directory.
    
    Args:
        video_dir: Video output directory
        
    Returns:
        Path to frame analysis file or None if not found
    """
    analysis_files = list(Path(video_dir).glob("*frame_analysis*.txt"))
    
    if analysis_files:
        return str(analysis_files[0])
    return None

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Analyze YouTube video retention")
    parser.add_argument("video_output_dir", help="Directory containing video output files")
    parser.add_argument("video_name", help="Name of the video")
    parser.add_argument("--model", default="gpt-4-turbo", help="OpenAI model to use")
    
    args = parser.parse_args()
    
    # Run retention analysis
    report_path = run_retention_analysis(args.video_output_dir, args.video_name, args.model)
    
    if report_path:
        print(f"Analysis report saved to: {report_path}") 