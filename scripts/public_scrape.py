#!/usr/bin/env python3
"""
Public YouTube Video Metadata Scraper.
Scrapes metadata from any public YouTube video without requiring OAuth authentication.
"""

import os
import sys
import json
import argparse
from pathlib import Path

from youtube_analyzer.video.public_scraper import scrape_public_video, format_metadata_summary
from youtube_analyzer.utils.helpers import ensure_directory

def main():
    """Main function to parse arguments and run the scraper."""
    parser = argparse.ArgumentParser(description="Scrape metadata from public YouTube videos")
    parser.add_argument("videos", nargs="+", help="YouTube video URLs or IDs to scrape")
    parser.add_argument("--api_key", help="YouTube Data API key (or set YOUTUBE_API_KEY environment variable)")
    parser.add_argument("--output_dir", default="outputs/metadata", help="Directory to save metadata")
    parser.add_argument("--format", choices=["json", "text", "both"], default="both", 
                       help="Output format: json, text, or both")
    parser.add_argument("--combine", action="store_true", help="Combine all video metadata into a single JSON file")
    
    args = parser.parse_args()
    
    # Check for API key
    api_key = args.api_key or os.environ.get("YOUTUBE_API_KEY")
    if not api_key:
        print("Warning: No YouTube API key provided. Please set the YOUTUBE_API_KEY environment variable or pass the --api_key argument.")
        print("You can get an API key from the Google Cloud Console: https://console.cloud.google.com/apis/credentials")
        return 1
    
    # Create output directory
    ensure_directory(args.output_dir)
    
    all_metadata = []
    successful = 0
    
    # Process each video
    for video in args.videos:
        try:
            print(f"Scraping metadata for: {video}")
            
            # Only save to output directory if json or both formats are selected
            save_to_dir = args.output_dir if args.format in ["json", "both"] else None
            
            # Scrape the video metadata
            metadata = scrape_public_video(
                video, 
                api_key=api_key, 
                output_dir=save_to_dir
            )
            
            # Print summary if text format is selected
            if args.format in ["text", "both"]:
                print("\n" + format_metadata_summary(metadata) + "\n")
                print("-" * 50)
            
            if args.combine:
                all_metadata.append(metadata)
                
            successful += 1
                
        except Exception as e:
            print(f"Error processing {video}: {e}")
    
    # Save combined metadata if requested
    if args.combine and all_metadata:
        combined_file = os.path.join(args.output_dir, "combined_metadata.json")
        with open(combined_file, "w", encoding="utf-8") as f:
            json.dump(all_metadata, f, indent=2, ensure_ascii=False)
        print(f"Combined metadata saved to: {combined_file}")
    
    print(f"Successfully scraped {successful} out of {len(args.videos)} videos.")
    return 0 if successful > 0 else 1

if __name__ == "__main__":
    sys.exit(main()) 