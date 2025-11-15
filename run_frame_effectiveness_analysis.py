#!/usr/bin/env python3
"""
Run frame-by-frame effectiveness analysis for product placement.
This generates data that can be overlaid on retention graphs to show effectiveness at each frame.
"""

import os
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

def run_frame_effectiveness_analysis():
    """Run frame-by-frame effectiveness analysis."""
    
    # Configuration
    test_dir = Path("test_outputs")
    video_name = "Wiz Khalifa on his lack of abs"
    
    # Product config for red glasses
    product_config = {
        "product_name": "red glasses",
        "product_type": "accessories",
        "brand_name": "",
        "product_variants": ["red glasses", "red sunglasses", "red specs", "red frames", "red eyewear"],
        "logo_variants": [],
        "visual_attributes": {
            "colors": ["red"],
            "shapes": ["rectangular", "oval", "round"],
            "materials": ["plastic", "metal", "glass"]
        }
    }
    
    print("🔍 Starting Frame-by-Frame Effectiveness Analysis")
    print(f"📹 Video: {video_name}")
    print(f"📦 Product: {product_config['product_name']}")
    print(f"📁 Output Directory: {test_dir}")
    
    # Find the most recent raw data file
    raw_data_files = list(test_dir.glob(f"{video_name}_raw_data_*.json"))
    if not raw_data_files:
        print("❌ No raw data files found. Please run the complete analysis first.")
        return False
    
    latest_raw_data_file = max(raw_data_files, key=lambda x: x.stat().st_mtime)
    print(f"📄 Using raw data: {latest_raw_data_file}")
    
    try:
        # Load raw data
        with open(latest_raw_data_file, 'r') as f:
            raw_data = json.load(f)
        
        # Generate frame effectiveness data
        from frame_retention_visualizer import generate_frame_effectiveness_data
        
        print("🔄 Generating frame-by-frame effectiveness data...")
        frame_effectiveness_data = generate_frame_effectiveness_data(raw_data, product_config)
        
        # Save results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = test_dir / f"{video_name}_frame_effectiveness_{timestamp}.json"
        
        with open(output_file, 'w') as f:
            json.dump(frame_effectiveness_data, f, indent=2)
        
        print(f"✅ Frame effectiveness data saved to: {output_file}")
        
        # Display summary
        display_frame_effectiveness_summary(frame_effectiveness_data)
        
        return True
        
    except Exception as e:
        print(f"❌ Error in frame effectiveness analysis: {e}")
        return False

def display_frame_effectiveness_summary(frame_data: Dict[str, Any]):
    """Display a summary of the frame effectiveness analysis."""
    
    data = frame_data.get('frame_effectiveness_data', {})
    summary = data.get('summary_stats', {})
    correlations = data.get('correlation_analysis', {})
    frames = data.get('frames', [])
    
    print("\n=== Frame-by-Frame Effectiveness Summary ===")
    
    print(f"📊 Frame Statistics:")
    print(f"   Total Frames: {summary.get('total_frames', 0)}")
    print(f"   Frames with Product: {summary.get('frames_with_product', 0)}")
    print(f"   Frames with Mentions: {summary.get('frames_with_mentions', 0)}")
    
    print(f"\n📈 Effectiveness Averages:")
    print(f"   Visual Effectiveness: {summary.get('avg_visual_effectiveness', 0)}/10")
    print(f"   Sentiment Effectiveness: {summary.get('avg_sentiment_effectiveness', 0)}/10")
    print(f"   Combined Effectiveness: {summary.get('avg_combined_effectiveness', 0)}/10")
    
    print(f"\n🏆 Peak Effectiveness:")
    print(f"   Max Visual: {summary.get('max_visual_effectiveness', 0)}/10")
    print(f"   Max Sentiment: {summary.get('max_sentiment_effectiveness', 0)}/10")
    print(f"   Max Combined: {summary.get('max_combined_effectiveness', 0)}/10")
    
    if correlations:
        print(f"\n🔗 Frame-Level Correlations:")
        for corr_name, corr_value in correlations.items():
            print(f"   {corr_name.replace('_', ' ').title()}: {corr_value}")
    
    # Show frame-by-frame breakdown
    print(f"\n📋 Frame-by-Frame Breakdown:")
    for i, frame in enumerate(frames[:5]):  # Show first 5 frames
        timestamp = frame.get('timestamp', 0)
        visual_eff = frame.get('visual_metrics', {}).get('visual_effectiveness', 0)
        sentiment_eff = frame.get('sentiment_metrics', {}).get('sentiment_effectiveness', 0)
        combined_eff = frame.get('combined_effectiveness', 0)
        product_visible = frame.get('visual_metrics', {}).get('product_visible', False)
        
        print(f"   Frame {i+1} ({timestamp}s): Visual={visual_eff:.1f}, Sentiment={sentiment_eff:.1f}, Combined={combined_eff:.1f}, Product={'✓' if product_visible else '✗'}")
    
    if len(frames) > 5:
        print(f"   ... and {len(frames) - 5} more frames")
    
    print(f"\n💡 Visualization Data Ready:")
    print(f"   This data can be overlaid on retention graphs to show effectiveness at each frame.")
    print(f"   Use the JSON output for custom visualizations or dashboard integration.")

if __name__ == "__main__":
    success = run_frame_effectiveness_analysis()
    sys.exit(0 if success else 1) 