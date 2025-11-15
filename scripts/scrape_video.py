#!/usr/bin/env python3
"""
YouTube Video Metadata Scraper Script.
Quickly scrape metadata from a YouTube video.
"""

import os
import sys
import json
import argparse
from pathlib import Path

from youtube_analyzer.video.metadata_scraper import extract_metadata, format_metadata_summary
from youtube_analyzer.utils.helpers import ensure_directory

def main():
    """Main function to parse arguments and run the scraper."""
    parser = argparse.ArgumentParser(description="Scrape metadata from YouTube videos")
    parser.add_argument("videos", nargs="+", help="YouTube video URLs or IDs to scrape")
    parser.add_argument("--output_dir", default="outputs/metadata", help="Directory to save metadata")
    parser.add_argument("--format", choices=["json", "text", "both"], default="both", 
                       help="Output format: json, text, or both")
    parser.add_argument("--combine", action="store_true", help="Combine all video metadata into a single JSON file")
    
    args = parser.parse_args()
    
    # Create output directory
    ensure_directory(args.output_dir)
    
    all_metadata = []
    
    # Process each video
    for video in args.videos:
        try:
            print(f"Scraping metadata for: {video}")
            metadata = extract_metadata(video, args.output_dir if args.format in ["json", "both"] else None)
            
            # Print summary if text format is selected
            if args.format in ["text", "both"]:
                print("\n" + format_metadata_summary(metadata) + "\n")
                print("-" * 50)
            
            if args.combine:
                all_metadata.append(metadata)
                
        except Exception as e:
            print(f"Error processing {video}: {e}")
    
    # Save combined metadata if requested
    if args.combine and all_metadata:
        combined_file = os.path.join(args.output_dir, "combined_metadata.json")
        with open(combined_file, "w", encoding="utf-8") as f:
            json.dump(all_metadata, f, indent=2, ensure_ascii=False)
        print(f"Combined metadata saved to: {combined_file}")

if __name__ == "__main__":
    main() 