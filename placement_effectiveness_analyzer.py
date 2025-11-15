"""
Data aggregation and correlation analysis for product placement effectiveness.
Combines frame analysis, transcript analysis, and retention data to generate output tables.
"""

import os
import json
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from pathlib import Path

class PlacementEffectivenessAnalyzer:
    """
    Analyzes product placement effectiveness by correlating multiple data sources.
    """
    
    def __init__(self, product_config: Dict[str, Any]):
        self.product_config = product_config
        self.product_name = product_config.get('product_name', 'Unknown Product')
        
    def parse_frame_analysis(self, frame_analysis_file: str) -> pd.DataFrame:
        """
        Parse the frame analysis output and extract structured data.
        """
        frames_data = []
        
        try:
            with open(frame_analysis_file, 'r') as f:
                content = f.read()
            
            # Split by frame sections
            frame_sections = content.split('--- Frame:')
            
            for section in frame_sections[1:]:  # Skip first empty section
                try:
                    # Extract frame info
                    lines = section.strip().split('\n')
                    frame_info = lines[0]
                    
                    # Parse frame number and timestamp
                    import re
                    frame_match = re.search(r'(\w+)_frame_(\d+)\.png.*Time: (\d+)s', frame_info)
                    if frame_match:
                        video_name = frame_match.group(1)
                        frame_num = int(frame_match.group(2))
                        timestamp = int(frame_match.group(3))
                        
                        # Extract analysis content
                        analysis_content = '\n'.join(lines[1:]).strip()
                        
                        # Try to parse JSON if it's product placement analysis
                        try:
                            # Look for JSON in the analysis
                            json_match = re.search(r'\{.*\}', analysis_content, re.DOTALL)
                            if json_match:
                                analysis_json = json.loads(json_match.group(0))
                                
                                frames_data.append({
                                    'frame_num': frame_num,
                                    'timestamp': timestamp,
                                    'product_present': analysis_json.get('product_present', False),
                                    'product_size_percent': analysis_json.get('product_size_percent', 0.0),
                                    'clutter_score': analysis_json.get('clutter_score', 0),
                                    'visibility_score': analysis_json.get('visibility_score', 0),
                                    'placement_quality': analysis_json.get('placement_quality', 0),
                                    'notes': analysis_json.get('notes', ''),
                                    'analysis_text': analysis_content
                                })
                            else:
                                # Fallback for general analysis
                                frames_data.append({
                                    'frame_num': frame_num,
                                    'timestamp': timestamp,
                                    'product_present': False,
                                    'product_size_percent': 0.0,
                                    'clutter_score': 0,
                                    'visibility_score': 0,
                                    'placement_quality': 0,
                                    'notes': 'General analysis - no product placement data',
                                    'analysis_text': analysis_content
                                })
                        except json.JSONDecodeError:
                            # Fallback for non-JSON analysis
                            frames_data.append({
                                'frame_num': frame_num,
                                'timestamp': timestamp,
                                'product_present': False,
                                'product_size_percent': 0.0,
                                'clutter_score': 0,
                                'visibility_score': 0,
                                'placement_quality': 0,
                                'notes': 'Could not parse analysis',
                                'analysis_text': analysis_content
                            })
                            
                except Exception as e:
                    print(f"Error parsing frame section: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error reading frame analysis file: {e}")
            
        return pd.DataFrame(frames_data)
    
    def parse_retention_data(self, retention_file: str) -> pd.DataFrame:
        """
        Parse YouTube retention data.
        """
        try:
            with open(retention_file, 'r') as f:
                retention_data = json.load(f)
            
            # Extract retention data from the response
            rows = retention_data.get('rows', [])
            headers = retention_data.get('columnHeaders', [])
            
            retention_df = pd.DataFrame(rows, columns=[h['name'] for h in headers])
            
            # Convert elapsedVideoTimeRatio to seconds
            if 'elapsedVideoTimeRatio' in retention_df.columns:
                retention_df['timestamp_seconds'] = retention_df['elapsedVideoTimeRatio'] * 100  # Convert to seconds
                
            return retention_df
            
        except Exception as e:
            print(f"Error parsing retention data: {e}")
            return pd.DataFrame()
    
    def parse_transcript_mentions(self, transcript_file: str) -> pd.DataFrame:
        """
        Parse transcript for product mentions.
        """
        mentions_data = []
        
        try:
            with open(transcript_file, 'r') as f:
                transcript_data = json.load(f)
            
            segments = transcript_data.get('segments', [])
            product_variants = self.product_config.get('product_variants', [])
            
            for segment in segments:
                text = segment.get('text', '').lower()
                start = segment.get('start', 0)
                end = segment.get('end', 0)
                
                # Check for product mentions
                for variant in product_variants:
                    if variant.lower() in text:
                        mentions_data.append({
                            'timestamp': start,
                            'end_time': end,
                            'text': segment.get('text', ''),
                            'product_mentioned': variant,
                            'duration': end - start
                        })
                        break  # Only count first mention per segment
                        
        except Exception as e:
            print(f"Error parsing transcript: {e}")
            
        return pd.DataFrame(mentions_data)
    
    def correlate_data(self, frames_df: pd.DataFrame, retention_df: pd.DataFrame, 
                      mentions_df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """
        Correlate all data sources and generate output tables.
        """
        results = {}
        
        # Table 1: Frame-by-frame product placement analysis
        if not frames_df.empty:
            results['frame_analysis'] = frames_df.copy()
            
            # Add retention data if available
            if not retention_df.empty and 'timestamp_seconds' in retention_df.columns:
                # Merge retention data with frame data
                frames_df['time_bucket'] = (frames_df['timestamp'] // 5) * 5  # 5-second buckets
                retention_df['time_bucket'] = (retention_df['timestamp_seconds'] // 5) * 5
                
                merged_df = frames_df.merge(
                    retention_df[['time_bucket', 'audienceWatchRatio', 'relativeRetentionPerformance']], 
                    on='time_bucket', 
                    how='left'
                )
                results['frame_analysis'] = merged_df
        
        # Table 2: Product placement summary by time segments
        if not frames_df.empty:
            # Group by 10-second segments
            frames_df['time_segment'] = (frames_df['timestamp'] // 10) * 10
            
            segment_summary = frames_df.groupby('time_segment').agg({
                'product_present': ['sum', 'mean'],
                'product_size_percent': 'mean',
                'clutter_score': 'mean',
                'visibility_score': 'mean',
                'placement_quality': 'mean'
            }).round(2)
            
            # Flatten column names
            segment_summary.columns = ['_'.join(col).strip() for col in segment_summary.columns]
            segment_summary = segment_summary.reset_index()
            
            results['segment_summary'] = segment_summary
        
        # Table 3: Product mentions timeline
        if not mentions_df.empty:
            results['product_mentions'] = mentions_df.copy()
        
        # Table 4: Overall effectiveness metrics
        overall_metrics = {
            'metric': [],
            'value': []
        }
        
        if not frames_df.empty:
            total_frames = len(frames_df)
            frames_with_product = frames_df['product_present'].sum()
            
            overall_metrics['metric'].extend([
                'Total Frames Analyzed',
                'Frames with Product Present',
                'Product Presence Rate (%)',
                'Average Product Size (%)',
                'Average Clutter Score',
                'Average Visibility Score',
                'Average Placement Quality'
            ])
            
            overall_metrics['value'].extend([
                total_frames,
                frames_with_product,
                round((frames_with_product / total_frames) * 100, 2) if total_frames > 0 else 0,
                round(frames_df['product_size_percent'].mean(), 2),
                round(frames_df['clutter_score'].mean(), 2),
                round(frames_df['visibility_score'].mean(), 2),
                round(frames_df['placement_quality'].mean(), 2)
            ])
        
        if not mentions_df.empty:
            overall_metrics['metric'].append('Total Product Mentions')
            overall_metrics['value'].append(len(mentions_df))
        
        results['overall_metrics'] = pd.DataFrame(overall_metrics)
        
        return results
    
    def generate_output_tables(self, output_dir: str, video_name: str) -> Dict[str, str]:
        """
        Generate all output tables and save them to files.
        """
        output_files = {}
        
        # Find input files
        frame_analysis_file = os.path.join(output_dir, f"{video_name}_frame_analysis.txt")
        retention_file = os.path.join(output_dir, f"{video_name}_retention_by_ms.json")
        transcript_file = os.path.join(output_dir, f"{video_name}.json")
        
        # Parse data
        frames_df = self.parse_frame_analysis(frame_analysis_file) if os.path.exists(frame_analysis_file) else pd.DataFrame()
        retention_df = self.parse_retention_data(retention_file) if os.path.exists(retention_file) else pd.DataFrame()
        mentions_df = self.parse_transcript_mentions(transcript_file) if os.path.exists(transcript_file) else pd.DataFrame()
        
        # Correlate data
        results = self.correlate_data(frames_df, retention_df, mentions_df)
        
        # Generate output files
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 1. Frame-by-frame analysis (CSV)
        if 'frame_analysis' in results:
            frame_csv = os.path.join(output_dir, f"{video_name}_frame_analysis_{timestamp}.csv")
            results['frame_analysis'].to_csv(frame_csv, index=False)
            output_files['frame_analysis'] = frame_csv
        
        # 2. Segment summary (CSV)
        if 'segment_summary' in results:
            segment_csv = os.path.join(output_dir, f"{video_name}_segment_summary_{timestamp}.csv")
            results['segment_summary'].to_csv(segment_csv, index=False)
            output_files['segment_summary'] = segment_csv
        
        # 3. Product mentions (CSV)
        if 'product_mentions' in results:
            mentions_csv = os.path.join(output_dir, f"{video_name}_product_mentions_{timestamp}.csv")
            results['product_mentions'].to_csv(mentions_csv, index=False)
            output_files['product_mentions'] = mentions_csv
        
        # 4. Overall metrics (CSV)
        if 'overall_metrics' in results:
            metrics_csv = os.path.join(output_dir, f"{video_name}_overall_metrics_{timestamp}.csv")
            results['overall_metrics'].to_csv(metrics_csv, index=False)
            output_files['overall_metrics'] = metrics_csv
        
        # 5. Summary report (TXT)
        summary_txt = os.path.join(output_dir, f"{video_name}_summary_report_{timestamp}.txt")
        with open(summary_txt, 'w') as f:
            f.write(f"Product Placement Effectiveness Analysis\n")
            f.write(f"Product: {self.product_name}\n")
            f.write(f"Video: {video_name}\n")
            f.write(f"Analysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"=" * 50 + "\n\n")
            
            if 'overall_metrics' in results:
                f.write("OVERALL METRICS:\n")
                f.write(results['overall_metrics'].to_string(index=False))
                f.write("\n\n")
            
            if 'segment_summary' in results:
                f.write("SEGMENT SUMMARY (10-second intervals):\n")
                f.write(results['segment_summary'].to_string(index=False))
                f.write("\n\n")
            
            if 'product_mentions' in results:
                f.write("PRODUCT MENTIONS IN TRANSCRIPT:\n")
                f.write(results['product_mentions'].to_string(index=False))
                f.write("\n\n")
        
        output_files['summary_report'] = summary_txt
        
        return output_files

def analyze_placement_effectiveness(video_name: str, output_dir: str, product_config: Dict[str, Any]) -> Dict[str, str]:
    """
    Main function to analyze product placement effectiveness.
    """
    analyzer = PlacementEffectivenessAnalyzer(product_config)
    return analyzer.generate_output_tables(output_dir, video_name)

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Analyze product placement effectiveness")
    parser.add_argument("video_name", help="Name of the video")
    parser.add_argument("output_dir", help="Directory containing analysis files")
    parser.add_argument("product_config", help="Path to product configuration JSON file")
    
    args = parser.parse_args()
    
    # Load product config
    with open(args.product_config, 'r') as f:
        product_config = json.load(f)
    
    # Run analysis
    output_files = analyze_placement_effectiveness(args.video_name, args.output_dir, product_config)
    
    print("Analysis complete! Output files:")
    for file_type, file_path in output_files.items():
        print(f"  {file_type}: {file_path}") 