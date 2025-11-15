#!/usr/bin/env python3
"""
Stage-by-stage testing of the product placement analysis pipeline.
Tests each component individually, then tests the complete pipeline.
"""

import os
import sys
import json
import subprocess
import time
from pathlib import Path
from datetime import datetime

try:
    from openai import OpenAI
    openai_available = True
except ImportError:
    openai_available = False

class StageTester:
    """
    Tests each stage of the pipeline individually and then together.
    """
    
    def __init__(self, test_url: str = None):
        self.test_url = test_url or "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        self.video_id = None
        self.test_dir = Path("test_outputs")
        self.test_dir.mkdir(exist_ok=True)
        
        # Test results storage
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "test_url": self.test_url,
            "stages": {},
            "overall_success": False
        }
    
    def log_result(self, stage: str, success: bool, message: str = "", data: dict = None):
        """Log test results for a stage."""
        self.results["stages"][stage] = {
            "success": success,
            "message": message,
            "data": data or {},
            "timestamp": datetime.now().isoformat()
        }
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {stage}: {message}")
    
    def test_stage_1_video_download(self):
        """Test Stage 1: Video Download"""
        print("\n=== Stage 1: Video Download Test ===")
        
        try:
            # Import the downloader
            from youtube_downloader import download_youtube_video, extract_video_id
            
            # Extract video ID
            self.video_id = extract_video_id(self.test_url)
            print(f"Extracted video ID: {self.video_id}")
            
            # Test download
            download_path = self.test_dir / f"{self.video_id}.mp4"
            if download_path.exists():
                download_path.unlink()  # Remove existing file
            
            result = download_youtube_video(self.test_url, str(self.test_dir))
            
            if result and Path(result).exists():
                file_size = Path(result).stat().st_size
                self.log_result("video_download", True, 
                              f"Downloaded {file_size} bytes", 
                              {"file_path": result, "file_size": file_size})
                return True
            else:
                self.log_result("video_download", False, "Download failed")
                return False
                
        except Exception as e:
            self.log_result("video_download", False, f"Error: {str(e)}")
            return False
    
    def test_stage_2_transcription(self):
        """Test Stage 2: Video Transcription"""
        print("\n=== Stage 2: Video Transcription Test ===")
        
        try:
            from video_transcription import transcribe_with_whisper
            
            # Find the downloaded video
            video_files = list(self.test_dir.glob("*.mp4"))
            if not video_files:
                self.log_result("transcription", False, "No video file found")
                return False
            
            video_path = video_files[0]
            output_path = self.test_dir / f"{video_path.stem}_transcript.json"
            
            # Test transcription
            result = transcribe_with_whisper(str(video_path), str(output_path))
            
            if result and Path(result).exists():
                with open(result, 'r') as f:
                    transcript_data = json.load(f)
                
                segments = transcript_data.get('segments', [])
                self.log_result("transcription", True, 
                              f"Transcribed {len(segments)} segments", 
                              {"segments_count": len(segments), "output_path": result})
                return True
            else:
                self.log_result("transcription", False, "Transcription failed")
                return False
                
        except Exception as e:
            self.log_result("transcription", False, f"Error: {str(e)}")
            return False
    
    def test_stage_3_analytics(self):
        """Test Stage 3: YouTube Analytics"""
        print("\n=== Stage 3: YouTube Analytics Test ===")
        
        try:
            from youtube_analytics import fetch_comprehensive_analytics, fetch_analytics
            
            # Test basic analytics first
            basic_result = fetch_analytics(self.video_id)
            
            if basic_result:
                # basic_result is a tuple (output_file, retention_data)
                output_file, retention_data = basic_result
                self.log_result("analytics_basic", True, 
                              "Basic analytics fetched successfully",
                              {"output_file": output_file, "data_keys": list(retention_data.keys()) if retention_data else []})
                
                # Test comprehensive analytics
                comprehensive_result = fetch_comprehensive_analytics(self.video_id)
                
                if comprehensive_result:
                    self.log_result("analytics_comprehensive", True,
                                  "Comprehensive analytics fetched successfully",
                                  {"data_keys": list(comprehensive_result.keys())})
                    return True
                else:
                    self.log_result("analytics_comprehensive", False, "Comprehensive analytics failed")
                    return False
            else:
                self.log_result("analytics_basic", False, "Basic analytics failed")
                return False
                
        except Exception as e:
            self.log_result("analytics", False, f"Error: {str(e)}")
            return False
    
    def prompt_for_product_config(self):
        """
        Prompt the user for a product description, generate a config with GPT-4o, and get approval.
        """
        print("\n=== Product Configuration ===")
        while True:
            product_desc = input("Enter a short description of the product to analyze (e.g. 'white t-shirt', 'Ray-Ban sunglasses'): ").strip()
            if not product_desc:
                print("Please enter a non-empty description.")
                continue
            print(f"\nGenerating product config for: '{product_desc}'\n")
            if openai_available:
                try:
                    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
                    system_prompt = (
                        "You are a product placement analyst. Given a short product description, generate a JSON config "
                        "with keys: product_name, product_type, brand_name (if known), product_variants (list), logo_variants (list), "
                        "visual_attributes (with colors, shapes, materials as lists). Be as complete as possible."
                    )
                    user_prompt = f"Description: {product_desc}"
                    response = client.chat.completions.create(
                        model="gpt-4o",
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt}
                        ],
                        max_tokens=400
                    )
                    config_str = response.choices[0].message.content
                    # Try to extract JSON from the response
                    try:
                        config_json = json.loads(config_str)
                    except Exception:
                        # Try to extract JSON substring
                        import re
                        match = re.search(r'\{.*\}', config_str, re.DOTALL)
                        if match:
                            config_json = json.loads(match.group(0))
                        else:
                            raise ValueError("Could not parse JSON from GPT response.")
                except Exception as e:
                    print(f"Error generating config with GPT-4o: {e}\nFalling back to template.")
                    config_json = self.fallback_product_config(product_desc)
            else:
                config_json = self.fallback_product_config(product_desc)
            print("\nGenerated Product Config:")
            print(json.dumps(config_json, indent=2))
            approve = input("\nApprove this config? (yes/edit/quit): ").strip().lower()
            if approve in ("yes", "y"): 
                return config_json
            elif approve == "edit":
                print("Let's try again. You can enter a new description or add details.")
                continue
            elif approve == "quit":
                print("Exiting test.")
                sys.exit(0)
            else:
                print("Please type 'yes', 'edit', or 'quit'.")

    def fallback_product_config(self, desc):
        # Simple fallback config if GPT is not available
        return {
            "product_name": desc,
            "product_type": "other",
            "brand_name": "",
            "product_variants": [desc],
            "logo_variants": [],
            "visual_attributes": {
                "colors": [],
                "shapes": [],
                "materials": []
            }
        }

    def test_stage_4_product_config(self):
        """Test Stage 4: Product Configuration System (interactive)"""
        print("\n=== Stage 4: Product Configuration Test ===")
        try:
            config_json = self.prompt_for_product_config()
            config_path = self.test_dir / "test_product_config.json"
            with open(config_path, 'w') as f:
                json.dump(config_json, f, indent=2)
            self.log_result("product_config", True, 
                          "Product configuration created and approved interactively",
                          {"config_path": str(config_path), "product_name": config_json.get("product_name")})
            return True
        except Exception as e:
            self.log_result("product_config", False, f"Error: {str(e)}")
            return False
    
    def test_stage_5_frame_analysis(self):
        """Test Stage 5: Frame Analysis"""
        print("\n=== Stage 5: Frame Analysis Test ===")
        
        try:
            from frame_analysis import process_video_frames
            
            # Find the downloaded video
            video_files = list(self.test_dir.glob("*.mp4"))
            if not video_files:
                self.log_result("frame_analysis", False, "No video file found")
                return False
            
            video_path = video_files[0]
            frames_dir = self.test_dir / "frames"
            frames_dir.mkdir(exist_ok=True)
            
            # Load test product config
            config_path = self.test_dir / "test_product_config.json"
            if not config_path.exists():
                self.log_result("frame_analysis", False, "No product config found")
                return False
            
            with open(config_path, 'r') as f:
                product_config = json.load(f)
            
            # Extract video name from the video file
            video_name = video_path.stem
            
            # Test frame analysis (limit to first 10 seconds for testing)
            result = process_video_frames(
                str(video_path), 
                str(frames_dir), 
                video_name,  # Pass video name, not product config
                product_config,  # Pass product config as separate parameter
                max_duration=10  # Limit to 10 seconds for testing
            )
            
            if result and Path(result).exists():
                with open(result, 'r') as f:
                    analysis_data = f.read()
                
                # Count frames analyzed (simple heuristic)
                frame_count = analysis_data.count("Frame:")
                self.log_result("frame_analysis", True,
                              f"Analyzed {frame_count} frames",
                              {"frames_analyzed": frame_count, "output_path": result})
                return True
            else:
                self.log_result("frame_analysis", False, "Frame analysis failed")
                return False
                
        except Exception as e:
            self.log_result("frame_analysis", False, f"Error: {str(e)}")
            return False
    
    def test_stage_7_output_tables(self):
        """Test Stage 7: Generate Output Tables"""
        print("\n=== Stage 7: Generate Output Tables ===")
        
        try:
            from placement_effectiveness_analyzer import analyze_placement_effectiveness
            
            # Load the approved product config
            config_path = self.test_dir / "test_product_config.json"
            if not config_path.exists():
                self.log_result("output_tables", False, "No product config found")
                return False
            
            with open(config_path, 'r') as f:
                product_config = json.load(f)
            
            # Get video name from downloaded file
            video_files = list(self.test_dir.glob("*.mp4"))
            if not video_files:
                self.log_result("output_tables", False, "No video file found")
                return False
            
            video_name = video_files[0].stem
            
            # Generate output tables
            output_files = analyze_placement_effectiveness(video_name, str(self.test_dir), product_config)
            
            if output_files:
                self.log_result("output_tables", True,
                              f"Generated {len(output_files)} output files",
                              {"output_files": output_files})
                return True
            else:
                self.log_result("output_tables", False, "No output files generated")
                return False
                
        except Exception as e:
            self.log_result("output_tables", False, f"Error: {str(e)}")
            return False

    def test_stage_6_full_pipeline(self):
        """Test Stage 6: Full Pipeline Integration"""
        print("\n=== Stage 6: Full Pipeline Integration Test ===")
        
        try:
            # This would test the complete orchestration
            # For now, we'll just verify all components work together
            all_stages_passed = all(
                stage.get("success", False) 
                for stage in self.results["stages"].values()
            )
            
            if all_stages_passed:
                self.log_result("full_pipeline", True, "All stages completed successfully")
                self.results["overall_success"] = True
                return True
            else:
                failed_stages = [
                    stage_name for stage_name, stage_data in self.results["stages"].items()
                    if not stage_data.get("success", False)
                ]
                self.log_result("full_pipeline", False, 
                              f"Failed stages: {', '.join(failed_stages)}")
                return False
                
        except Exception as e:
            self.log_result("full_pipeline", False, f"Error: {str(e)}")
            return False
    
    def run_all_tests(self):
        """Run all stage tests in sequence."""
        print("🚀 Starting Stage-by-Stage Testing")
        print(f"Test URL: {self.test_url}")
        print(f"Output Directory: {self.test_dir}")
        
        # Run each stage
        stages = [
            ("Video Download", self.test_stage_1_video_download),
            ("Transcription", self.test_stage_2_transcription),
            ("Analytics", self.test_stage_3_analytics),
            ("Product Config", self.test_stage_4_product_config),
            ("Frame Analysis", self.test_stage_5_frame_analysis),
            ("Output Tables", self.test_stage_7_output_tables),
            ("Full Pipeline", self.test_stage_6_full_pipeline)
        ]
        
        for stage_name, stage_func in stages:
            try:
                stage_func()
            except Exception as e:
                self.log_result(stage_name.lower().replace(" ", "_"), False, f"Unexpected error: {str(e)}")
        
        # Save results
        results_path = self.test_dir / "test_results.json"
        with open(results_path, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        print(f"\n📊 Test Results saved to: {results_path}")
        print(f"Overall Success: {'✅ YES' if self.results['overall_success'] else '❌ NO'}")
        
        # Show output files if available
        if 'output_tables' in self.results['stages'] and self.results['stages']['output_tables']['success']:
            print(f"\n📋 Output Tables Generated:")
            output_files = self.results['stages']['output_tables']['data'].get('output_files', {})
            for file_type, file_path in output_files.items():
                print(f"  {file_type}: {file_path}")
        
        return self.results["overall_success"]

def main():
    """Main test runner."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Stage-by-stage pipeline testing")
    parser.add_argument("--url", help="YouTube URL to test with")
    parser.add_argument("--clean", action="store_true", help="Clean test outputs before running")
    
    args = parser.parse_args()
    
    # Clean if requested
    if args.clean:
        test_dir = Path("test_outputs")
        if test_dir.exists():
            import shutil
            shutil.rmtree(test_dir)
            print("🧹 Cleaned test outputs")
    
    # Run tests
    tester = StageTester(args.url)
    success = tester.run_all_tests()
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main() 