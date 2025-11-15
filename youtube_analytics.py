import os
import json
from datetime import datetime, timezone
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
import pickle

# Default settings
GOOGLE_CLIENT_SECRETS = "Google Auth Client Secret.json"
SCOPES = [
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/youtube.readonly"
]
RETENTION_METRICS = "audienceWatchRatio,relativeRetentionPerformance"
RETENTION_DIMENSIONS = "elapsedVideoTimeRatio"

# New comprehensive analytics metrics and dimensions
DEMOGRAPHIC_METRICS = "viewerPercentage"
DEMOGRAPHIC_DIMENSIONS = ["ageGroup", "gender", "geographicLocation", "deviceType", "operatingSystem"]
ENGAGEMENT_METRICS = "views,estimatedMinutesWatched,averageViewDuration,likes,comments,shares"
ENGAGEMENT_DIMENSIONS = ["day"]

def get_authenticated_service(api_name, api_version, client_secrets_file=GOOGLE_CLIENT_SECRETS, scopes=SCOPES, token_file="token.json"):
    """
    Authenticate with Google API and create a service object.
    Uses token caching to avoid re-authenticating on every run.
    
    Args:
        api_name: API name (youtube, youtubeAnalytics)
        api_version: API version (v3, v2)
        client_secrets_file: Path to client secrets JSON file
        scopes: List of OAuth scopes needed
        token_file: Path to save/load cached credentials
        
    Returns:
        Authenticated service object
    """
    creds = None
    
    # Load existing credentials from token file if it exists
    if os.path.exists(token_file):
        print(f"Loading saved credentials from {token_file}")
        try:
            with open(token_file, 'r') as token:
                creds = Credentials.from_authorized_user_info(json.load(token), scopes)
        except Exception as e:
            print(f"Error loading credentials: {e}")
            # If token file is corrupted, we'll start fresh
            creds = None
    
    # If there are no valid credentials available, authenticate
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            # If token is expired but we have a refresh token, refresh it
            print("Refreshing expired credentials")
            try:
                creds.refresh(Request())
            except Exception as e:
                print(f"Error refreshing credentials: {e}")
                # If refresh fails, authenticate from scratch
                creds = None
                
        if not creds:
            # No valid credentials found, run the OAuth flow
            print("Starting new authentication flow")
            flow = InstalledAppFlow.from_client_secrets_file(client_secrets_file, scopes)
            creds = flow.run_local_server(port=0)
            
        # Save the credentials for the next run
        print(f"Saving credentials to {token_file}")
        with open(token_file, 'w') as token:
            token.write(creds.to_json())
    
    # Build the service with the authenticated credentials
    service = build(api_name, api_version, credentials=creds)
    return service

def get_channel_id(youtube_data_service, video_id):
    """
    Get the channel ID for a video.
    
    Args:
        youtube_data_service: Authenticated YouTube Data API service
        video_id: YouTube video ID
        
    Returns:
        Channel ID string
    """
    request = youtube_data_service.videos().list(part="snippet", id=video_id)
    response = request.execute()
    if response["items"]:
        return response["items"][0]["snippet"]["channelId"]
    raise ValueError("Channel ID not found for video.")

def get_video_upload_date(youtube_data_service, video_id):
    """
    Get the upload date for a video.
    
    Args:
        youtube_data_service: Authenticated YouTube Data API service
        video_id: YouTube video ID
        
    Returns:
        Upload date in YYYY-MM-DD format
    """
    request = youtube_data_service.videos().list(part="snippet", id=video_id)
    response = request.execute()
    if response["items"]:
        upload_date_str = response["items"][0]["snippet"]["publishedAt"]
        upload_date = datetime.fromisoformat(upload_date_str.replace('Z', '+00:00'))
        return upload_date.strftime('%Y-%m-%d')
    raise ValueError("Upload date not found for video.")

def get_retention_data(youtube_analytics_service, channel_id, video_id, start_date, end_date, output_file=None):
    """
    Get audience retention data for a video.
    
    Args:
        youtube_analytics_service: Authenticated YouTube Analytics API service
        channel_id: YouTube channel ID
        video_id: YouTube video ID
        start_date: Start date for analytics in YYYY-MM-DD format
        end_date: End date for analytics in YYYY-MM-DD format
        output_file: Optional path to save JSON output
        
    Returns:
        Dictionary with retention data
    """
    response = youtube_analytics_service.reports().query(
        ids=f"channel=={channel_id}",
        startDate=start_date,
        endDate=end_date,
        metrics=RETENTION_METRICS,
        dimensions=RETENTION_DIMENSIONS,
        filters=f"video=={video_id}"
    ).execute()
    
    if output_file:
        # Save to file if output_file is provided
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        with open(output_file, "w") as f:
            json.dump(response, f, indent=2)
        print(f"Retention data saved to {output_file}")
    
    return response

def fetch_analytics(video_id, output_dir=None, video_name=None, token_dir="tokens"):
    """
    Fetch analytics for a YouTube video.
    
    Args:
        video_id: YouTube video ID
        output_dir: Directory to save output
        video_name: Video name for filename
        token_dir: Directory to store authentication tokens
        
    Returns:
        Path to the output file
    """
    # If video_name not provided, use video_id
    if not video_name:
        video_name = video_id
        
    # If output_dir not provided, use default location
    if not output_dir:
        output_dir = os.path.join("outputs", video_name)
        os.makedirs(output_dir, exist_ok=True)
    
    # Define output file path
    output_file = os.path.join(output_dir, f"{video_name}_retention_by_ms.json")
    
    # Create tokens directory if it doesn't exist
    os.makedirs(token_dir, exist_ok=True)
    
    # First, authenticate to get video details
    default_token_file = os.path.join(token_dir, "default_token.json")
    youtube_data_service = get_authenticated_service("youtube", "v3", token_file=default_token_file)
    
    # Get channel ID for the video
    channel_id = get_channel_id(youtube_data_service, video_id)
    upload_date = get_video_upload_date(youtube_data_service, video_id)
    print(f"Channel ID: {channel_id}, Upload date: {upload_date}")
    
    # Use channel-specific token file for analytics
    # This helps manage tokens for different channels separately
    channel_token_file = os.path.join(token_dir, f"channel_{channel_id}_token.json")
    
    # Get retention data using channel-specific token
    youtube_analytics_service = get_authenticated_service(
        "youtubeAnalytics", 
        "v2", 
        token_file=channel_token_file
    )
    end_date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    
    retention_data = get_retention_data(
        youtube_analytics_service, channel_id, video_id, upload_date, end_date, output_file
    )
    
    return output_file, retention_data

def fetch_comprehensive_analytics(video_id, output_dir=None, video_name=None, token_dir="tokens"):
    """
    Fetch comprehensive analytics for a YouTube video including demographics and engagement.
    
    Args:
        video_id: YouTube video ID
        output_dir: Directory to save output
        video_name: Video name for filename
        token_dir: Directory to store authentication tokens
        
    Returns:
        Dictionary with comprehensive analytics data
    """
    # If video_name not provided, use video_id
    if not video_name:
        video_name = video_id
        
    # If output_dir not provided, use default location
    if not output_dir:
        output_dir = os.path.join("outputs", video_name)
        os.makedirs(output_dir, exist_ok=True)
    
    # Create tokens directory if it doesn't exist
    os.makedirs(token_dir, exist_ok=True)
    
    # First, authenticate to get video details
    default_token_file = os.path.join(token_dir, "default_token.json")
    youtube_data_service = get_authenticated_service("youtube", "v3", token_file=default_token_file)
    
    # Get channel ID for the video
    try:
        channel_id = get_channel_id(youtube_data_service, video_id)
        upload_date = get_video_upload_date(youtube_data_service, video_id)
        print(f"Channel ID: {channel_id}, Upload date: {upload_date}")
    except Exception as e:
        print(f"Warning: Could not get channel details: {e}")
        # Return basic analytics if we can't get channel details
        return fetch_analytics(video_id, output_dir, video_name, token_dir)
    
    # Use channel-specific token file for analytics
    channel_token_file = os.path.join(token_dir, f"channel_{channel_id}_token.json")
    
    # Get analytics service
    youtube_analytics_service = get_authenticated_service(
        "youtubeAnalytics", 
        "v2", 
        token_file=channel_token_file
    )
    
    end_date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    
    comprehensive_data = {
        "video_id": video_id,
        "channel_id": channel_id,
        "upload_date": upload_date,
        "analysis_date": end_date,
        "retention_data": None,
        "demographics_data": None,
        "engagement_data": None
    }
    
    # Get retention data
    try:
        retention_file = os.path.join(output_dir, f"{video_name}_retention_by_ms.json")
        retention_data = get_retention_data(
            youtube_analytics_service, channel_id, video_id, upload_date, end_date, retention_file
        )
        comprehensive_data["retention_data"] = retention_data
    except Exception as e:
        print(f"Warning: Could not fetch retention data: {e}")
    
    # Get demographics data
    try:
        demographics_file = os.path.join(output_dir, f"{video_name}_demographics.json")
        demographics_data = youtube_analytics_service.reports().query(
            ids=f"channel=={channel_id}",
            startDate=upload_date,
            endDate=end_date,
            metrics=DEMOGRAPHIC_METRICS,
            dimensions=",".join(DEMOGRAPHIC_DIMENSIONS),
            filters=f"video=={video_id}"
        ).execute()
        
        with open(demographics_file, "w") as f:
            json.dump(demographics_data, f, indent=2)
        
        comprehensive_data["demographics_data"] = demographics_data
        print(f"Demographics data saved to {demographics_file}")
    except Exception as e:
        print(f"Warning: Could not fetch demographics data: {e}")
    
    # Get engagement data
    try:
        engagement_file = os.path.join(output_dir, f"{video_name}_engagement.json")
        engagement_data = youtube_analytics_service.reports().query(
            ids=f"channel=={channel_id}",
            startDate=upload_date,
            endDate=end_date,
            metrics=ENGAGEMENT_METRICS,
            dimensions=",".join(ENGAGEMENT_DIMENSIONS),
            filters=f"video=={video_id}"
        ).execute()
        
        with open(engagement_file, "w") as f:
            json.dump(engagement_data, f, indent=2)
        
        comprehensive_data["engagement_data"] = engagement_data
        print(f"Engagement data saved to {engagement_file}")
    except Exception as e:
        print(f"Warning: Could not fetch engagement data: {e}")
    
    # Save comprehensive data
    comprehensive_file = os.path.join(output_dir, f"{video_name}_comprehensive_analytics.json")
    with open(comprehensive_file, "w") as f:
        json.dump(comprehensive_data, f, indent=2)
    
    print(f"Comprehensive analytics saved to {comprehensive_file}")
    return comprehensive_data

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Fetch YouTube Analytics retention data")
    parser.add_argument("video_id", help="YouTube video ID or URL")
    parser.add_argument("--output_dir", help="Directory to save analytics data")
    parser.add_argument("--video_name", help="Name of the video (for output filename)")
    
    args = parser.parse_args()
    
    # Extract video ID if a full URL was provided
    if "youtube.com" in args.video_id or "youtu.be" in args.video_id:
        import re
        match = re.search(r"(?:v=|youtu.be/|shorts/)([\w-]{11})", args.video_id)
        if match:
            args.video_id = match.group(1)
    
    # Fetch analytics
    output_file, _ = fetch_analytics(args.video_id, args.output_dir, args.video_name)
    
    print(f"Analytics data saved to {output_file}") 