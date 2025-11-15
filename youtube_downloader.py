import os
import yt_dlp
from pathlib import Path
import re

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
            'merge_output_format': 'mp4'
        }
    else:
        ydl_opts = {
            'format': f'best[ext={format}]/best',
            'outtmpl': f'{output_path}/%(title)s.%(ext)s'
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

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Download YouTube videos")
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument("--output_path", default="downloads", help="Directory to save the video")
    parser.add_argument("--format", default="mp4", help="Video format (mp4, webm, etc.)")
    
    args = parser.parse_args()
    
    # Download the video
    video_path = download_youtube_video(args.url, args.output_path, args.format)
    
    print(f"Video saved to: {video_path}") 