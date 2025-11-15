import os
import google.oauth2.credentials
import google_auth_oauthlib.flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from datetime import datetime, timezone
import json
import isodate

CLIENT_SECRETS_FILE = "Google Auth Client Secret.json" # Make sure this matches your file name
SCOPES = [
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/youtube.readonly"
]
API_SERVICE_NAME_ANALYTICS = "youtubeAnalytics"
API_VERSION_ANALYTICS = "v2"
API_SERVICE_NAME_DATA = "youtube"
API_VERSION_DATA = "v3"
TOKEN_FILE = "token.json"

def get_authenticated_service(api_name, api_version):
    """Authenticate and return a YouTube API service object."""
    credentials = None
    # Token file stores the user's access and refresh tokens, and is
    # created automatically when the authorization flow completes for the first time.
    if os.path.exists(TOKEN_FILE):
        credentials = google.oauth2.credentials.Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    
    # If there are no (valid) credentials available, let the user log in.
    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            try:
                credentials.refresh(google.auth.transport.requests.Request())
            except Exception as e:
                print(f"Error refreshing token: {e}")
                flow = google_auth_oauthlib.flow.InstalledAppFlow.from_client_secrets_file(
                    CLIENT_SECRETS_FILE, SCOPES)
                credentials = flow.run_local_server(port=0)
        else:
            flow = google_auth_oauthlib.flow.InstalledAppFlow.from_client_secrets_file(
                CLIENT_SECRETS_FILE, SCOPES)
            credentials = flow.run_local_server(port=0)
        # Save the credentials for the next run
        with open(TOKEN_FILE, 'w') as token:
            token.write(credentials.to_json())
            print(f"Token saved to {TOKEN_FILE}")

    try:
        service = build(api_name, api_version, credentials=credentials)
        print(f"{api_name} service created successfully")
        return service
    except HttpError as e:
        print(f"An API error occurred: {e}")
        return None
    except Exception as e:
        print(f"An error occurred: {e}")
        return None

def get_video_upload_date(youtube_data_service, video_id):
    """Get the upload date of a video."""
    try:
        request = youtube_data_service.videos().list(
            part="snippet",
            id=video_id
        )
        response = request.execute()
        if response["items"]:
            upload_date_str = response["items"][0]["snippet"]["publishedAt"]
            # Parse the ISO 8601 date string and format it as YYYY-MM-DD
            upload_date = datetime.fromisoformat(upload_date_str.replace('Z', '+00:00'))
            return upload_date.strftime('%Y-%m-%d')
        else:
            print(f"Video with ID {video_id} not found.")
            return None
    except HttpError as e:
        print(f"An API error occurred while fetching video details: {e}")
        return None

def get_video_duration_seconds(youtube_data_service, video_id):
    """Get the duration of a video in seconds."""
    try:
        request = youtube_data_service.videos().list(
            part="contentDetails",
            id=video_id
        )
        response = request.execute()
        if response["items"]:
            duration_str = response["items"][0]["contentDetails"]["duration"]
            # Parse ISO 8601 duration (e.g., PT1H2M3S)
            duration = isodate.parse_duration(duration_str)
            return int(duration.total_seconds())
        else:
            print(f"Video with ID {video_id} not found for duration.")
            return None
    except Exception as e:
        print(f"Error fetching video duration: {e}")
        return None

def get_audience_retention(youtube_analytics_service, channel_id, video_id, start_date, end_date):
    """Get audience retention data for a specific video."""
    try:
        response = youtube_analytics_service.reports().query(
            ids=f"channel=={channel_id}",
            startDate=start_date,
            endDate=end_date,
            metrics="audienceWatchRatio,relativeRetentionPerformance",
            dimensions="elapsedVideoTimeRatio",
            filters=f"video=={video_id}"
        ).execute()
        return response
    except HttpError as e:
        print(f"An API error occurred: {e.details}")
        return None

def main():
    youtube_analytics_service = get_authenticated_service(API_SERVICE_NAME_ANALYTICS, API_VERSION_ANALYTICS)
    youtube_data_service = get_authenticated_service(API_SERVICE_NAME_DATA, API_VERSION_DATA)

    if not youtube_analytics_service or not youtube_data_service:
        print("Failed to create YouTube API services. Exiting.")
        return

    video_id = "jAKe6AG13HE"
    channel_id = "UC041EJxcnvTI33W4r6Dk58A"

    start_date = get_video_upload_date(youtube_data_service, video_id)
    if not start_date:
        print(f"Could not determine upload date for video {video_id}. Exiting.")
        return
    
    # Get video duration in seconds
    duration_seconds = get_video_duration_seconds(youtube_data_service, video_id)
    if not duration_seconds:
        print(f"Could not determine duration for video {video_id}. Exiting.")
        return
    print(f"Video duration: {duration_seconds} seconds")
    
    print(f"Fetching retention data for video {video_id} from {start_date} to today.")
    
    end_date = datetime.now(timezone.utc).strftime('%Y-%m-%d')

    retention_data = get_audience_retention(youtube_analytics_service, channel_id, video_id, start_date, end_date)

    if retention_data:
        print("\nAudience Retention Data:")
        if "rows" in retention_data and retention_data["rows"]:
            retention_by_ms = []
            for row in retention_data["rows"]:
                elapsed_ratio = row[0]
                audience_watch_ratio = row[1]
                relative_retention = row[2] if len(row) > 2 else "N/A"
                time_ms = int(elapsed_ratio * duration_seconds * 1000)
                retention_by_ms.append({
                    "time_ms": time_ms,
                    "audienceWatchRatio": audience_watch_ratio,
                    "relativeRetentionPerformance": relative_retention
                })
                print(f"  Time: {time_ms} ms, Audience Watch Ratio: {audience_watch_ratio:.4f}, Relative Retention: {relative_retention}")
            # Save as JSON
            output_dir = "outputs"
            os.makedirs(output_dir, exist_ok=True)
            output_path = os.path.join(output_dir, f"{video_id}_retention_by_ms.json")
            with open(output_path, "w") as f:
                json.dump(retention_by_ms, f, indent=2)
            print(f"\nRetention by ms data saved to {output_path}")
        else:
            print("  No retention data found for this video in the specified date range.")
        
        # Save the full JSON response to outputs directory
        output_dir = "outputs"
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, f"{video_id}_retention.json")
        with open(output_path, "w") as f:
            json.dump(retention_data, f, indent=2)
        print(f"\nRetention data saved to {output_path}")

if __name__ == "__main__":
    main() 