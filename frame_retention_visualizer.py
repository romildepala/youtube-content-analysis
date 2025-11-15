#!/usr/bin/env python3
"""
Frame-by-frame effectiveness visualization for product placement analysis.
Generates data that can be overlaid on retention graphs to show effectiveness metrics at each frame.
"""

import json
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path

class FrameRetentionVisualizer:
    """Generates frame-by-frame effectiveness data for retention graph overlay."""
    
    def __init__(self, raw_data: Dict[str, Any], product_config: Dict[str, Any]):
        self.raw_data = raw_data
        self.product_config = product_config
        self.product_name = product_config.get('product_name', 'Unknown Product')
    
    def generate_frame_effectiveness_data(self) -> Dict[str, Any]:
        """Generate effectiveness metrics for each frame that can be overlaid on retention graphs."""
        
        frame_data = self.raw_data.get('frame_analysis', {})
        transcript_data = self.raw_data.get('transcript_analysis', {})
        analytics_data = self.raw_data.get('youtube_analytics', {})
        
        frames = frame_data.get('frames', [])
        retention_data = analytics_data.get('retention_data', [])
        
        # Generate frame-by-frame effectiveness data
        frame_effectiveness = []
        
        for frame in frames:
            frame_metrics = self._calculate_frame_effectiveness(frame, transcript_data, retention_data)
            frame_effectiveness.append(frame_metrics)
        
        # Calculate rolling averages and trends
        enhanced_data = self._enhance_with_trends(frame_effectiveness)
        
        return {
            "frame_effectiveness_data": {
                "product_name": self.product_name,
                "frames": enhanced_data,
                "summary_stats": self._calculate_summary_stats(enhanced_data),
                "correlation_analysis": self._calculate_frame_correlations(enhanced_data, retention_data),
                "generation_timestamp": datetime.now().isoformat()
            }
        }
    
    def _calculate_frame_effectiveness(self, frame: Dict[str, Any], transcript_data: Dict[str, Any], retention_data: List[Dict]) -> Dict[str, Any]:
        """Calculate effectiveness metrics for a single frame."""
        
        timestamp = frame.get('timestamp', 0)
        
        # Visual effectiveness metrics
        visual_presence = 1 if frame.get('product_visible', False) else 0
        product_size = frame.get('product_size_percent', 0.0)
        clutter_score = frame.get('clutter_score', 5)
        visibility_score = frame.get('visibility_score', 0)
        placement_quality = frame.get('placement_quality', 0)
        
        # Calculate visual effectiveness score for this frame
        visual_effectiveness = self._calculate_frame_visual_score(
            visual_presence, product_size, clutter_score, visibility_score, placement_quality
        )
        
        # Sentiment and mention data for this timestamp
        sentiment_data = self._get_sentiment_at_timestamp(timestamp, transcript_data)
        
        # Retention data for this timestamp
        retention_at_frame = self._get_retention_at_timestamp(timestamp, retention_data)
        
        return {
            "timestamp": timestamp,
            "frame_number": frame.get('frame_number', 0),
            "visual_metrics": {
                "product_visible": visual_presence,
                "product_size_percent": product_size,
                "clutter_score": clutter_score,
                "visibility_score": visibility_score,
                "placement_quality": placement_quality,
                "visual_effectiveness": visual_effectiveness
            },
            "sentiment_metrics": {
                "sentiment_score": sentiment_data.get('sentiment_score', 0.0),
                "mention_present": sentiment_data.get('mention_present', False),
                "mention_text": sentiment_data.get('mention_text', ''),
                "sentiment_effectiveness": sentiment_data.get('sentiment_effectiveness', 5.0)
            },
            "retention_metrics": {
                "audience_watch_ratio": retention_at_frame.get('audience_watch_ratio', None),
                "relative_retention": retention_at_frame.get('relative_retention', None),
                "retention_effectiveness": retention_at_frame.get('retention_effectiveness', 5.0)
            },
            "combined_effectiveness": self._calculate_combined_frame_effectiveness(
                visual_effectiveness, 
                sentiment_data.get('sentiment_effectiveness', 5.0),
                retention_at_frame.get('retention_effectiveness', 5.0)
            )
        }
    
    def _calculate_frame_visual_score(self, visual_presence: int, product_size: float, 
                                    clutter_score: int, visibility_score: int, 
                                    placement_quality: int) -> float:
        """Calculate visual effectiveness score for a single frame."""
        
        if not visual_presence:
            return 0.0
        
        # Normalize scores to 0-10 scale
        size_score = min(product_size / 10, 10)  # Normalize size to 0-10
        visibility_norm = visibility_score / 10  # Already 0-10
        quality_norm = placement_quality / 10     # Already 0-10
        
        # Clutter penalty (higher clutter = lower score)
        clutter_penalty = max(0, (clutter_score - 5) / 5)  # Penalty for high clutter
        
        # Weighted visual score
        visual_score = (
            size_score * 0.3 +
            visibility_norm * 0.3 +
            quality_norm * 0.3 -
            clutter_penalty * 0.1
        )
        
        return max(0, min(10, visual_score))
    
    def _get_sentiment_at_timestamp(self, timestamp: int, transcript_data: Dict[str, Any]) -> Dict[str, Any]:
        """Get sentiment and mention data for a specific timestamp."""
        
        mentions = transcript_data.get('explicit_mentions', [])
        overall_sentiment = transcript_data.get('sentiment_score', 0.0)
        
        # Find mentions that overlap with this timestamp
        frame_mentions = []
        for mention in mentions:
            mention_start = mention.get('timestamp', 0)
            mention_end = mention.get('end_time', mention_start + 1)
            
            if mention_start <= timestamp <= mention_end:
                frame_mentions.append(mention)
        
        if frame_mentions:
            # Calculate sentiment effectiveness for this frame
            sentiment_effectiveness = self._calculate_sentiment_effectiveness(
                overall_sentiment, len(frame_mentions)
            )
            
            return {
                "sentiment_score": overall_sentiment,
                "mention_present": True,
                "mention_text": "; ".join([m.get('text', '') for m in frame_mentions]),
                "sentiment_effectiveness": sentiment_effectiveness
            }
        else:
            return {
                "sentiment_score": overall_sentiment,
                "mention_present": False,
                "mention_text": "",
                "sentiment_effectiveness": 5.0  # Neutral when no mentions
            }
    
    def _calculate_sentiment_effectiveness(self, sentiment_score: float, mention_count: int) -> float:
        """Calculate sentiment effectiveness score."""
        
        # Convert sentiment score (-1 to 1) to 0-10 scale
        sentiment_normalized = (sentiment_score + 1) * 5
        
        # Factor in mention frequency
        mention_factor = min(mention_count * 2, 10)  # Scale mentions to 0-10
        
        # Weighted sentiment effectiveness
        sentiment_effectiveness = (sentiment_normalized * 0.7 + mention_factor * 0.3)
        
        return max(0, min(10, sentiment_effectiveness))
    
    def _get_retention_at_timestamp(self, timestamp: int, retention_data: List[Dict]) -> Dict[str, Any]:
        """Get retention data for a specific timestamp."""
        
        if not retention_data:
            return {
                "audience_watch_ratio": None,
                "relative_retention": None,
                "retention_effectiveness": 5.0  # Neutral default
            }
        
        # Find closest retention point
        closest_retention = None
        min_distance = float('inf')
        
        for retention_point in retention_data:
            retention_time = retention_point.get('timestamp', 0)
            distance = abs(retention_time - timestamp)
            
            if distance < min_distance:
                min_distance = distance
                closest_retention = retention_point
        
        if closest_retention:
            watch_ratio = closest_retention.get('audienceWatchRatio', 0)
            relative_retention = closest_retention.get('relativeRetentionPerformance', 1.0)
            
            # Calculate retention effectiveness
            retention_effectiveness = min(watch_ratio * 12.5, 10)  # Scale 0.8 to 10
            
            return {
                "audience_watch_ratio": watch_ratio,
                "relative_retention": relative_retention,
                "retention_effectiveness": retention_effectiveness
            }
        else:
            return {
                "audience_watch_ratio": None,
                "relative_retention": None,
                "retention_effectiveness": 5.0
            }
    
    def _calculate_combined_frame_effectiveness(self, visual_effectiveness: float, 
                                              sentiment_effectiveness: float, 
                                              retention_effectiveness: float) -> float:
        """Calculate combined effectiveness score for a frame using the same weights as overall score."""
        
        weights = {
            "visual_presence": 0.3,
            "sentiment_impact": 0.25,
            "audience_retention": 0.3,
            "demographic_alignment": 0.15
        }
        
        # Use same weights as overall effectiveness calculation
        combined_score = (
            visual_effectiveness * weights["visual_presence"] +
            sentiment_effectiveness * weights["sentiment_impact"] +
            retention_effectiveness * weights["audience_retention"] +
            5.0 * weights["demographic_alignment"]  # Default demographic score
        )
        
        return round(combined_score, 2)
    
    def _enhance_with_trends(self, frame_effectiveness: List[Dict]) -> List[Dict]:
        """Add rolling averages and trend indicators to frame data."""
        
        if len(frame_effectiveness) < 3:
            return frame_effectiveness
        
        enhanced_frames = []
        
        for i, frame in enumerate(frame_effectiveness):
            # Calculate rolling averages (3-frame window)
            start_idx = max(0, i - 1)
            end_idx = min(len(frame_effectiveness), i + 2)
            
            window = frame_effectiveness[start_idx:end_idx]
            
            # Rolling averages
            avg_visual = np.mean([f['visual_metrics']['visual_effectiveness'] for f in window])
            avg_sentiment = np.mean([f['sentiment_metrics']['sentiment_effectiveness'] for f in window])
            avg_combined = np.mean([f['combined_effectiveness'] for f in window])
            
            # Trend indicators
            if i > 0:
                visual_trend = frame['visual_metrics']['visual_effectiveness'] - frame_effectiveness[i-1]['visual_metrics']['visual_effectiveness']
                sentiment_trend = frame['sentiment_metrics']['sentiment_effectiveness'] - frame_effectiveness[i-1]['sentiment_metrics']['sentiment_effectiveness']
                combined_trend = frame['combined_effectiveness'] - frame_effectiveness[i-1]['combined_effectiveness']
            else:
                visual_trend = 0
                sentiment_trend = 0
                combined_trend = 0
            
            # Add trend data to frame
            frame['trends'] = {
                "rolling_avg_visual": round(avg_visual, 2),
                "rolling_avg_sentiment": round(avg_sentiment, 2),
                "rolling_avg_combined": round(avg_combined, 2),
                "visual_trend": round(visual_trend, 2),
                "sentiment_trend": round(sentiment_trend, 2),
                "combined_trend": round(combined_trend, 2)
            }
            
            enhanced_frames.append(frame)
        
        return enhanced_frames
    
    def _calculate_summary_stats(self, frame_effectiveness: List[Dict]) -> Dict[str, Any]:
        """Calculate summary statistics for the frame effectiveness data."""
        
        if not frame_effectiveness:
            return {}
        
        visual_scores = [f['visual_metrics']['visual_effectiveness'] for f in frame_effectiveness]
        sentiment_scores = [f['sentiment_metrics']['sentiment_effectiveness'] for f in frame_effectiveness]
        combined_scores = [f['combined_effectiveness'] for f in frame_effectiveness]
        
        return {
            "total_frames": len(frame_effectiveness),
            "frames_with_product": sum(1 for f in frame_effectiveness if f['visual_metrics']['product_visible']),
            "frames_with_mentions": sum(1 for f in frame_effectiveness if f['sentiment_metrics']['mention_present']),
            "avg_visual_effectiveness": round(np.mean(visual_scores), 2),
            "avg_sentiment_effectiveness": round(np.mean(sentiment_scores), 2),
            "avg_combined_effectiveness": round(np.mean(combined_scores), 2),
            "max_visual_effectiveness": round(max(visual_scores), 2),
            "max_sentiment_effectiveness": round(max(sentiment_scores), 2),
            "max_combined_effectiveness": round(max(combined_scores), 2)
        }
    
    def _calculate_frame_correlations(self, frame_effectiveness: List[Dict], retention_data: List[Dict]) -> Dict[str, float]:
        """Calculate correlations between effectiveness metrics and retention."""
        
        if not frame_effectiveness or not retention_data:
            return {}
        
        # Extract time series data
        timestamps = [f['timestamp'] for f in frame_effectiveness]
        visual_scores = [f['visual_metrics']['visual_effectiveness'] for f in frame_effectiveness]
        sentiment_scores = [f['sentiment_metrics']['sentiment_effectiveness'] for f in frame_effectiveness]
        combined_scores = [f['combined_effectiveness'] for f in frame_effectiveness]
        
        # Get retention values at frame timestamps
        retention_values = []
        for timestamp in timestamps:
            retention_at_time = self._get_retention_at_timestamp(timestamp, retention_data)
            retention_values.append(retention_at_time.get('audience_watch_ratio', 0.5))
        
        # Calculate correlations
        correlations = {}
        
        if len(visual_scores) > 1 and len(retention_values) > 1:
            visual_corr = np.corrcoef(visual_scores, retention_values)[0, 1]
            correlations["visual_effectiveness_vs_retention"] = round(visual_corr if not np.isnan(visual_corr) else 0.0, 3)
        
        if len(sentiment_scores) > 1 and len(retention_values) > 1:
            sentiment_corr = np.corrcoef(sentiment_scores, retention_values)[0, 1]
            correlations["sentiment_effectiveness_vs_retention"] = round(sentiment_corr if not np.isnan(sentiment_corr) else 0.0, 3)
        
        if len(combined_scores) > 1 and len(retention_values) > 1:
            combined_corr = np.corrcoef(combined_scores, retention_values)[0, 1]
            correlations["combined_effectiveness_vs_retention"] = round(combined_corr if not np.isnan(combined_corr) else 0.0, 3)
        
        return correlations

def generate_frame_effectiveness_data(raw_data: Dict[str, Any], product_config: Dict[str, Any]) -> Dict[str, Any]:
    """Main function to generate frame-by-frame effectiveness data."""
    
    visualizer = FrameRetentionVisualizer(raw_data, product_config)
    return visualizer.generate_frame_effectiveness_data()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate frame-by-frame effectiveness data for retention graph overlay")
    parser.add_argument("raw_data_file", help="Path to raw data JSON file")
    parser.add_argument("product_config", help="Path to product configuration JSON file")
    parser.add_argument("output_file", help="Path to save frame effectiveness data")
    
    args = parser.parse_args()
    
    # Load data
    with open(args.raw_data_file, 'r') as f:
        raw_data = json.load(f)
    
    with open(args.product_config, 'r') as f:
        product_config = json.load(f)
    
    # Generate frame effectiveness data
    frame_data = generate_frame_effectiveness_data(raw_data, product_config)
    
    # Save results
    with open(args.output_file, 'w') as f:
        json.dump(frame_data, f, indent=2)
    
    print(f"Frame effectiveness data generated! Results saved to: {args.output_file}")
    
    # Print summary
    summary = frame_data['frame_effectiveness_data']['summary_stats']
    print(f"\n📊 Frame Effectiveness Summary:")
    print(f"Total Frames: {summary.get('total_frames', 0)}")
    print(f"Frames with Product: {summary.get('frames_with_product', 0)}")
    print(f"Frames with Mentions: {summary.get('frames_with_mentions', 0)}")
    print(f"Average Combined Effectiveness: {summary.get('avg_combined_effectiveness', 0)}/10") 