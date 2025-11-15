from pytube import YouTube
import sys
import os
from dotenv import load_dotenv

load_dotenv()

def download_youtube_mp4(url, output_path="downloads"):
    try:
        print(f"Attempting to download: {url}")
        os.makedirs(output_path, exist_ok=True)
        yt = YouTube(url)
        print(f"Title: {yt.title}")
        print(f"Available streams: {yt.streams.filter(file_extension='mp4').all()}")
        stream = yt.streams.filter(file_extension="mp4", progressive=True).get_highest_resolution()
        if stream is None:
            print("No suitable stream found. Trying without progressive filter...")
            stream = yt.streams.filter(file_extension="mp4").get_highest_resolution()
        if stream is None:
            raise Exception("No suitable MP4 stream found")
        out_file = stream.download(output_path=output_path)
        print(f"Downloaded: {out_file}")
        return out_file
    except Exception as e:
        print(f"Error occurred: {str(e)}")
        raise

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 download_youtube_mp4.py <YouTube_URL>")
        sys.exit(1)
    url = sys.argv[1]
    download_youtube_mp4(url)