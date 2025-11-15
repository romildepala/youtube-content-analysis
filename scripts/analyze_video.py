#!/usr/bin/env python3
"""
YouTube Content Analyzer main script.
Orchestrates the full analysis process for a YouTube video.
"""

import os
import argparse
from pathlib import Path

# Import components from our package
from youtube_analyzer.video.downloader import download_youtube_video, extract_video_id, get_video_metadata
from youtube_analyzer.analysis.transcription import transcribe_with_whisper
from youtube_analyzer.analysis.frame_analyzer import process_video_frames
from youtube_analyzer.analysis.retention import run_retention_analysis
from youtube_analyzer.utils.helpers import ensure_directory, save_json

# Configuration
DOWNLOADS_DIR = "downloads"
OUTPUTS_DIR = "outputs"
TOKENS_DIR = "tokens"
WHISPER_MODEL = "small"
GPT_MODEL = "gpt-4-turbo"

def analyze_video(url, output_dir=OUTPUTS_DIR, downloads_dir=DOWNLOADS_DIR, 
                 whisper_model=WHISPER_MODEL, gpt_model=GPT_MODEL):
    """
    Run full analysis process for a YouTube video.
    
    Args:
        url: YouTube video URL
        output_dir: Base directory for outputs
        downloads_dir: Directory for downloaded videos
        whisper_model: Whisper model size
        gpt_model: GPT model to use
        
    Returns:
        Path to the output directory
    """
    # Create necessary directories
    ensure_directory(downloads_dir)
    ensure_directory(output_dir)
    ensure_directory(TOKENS_DIR)
    
    print(f"Starting analysis for: {url}")
    
    # Step 1: Get video metadata
    print("\n== Step 1: Getting video metadata ==")
    video_id = extract_video_id(url)
    metadata = get_video_metadata(video_id)
    
    # Create a directory for this video using the title (sanitized)
    video_name = "".join(c if c.isalnum() or c in " -_" else "_" for c in metadata["title"])
    video_name = video_name[:50]  # Limit length
    
    video_output_dir = os.path.join(output_dir, video_name)
    ensure_directory(video_output_dir)
    
    # Save metadata
    metadata_file = os.path.join(video_output_dir, f"{video_id}_metadata.json")
    save_json(metadata, metadata_file)
    
    # Step 2: Download the video
    print("\n== Step 2: Downloading video ==")
    video_path = download_youtube_video(url, downloads_dir)
    
    # Step 3: Transcribe the video
    print("\n== Step 3: Transcribing video ==")
    transcript_file, transcript_json = transcribe_with_whisper(
        video_path, video_output_dir, whisper_model)
    
    # Step 4: Extract and analyze frames
    print("\n== Step 4: Analyzing video frames ==")
    frame_analysis_path = process_video_frames(video_path, video_output_dir, video_name)
    print(f"Frame analysis saved to: {frame_analysis_path}")
    
    # Step 5: Run retention analysis
    print("\n== Step 5: Running retention analysis ==")
    analysis_report = run_retention_analysis(video_output_dir, video_name, gpt_model)
    
    print("\n== Analysis complete! ==")
    print(f"All results saved to: {video_output_dir}")
    if analysis_report:
        print(f"Final analysis report: {analysis_report}")
    
    return video_output_dir

def main():
    """Main function to parse arguments and run the analysis."""
    parser = argparse.ArgumentParser(description="YouTube Content Analysis Pipeline")
    parser.add_argument("--url", help="YouTube URL to analyze")
    parser.add_argument("--output_dir", default=OUTPUTS_DIR, help="Directory to save outputs")
    parser.add_argument("--downloads_dir", default=DOWNLOADS_DIR, help="Directory to save downloaded videos")
    parser.add_argument("--whisper_model", default=WHISPER_MODEL, choices=["tiny", "base", "small", "medium", "large"], 
                        help="Whisper model size")
    parser.add_argument("--gpt_model", default=GPT_MODEL, help="GPT model to use for analysis")
    
    args = parser.parse_args()
    
    # If URL provided via command line, use that
    if args.url:
        url = args.url
    else:
        # Otherwise, prompt the user
        url = input("Paste your YouTube URL: ").strip()
    
    # Run the analysis
    analyze_video(
        url,
        output_dir=args.output_dir,
        downloads_dir=args.downloads_dir,
        whisper_model=args.whisper_model,
        gpt_model=args.gpt_model
    )

if __name__ == "__main__":
    main() 