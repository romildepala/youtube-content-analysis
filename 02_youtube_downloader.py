"""
YouTube video download module.
Handles downloading videos from YouTube and extracting metadata.
"""

import os
import re
from pathlib import Path
import yt_dlp
from datetime import datetime

# Import our authentication module
from 01_authentication import authenticate_youtube_service

def extract_video_id(url):
    """
    Extract the YouTube video ID from a URL.
    
    Args:
        url: YouTube URL
        
    Returns:
        Video ID string
    """
    match = re.search(r"(?:v=|youtu.be/|shorts/)([\w-]{11})", url)
    if match:
        return match.group(1)
    raise ValueError("Could not extract video ID from URL.")

def download_youtube_video(url, output_path="downloads", format="mp4"):
    """
    Download a YouTube video using yt-dlp.
    
    Args:
        url: YouTube URL
        output_path: Directory to save the downloaded video
        format: Video format (mp4, webm, etc.)
        
    Returns:
        Path to the downloaded video file
    """
    os.makedirs(output_path, exist_ok=True)
    
    # Different options based on requested format
    if format.lower() == "mp4":
        ydl_opts = {
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/mp4',
            'outtmpl': f'{output_path}/%(title)s.%(ext)s',
            'merge_output_format': 'mp4',
            'quiet': False,
            'no_warnings': False
        }
    else:
        ydl_opts = {
            'format': f'best[ext={format}]/best',
            'outtmpl': f'{output_path}/%(title)s.%(ext)s',
            'quiet': False
        }
    
    try:
        print(f"Downloading video from {url}...")
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        
        # Find the downloaded file (most recent file in the output directory)
        video_files = list(Path(output_path).glob(f'*.{format}'))
        if not video_files:
            raise FileNotFoundError(f"No {format} file found after download.")
        
        out_file = max(video_files, key=os.path.getctime)
        print(f"Downloaded: {out_file}")
        return str(out_file)
    
    except Exception as e:
        print(f"Error downloading video: {e}")
        raise

def get_video_metadata(video_id):
    """
    Get metadata for a YouTube video using the YouTube Data API.
    
    Args:
        video_id: YouTube video ID
        
    Returns:
        Dictionary with video metadata
    """
    youtube_service = authenticate_youtube_service("youtube", "v3")
    
    # Get video details
    request = youtube_service.videos().list(
        part="snippet,contentDetails,statistics",
        id=video_id
    )
    response = request.execute()
    
    if not response["items"]:
        raise ValueError(f"No video found with ID: {video_id}")
    
    video_data = response["items"][0]
    
    # Extract and format key information
    snippet = video_data["snippet"]
    content_details = video_data["contentDetails"]
    statistics = video_data.get("statistics", {})
    
    # Parse ISO 8601 duration format
    duration_str = content_details["duration"]
    # Remove PT prefix and process the time components
    duration_str = duration_str[2:]  # Remove "PT"
    
    hours = 0
    minutes = 0
    seconds = 0
    
    # Extract hours, minutes, seconds
    if "H" in duration_str:
        hours, duration_str = duration_str.split("H")
        hours = int(hours)
    if "M" in duration_str:
        minutes, duration_str = duration_str.split("M")
        minutes = int(minutes)
    if "S" in duration_str:
        seconds = int(duration_str.replace("S", ""))
    
    # Calculate total seconds
    total_seconds = hours * 3600 + minutes * 60 + seconds
    
    metadata = {
        "title": snippet["title"],
        "description": snippet["description"],
        "channel_id": snippet["channelId"],
        "channel_title": snippet["channelTitle"],
        "publish_date": snippet["publishedAt"],
        "tags": snippet.get("tags", []),
        "duration": {
            "iso8601": content_details["duration"],
            "hours": hours,
            "minutes": minutes,
            "seconds": seconds,
            "total_seconds": total_seconds
        },
        "statistics": {
            "views": int(statistics.get("viewCount", 0)),
            "likes": int(statistics.get("likeCount", 0)),
            "comments": int(statistics.get("commentCount", 0))
        }
    }
    
    return metadata

if __name__ == "__main__":
    import argparse
    import json
    
    parser = argparse.ArgumentParser(description="Download and get metadata for YouTube videos")
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument("--output_path", default="downloads", help="Directory to save the video")
    parser.add_argument("--format", default="mp4", help="Video format (mp4, webm, etc.)")
    parser.add_argument("--metadata_only", action="store_true", help="Only fetch metadata without downloading")
    
    args = parser.parse_args()
    
    # Extract video ID
    video_id = extract_video_id(args.url)
    print(f"Video ID: {video_id}")
    
    # Get metadata
    print("Fetching video metadata...")
    metadata = get_video_metadata(video_id)
    
    # Save metadata to file
    os.makedirs(args.output_path, exist_ok=True)
    metadata_file = os.path.join(args.output_path, f"{video_id}_metadata.json")
    with open(metadata_file, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    print(f"Metadata saved to: {metadata_file}")
    
    # Print basic info
    print(f"\nVideo: {metadata['title']}")
    print(f"Channel: {metadata['channel_title']}")
    print(f"Duration: {metadata['duration']['hours']}h {metadata['duration']['minutes']}m {metadata['duration']['seconds']}s")
    print(f"Views: {metadata['statistics']['views']:,}")
    
    # Download video if requested
    if not args.metadata_only:
        video_path = download_youtube_video(args.url, args.output_path, args.format)
        print(f"\nVideo saved to: {video_path}") 