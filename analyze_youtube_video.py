import os
import subprocess
from pathlib import Path
import yt_dlp

# --- CONFIG ---
DOWNLOADS_DIR = "downloads"
OUTPUTS_DIR = "outputs"
WHISPER_MODEL = "small"

# --- FUNCTIONS ---
def download_youtube_mp4(url, output_path=DOWNLOADS_DIR):
    os.makedirs(output_path, exist_ok=True)
    ydl_opts = {
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/mp4',
        'outtmpl': f'{output_path}/%(title)s.%(ext)s',
        'merge_output_format': 'mp4'
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        result = ydl.download([url])
    # Find the downloaded file (the newest .mp4 in output_path)
    mp4_files = list(Path(output_path).glob('*.mp4'))
    if not mp4_files:
        raise FileNotFoundError("No MP4 file found after download.")
    out_file = max(mp4_files, key=os.path.getctime)
    print(f"Downloaded: {out_file}")
    return str(out_file)

def transcribe_with_whisper(mp4_path, output_dir=OUTPUTS_DIR):
    video_name = Path(mp4_path).stem
    video_output_dir = os.path.join(output_dir, video_name)
    os.makedirs(video_output_dir, exist_ok=True)
    cmd = [
        "whisper",
        "--model", WHISPER_MODEL,
        "--word_timestamps", "True",
        "--output_dir", video_output_dir,
        mp4_path
    ]
    subprocess.run(cmd, check=True)
    print(f"Transcription complete for {mp4_path}")
    return video_output_dir, video_name

def analyze_with_gpt_retention(video_name):
    # Assumes gpt_retention_analysis.py is set up to use the correct files for this video
    # You may want to update gpt_retention_analysis.py to accept video_name as an argument
    cmd = [
        "python3",
        "gpt_retention_analysis.py",
        # Optionally pass video_name as an argument if you update the script
    ]
    subprocess.run(cmd, check=True)
    print("GPT retention analysis complete.")

if __name__ == "__main__":
    url = input("Paste your YouTube URL: ").strip()
    mp4_path = download_youtube_mp4(url)
    video_output_dir, video_name = transcribe_with_whisper(mp4_path)
    print(f"All outputs for this video are in: {video_output_dir}")
    # Optionally, run the GPT retention analysis if retention data is available
    # analyze_with_gpt_retention(video_name)
    print("Done! You can now run the retention and GPT analysis steps as needed.") 