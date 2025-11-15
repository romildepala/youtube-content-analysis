import os
import subprocess
import sys

def run_retention_analysis(video_output_dir, video_name, gpt_model="gpt-4-turbo"):
    """
    Run GPT-powered retention analysis using gpt_retention_analysis.py script.
    
    Args:
        video_output_dir: Directory containing video output files (transcript, retention data)
        video_name: Name of the video
        gpt_model: OpenAI model to use for analysis
        
    Returns:
        Path to the analysis report
    """
    # Full path to the output report
    output_path = os.path.join(video_output_dir, "gpt_retention_analysis.md")
    
    print(f"Running retention analysis with {gpt_model}...")
    
    # Prepare the command
    cmd = [
        sys.executable,  # Use the same Python interpreter as this script
        "gpt_retention_analysis.py",
        video_output_dir,
        video_name,
        gpt_model
    ]
    
    # Run the command
    try:
        subprocess.run(cmd, check=True)
        print(f"Retention analysis complete. Report saved to {output_path}")
    except subprocess.CalledProcessError as e:
        print(f"Error during retention analysis: {e}")
        return None
    
    return output_path

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Analyze YouTube video retention")
    parser.add_argument("video_output_dir", help="Directory containing video output files")
    parser.add_argument("video_name", help="Name of the video")
    parser.add_argument("--model", default="gpt-4-turbo", help="OpenAI model to use")
    
    args = parser.parse_args()
    
    # Run retention analysis
    report_path = run_retention_analysis(args.video_output_dir, args.video_name, args.model)
    
    if report_path:
        print(f"Analysis report saved to: {report_path}") 