import os
import subprocess
from pathlib import Path

def transcribe_with_whisper(video_path, output_dir, model="small"):
    """
    Transcribe a video using OpenAI's Whisper model.
    
    Args:
        video_path: Path to the video file
        output_dir: Directory to save transcription outputs
        model: Whisper model size to use (tiny, base, small, medium, large)
        
    Returns:
        Path to the JSON transcript file
    """
    # Get the video filename without extension
    video_name = Path(video_path).stem
    
    # Create output directory 
    os.makedirs(output_dir, exist_ok=True)
    
    # Check if video has audio stream
    check_audio_cmd = [
        "ffprobe", "-v", "error", "-select_streams", "a:0",
        "-show_entries", "stream=codec_name", "-of", "default=noprint_wrappers=1:nokey=1",
        str(video_path)
    ]
    try:
        result = subprocess.run(check_audio_cmd, capture_output=True, text=True, check=True)
        has_audio = bool(result.stdout.strip())
    except subprocess.CalledProcessError:
        has_audio = False
    
    if not has_audio:
        print(f"Warning: Video has no audio stream. Creating empty transcript.")
        # Create empty transcript files
        json_file_path = os.path.join(output_dir, f"{video_name}.json")
        txt_file_path = os.path.join(output_dir, f"{video_name}.txt")
        
        empty_transcript = {
            "text": "",
            "segments": [],
            "language": "unknown"
        }
        
        with open(json_file_path, 'w', encoding='utf-8') as f:
            import json
            json.dump(empty_transcript, f, indent=2)
        
        with open(txt_file_path, 'w', encoding='utf-8') as f:
            f.write("")
        
        print(f"Empty transcript created for video without audio")
        return json_file_path
    
    # Prepare Whisper command
    # Note: whisper-ai CLI doesn't support --word_timestamps flag
    cmd = [
        "whisper",
        "--model", model,
        "--output_dir", output_dir,
        str(video_path)
    ]
    
    print(f"Transcribing video with Whisper (model: {model})...")
    
    # Run Whisper
    try:
        subprocess.run(cmd, check=True)
        print(f"Transcription complete for {video_path}")
    except subprocess.CalledProcessError as e:
        print(f"Error during transcription: {e}")
        raise
    
    # Return path to the JSON transcript file
    json_file_path = os.path.join(output_dir, f"{video_name}.json")
    return json_file_path

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Transcribe video using OpenAI's Whisper")
    parser.add_argument("video_path", help="Path to the video file")
    parser.add_argument("--output_dir", help="Directory to save transcription (defaults to 'outputs/video_name')")
    parser.add_argument("--model", default="small", help="Whisper model size (tiny, base, small, medium, large)")
    
    args = parser.parse_args()
    
    # If output_dir not provided, create a default one based on video name
    if not args.output_dir:
        video_name = Path(args.video_path).stem
        args.output_dir = os.path.join("outputs", video_name)
    
    # Ensure output directory exists
    os.makedirs(args.output_dir, exist_ok=True)
    
    # Run transcription
    json_file_path = transcribe_with_whisper(args.video_path, args.output_dir, args.model)
    
    print(f"Transcription saved to {json_file_path}")
    print(f"Files created: {json_file_path}") 