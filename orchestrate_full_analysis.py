import os
from pathlib import Path
import re
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Import modular components
from youtube_downloader import download_youtube_video, extract_video_id
from video_transcription import transcribe_with_whisper
from frame_analysis import process_video_frames
from youtube_analytics import fetch_analytics
from retention_analyzer import run_retention_analysis

# --- CONFIG ---
DOWNLOADS_DIR = "downloads"
OUTPUTS_DIR = "outputs"
TOKENS_DIR = "tokens"
WHISPER_MODEL = "small"
GPT_MODEL = "gpt-4-turbo"

def orchestrate_analysis(url):
    """
    Orchestrate the full analysis process for a YouTube video.
    
    Args:
        url: YouTube video URL
    """
    # Create necessary directories
    os.makedirs(DOWNLOADS_DIR, exist_ok=True)
    os.makedirs(OUTPUTS_DIR, exist_ok=True)
    os.makedirs(TOKENS_DIR, exist_ok=True)
    
    print(f"Starting analysis for: {url}")
    
    # Step 1: Download the video
    print("\n== Step 1: Downloading video ==")
    video_path = download_youtube_video(url, DOWNLOADS_DIR)
    video_name = Path(video_path).stem
    
    # Create output directory for this video
    video_output_dir = os.path.join(OUTPUTS_DIR, video_name)
    os.makedirs(video_output_dir, exist_ok=True)
    
    # Step 2: Transcribe the video
    print("\n== Step 2: Transcribing video ==")
    transcribe_with_whisper(video_path, video_output_dir, WHISPER_MODEL)
    
    # Step 3: Extract and analyze frames
    print("\n== Step 3: Analyzing video frames ==")
    frame_analysis_path = process_video_frames(video_path, video_output_dir, video_name)
    print(f"Frame analysis saved to: {frame_analysis_path}")
    
    # Step 4: Get YouTube analytics
    print("\n== Step 4: Fetching YouTube analytics ==")
    video_id = extract_video_id(url)
    print(f"Video ID: {video_id}")
    
    retention_path, _ = fetch_analytics(video_id, video_output_dir, video_name, TOKENS_DIR)
    
    # Step 5: Run GPT-4 retention analysis
    print("\n== Step 5: Running retention analysis ==")
    analysis_report = run_retention_analysis(video_output_dir, video_name, GPT_MODEL)
    
    print("\n== Analysis complete! ==")
    print(f"All results saved to: {video_output_dir}")
    print(f"Final analysis report: {analysis_report}")
    
    return video_output_dir

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="YouTube Content Analysis Pipeline")
    parser.add_argument("--url", help="YouTube URL to analyze")
    
    args = parser.parse_args()
    
    # If URL provided via command line, use that
    if args.url:
        url = args.url
    else:
        # Otherwise, prompt the user
        url = input("Paste your YouTube URL: ").strip()
    
    # Run the orchestration
    output_dir = orchestrate_analysis(url) 