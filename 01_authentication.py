"""
Authentication module for YouTube API and other services.
This is the foundation for all other modules to use.
"""

import os
import json
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

# Default settings
GOOGLE_CLIENT_SECRETS = "Google Auth Client Secret.json"
SCOPES = [
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/youtube.readonly"
]
TOKENS_DIR = "tokens"

def authenticate_youtube_service(api_name, api_version, client_secrets_file=GOOGLE_CLIENT_SECRETS, 
                               scopes=SCOPES, token_dir=TOKENS_DIR, channel_id=None):
    """
    Authenticate with YouTube API and create a service object.
    Uses token caching to avoid re-authenticating on every run.
    
    Args:
        api_name: API name (youtube, youtubeAnalytics)
        api_version: API version (v3, v2)
        client_secrets_file: Path to client secrets JSON file
        scopes: List of OAuth scopes needed
        token_dir: Directory to store authentication tokens
        channel_id: Optional channel ID for channel-specific tokens
        
    Returns:
        Authenticated service object
    """
    # Create tokens directory if it doesn't exist
    os.makedirs(token_dir, exist_ok=True)
    
    # Determine token file path
    if channel_id:
        token_file = os.path.join(token_dir, f"channel_{channel_id}_{api_name}_token.json")
    else:
        token_file = os.path.join(token_dir, f"default_{api_name}_token.json")
    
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
            print(f"Starting new authentication flow for {api_name} API")
            flow = InstalledAppFlow.from_client_secrets_file(client_secrets_file, scopes)
            creds = flow.run_local_server(port=0)
            
        # Save the credentials for the next run
        print(f"Saving credentials to {token_file}")
        with open(token_file, 'w') as token:
            token.write(creds.to_json())
    
    # Build the service with the authenticated credentials
    service = build(api_name, api_version, credentials=creds)
    return service

def authenticate_openai_api():
    """
    Set up OpenAI API authentication from environment variables.
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY environment variable not set. Please set it before running this script.")
    
    from openai import OpenAI
    return OpenAI(api_key=api_key)

if __name__ == "__main__":
    # Simple test of authentication functionality
    import argparse
    
    parser = argparse.ArgumentParser(description="Test authentication for various services")
    parser.add_argument("--service", choices=["youtube", "youtube-analytics", "openai"], 
                        default="youtube", help="Service to authenticate with")
    
    args = parser.parse_args()
    
    if args.service == "youtube":
        service = authenticate_youtube_service("youtube", "v3")
        # Test with a simple API call
        response = service.channels().list(part="snippet", mine=True).execute()
        print(f"Successfully authenticated with YouTube API!")
        print(f"Your channel: {response['items'][0]['snippet']['title']}")
    
    elif args.service == "youtube-analytics":
        service = authenticate_youtube_service("youtubeAnalytics", "v2")
        print(f"Successfully authenticated with YouTube Analytics API!")
    
    elif args.service == "openai":
        client = authenticate_openai_api()
        print(f"Successfully authenticated with OpenAI API!") 