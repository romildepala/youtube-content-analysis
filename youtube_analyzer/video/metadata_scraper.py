"""
YouTube video metadata scraper.
Extracts detailed information from YouTube videos.
"""

import os
import re
import json
from datetime import datetime
from pathlib import Path

from youtube_analyzer.auth.youtube_auth import authenticate_youtube_service
from youtube_analyzer.video.downloader import extract_video_id
from youtube_analyzer.utils.helpers import ensure_directory, save_json

def extract_metadata(video_url_or_id, output_dir=None):
    """
    Extract comprehensive metadata from a YouTube video.
    
    Args:
        video_url_or_id: YouTube video URL or ID
        output_dir: Optional directory to save metadata JSON
        
    Returns:
        Dictionary containing video metadata
    """
    # Determine if input is URL or ID
    if len(video_url_or_id) == 11 and re.match(r'^[\w-]+$', video_url_or_id):
        video_id = video_url_or_id
    else:
        video_id = extract_video_id(video_url_or_id)
    
    # Initialize YouTube API client
    youtube = authenticate_youtube_service("youtube", "v3")
    
    # Get video details
    video_response = youtube.videos().list(
        part="snippet,contentDetails,statistics,status",
        id=video_id
    ).execute()
    
    if not video_response.get('items'):
        raise ValueError(f"No video found with ID: {video_id}")
        
    video_data = video_response['items'][0]
    
    # Get video snippet information
    snippet = video_data['snippet']
    
    # Parse datetime
    published_at = snippet['publishedAt']
    publish_datetime = datetime.fromisoformat(published_at.replace('Z', '+00:00'))
    formatted_date = publish_datetime.strftime('%Y-%m-%d %H:%M:%S UTC')
    
    # Get tags
    tags = snippet.get('tags', [])
    
    # Get view count and other statistics
    statistics = video_data.get('statistics', {})
    view_count = int(statistics.get('viewCount', 0))
    like_count = int(statistics.get('likeCount', 0))
    comment_count = int(statistics.get('commentCount', 0))
    
    # Extract chapters if present in description
    chapters = extract_chapters_from_description(snippet.get('description', ''))
    
    # Compile the metadata
    metadata = {
        'title': snippet.get('title', ''),
        'published_date': formatted_date,
        'description': snippet.get('description', ''),
        'tags': tags,
        'view_count': view_count,
        'like_count': like_count,
        'comment_count': comment_count,
        'channel_title': snippet.get('channelTitle', ''),
        'channel_id': snippet.get('channelId', ''),
        'category_id': snippet.get('categoryId', ''),
        'chapters': chapters,
        'duration': video_data.get('contentDetails', {}).get('duration', ''),
        'definition': video_data.get('contentDetails', {}).get('definition', '').upper(),
        'live_content': video_data.get('snippet', {}).get('liveBroadcastContent', 'none')
    }
    
    # Save to file if output directory specified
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
    
    if metadata['tags']:
        summary.append(f"Tags: {', '.join(metadata['tags'][:5])}" + 
                      (f" and {len(metadata['tags']) - 5} more..." if len(metadata['tags']) > 5 else ""))
    
    if metadata['chapters']:
        summary.append("\nChapters:")
        for chapter in metadata['chapters']:
            summary.append(f"  {chapter['timestamp']} - {chapter['title']}")
    
    return "\n".join(summary)

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Extract metadata from a YouTube video")
    parser.add_argument("video", help="YouTube video URL or ID")
    parser.add_argument("--output_dir", default="outputs", help="Directory to save metadata")
    parser.add_argument("--print_summary", action="store_true", help="Print a summary of the metadata")
    
    args = parser.parse_args()
    
    # Extract the metadata
    metadata = extract_metadata(args.video, args.output_dir)
    
    # Print summary if requested
    if args.print_summary:
        print("\n" + format_metadata_summary(metadata)) 