"""
Public YouTube video metadata scraper.
Extracts detailed information from any public YouTube video using the YouTube Data API.
"""

import os
import re
import json
import requests
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from youtube_analyzer.utils.helpers import ensure_directory, save_json

# Default API key - you should replace this with your own
# Get an API key from: https://console.developers.google.com/
DEFAULT_API_KEY = os.environ.get("YOUTUBE_API_KEY", "")

def extract_video_id(url):
    """
    Extract the YouTube video ID from a URL.
    
    Args:
        url: YouTube URL
        
    Returns:
        Video ID string
    """
    if not url:
        return None
        
    # Handle both URLs and direct IDs
    if len(url) == 11 and re.match(r'^[\w-]+$', url):
        return url
        
    # Common YouTube URL patterns
    patterns = [
        r'(?:v=|/v/|^)(?P<id>[\w-]{11})',
        r'(?:youtube\.com/|youtu\.be/)(?:embed/|v/|watch\?v=|watch\?.+&v=)(?P<id>[\w-]{11})',
        r'(?:youtube\.com/|youtu\.be/)(?:shorts/|v/|embed/|user/.+/|attribution_link\?a=.+&u=/watch\?v=)(?P<id>[\w-]{11})'
    ]
    
    # Try each pattern
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group('id')
    
    # Parse with urllib as a fallback
    parsed_url = urlparse(url)
    if parsed_url.netloc in ['youtube.com', 'www.youtube.com']:
        query = parse_qs(parsed_url.query)
        if 'v' in query:
            return query['v'][0]
    
    return None

def scrape_public_video(video_url_or_id, api_key=None, output_dir=None):
    """
    Scrape metadata from a public YouTube video.
    
    Args:
        video_url_or_id: YouTube video URL or ID
        api_key: YouTube Data API key (optional)
        output_dir: Directory to save metadata (optional)
        
    Returns:
        Dictionary containing video metadata
    """
    # Extract video ID
    video_id = extract_video_id(video_url_or_id)
    if not video_id:
        raise ValueError(f"Could not extract video ID from: {video_url_or_id}")
    
    # Use provided API key or default
    api_key = api_key or DEFAULT_API_KEY
    if not api_key:
        raise ValueError("No YouTube API key provided. Please set the YOUTUBE_API_KEY environment variable or pass an API key.")
    
    # Fetch video data from the API
    url = f"https://www.googleapis.com/youtube/v3/videos?part=snippet,contentDetails,statistics&id={video_id}&key={api_key}"
    
    try:
        response = requests.get(url)
        response.raise_for_status()  # Raise exception for non-200 status codes
        data = response.json()
    except requests.exceptions.RequestException as e:
        raise ValueError(f"Error fetching video data: {e}")
    
    # Check if video data exists
    if not data.get('items'):
        raise ValueError(f"No video found with ID: {video_id}")
    
    # Extract video data
    video_data = data['items'][0]
    snippet = video_data.get('snippet', {})
    statistics = video_data.get('statistics', {})
    content_details = video_data.get('contentDetails', {})
    
    # Parse published date
    if 'publishedAt' in snippet:
        published_at = snippet['publishedAt']
        publish_datetime = datetime.fromisoformat(published_at.replace('Z', '+00:00'))
        formatted_date = publish_datetime.strftime('%Y-%m-%d %H:%M:%S UTC')
    else:
        formatted_date = "Unknown"
    
    # Extract chapters from description
    chapters = extract_chapters_from_description(snippet.get('description', ''))
    
    # Compile metadata
    metadata = {
        'video_id': video_id,
        'title': snippet.get('title', 'Unknown'),
        'published_date': formatted_date,
        'description': snippet.get('description', ''),
        'tags': snippet.get('tags', []),
        'view_count': int(statistics.get('viewCount', 0)),
        'like_count': int(statistics.get('likeCount', 0)),
        'comment_count': int(statistics.get('commentCount', 0)),
        'channel_title': snippet.get('channelTitle', ''),
        'channel_id': snippet.get('channelId', ''),
        'chapters': chapters,
        'duration': content_details.get('duration', ''),
        'definition': content_details.get('definition', '').upper(),
        'thumbnail_url': get_best_thumbnail(snippet.get('thumbnails', {}))
    }
    
    # Save to file if output directory is provided
    if output_dir:
        ensure_directory(output_dir)
        file_path = os.path.join(output_dir, f"{video_id}_metadata.json")
        save_json(metadata, file_path)
        print(f"Metadata saved to: {file_path}")
    
    return metadata

def extract_chapters_from_description(description):
    """
    Extract chapters from video description if present.
    Looks for patterns like "00:00 Introduction" or "1:23:45 Chapter Title"
    
    Args:
        description: Video description text
        
    Returns:
        List of chapter dictionaries with timestamp and title
    """
    chapters = []
    # Regular expression to find timestamps with titles
    # Matches patterns like: 00:00, 01:23, 1:23:45 followed by text
    chapter_pattern = r'((?:\d+:)?\d+:\d+)\s+(.+)'
    
    # Look for lines with timestamps
    for line in description.split('\n'):
        match = re.match(chapter_pattern, line.strip())
        if match:
            timestamp, title = match.groups()
            
            # Convert timestamp to seconds
            time_parts = timestamp.split(':')
            seconds = 0
            if len(time_parts) == 2:  # MM:SS format
                seconds = int(time_parts[0]) * 60 + int(time_parts[1])
            elif len(time_parts) == 3:  # HH:MM:SS format
                seconds = int(time_parts[0]) * 3600 + int(time_parts[1]) * 60 + int(time_parts[2])
            
            chapters.append({
                'title': title.strip(),
                'timestamp': timestamp,
                'seconds': seconds
            })
    
    # Only return if we found chapters (at least 2)
    if len(chapters) >= 2:
        return sorted(chapters, key=lambda x: x['seconds'])
    return []

def get_best_thumbnail(thumbnails):
    """
    Get the URL of the highest quality thumbnail.
    
    Args:
        thumbnails: Dictionary of thumbnails from the API
        
    Returns:
        URL of the best thumbnail, or empty string if none found
    """
    # Thumbnail quality preference order
    qualities = ['maxres', 'standard', 'high', 'medium', 'default']
    
    for quality in qualities:
        if quality in thumbnails and 'url' in thumbnails[quality]:
            return thumbnails[quality]['url']
    
    return ''

def format_metadata_summary(metadata):
    """
    Format metadata as a readable summary.
    
    Args:
        metadata: Video metadata dictionary
        
    Returns:
        Formatted string with key video information
    """
    summary = []
    summary.append(f"Title: {metadata['title']}")
    summary.append(f"Published: {metadata['published_date']}")
    summary.append(f"Channel: {metadata['channel_title']}")
    summary.append(f"Views: {metadata['view_count']:,}")
    
    if metadata.get('like_count'):
        summary.append(f"Likes: {metadata['like_count']:,}")
    
    if metadata.get('comment_count'):
        summary.append(f"Comments: {metadata['comment_count']:,}")
    
    if metadata.get('tags'):
        tags_preview = metadata['tags'][:5]
        remaining = len(metadata['tags']) - 5 if len(metadata['tags']) > 5 else 0
        summary.append(f"Tags: {', '.join(tags_preview)}" + 
                     (f" and {remaining} more..." if remaining > 0 else ""))
    
    if metadata.get('chapters'):
        summary.append("\nChapters:")
        for chapter in metadata['chapters']:
            summary.append(f"  {chapter['timestamp']} - {chapter['title']}")
    
    return "\n".join(summary)

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Scrape metadata from a public YouTube video")
    parser.add_argument("video", help="YouTube video URL or ID")
    parser.add_argument("--api_key", help="YouTube Data API key (or set YOUTUBE_API_KEY environment variable)")
    parser.add_argument("--output_dir", default="outputs/metadata", help="Directory to save metadata")
    parser.add_argument("--print_summary", action="store_true", help="Print a summary of the metadata")
    
    args = parser.parse_args()
    
    try:
        # Extract the metadata
        metadata = scrape_public_video(args.video, api_key=args.api_key, output_dir=args.output_dir)
        
        # Print summary if requested
        if args.print_summary:
            print("\n" + format_metadata_summary(metadata))
            
    except Exception as e:
        print(f"Error: {e}") 