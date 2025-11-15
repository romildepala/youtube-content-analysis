# Product Placement Analysis Tool

A comprehensive toolkit for analyzing product placement effectiveness in YouTube videos.

## Features

- **Visual Analysis**: Frame-by-frame product detection using GPT-4o mini
- **Transcript Analysis**: Product mention detection and sentiment analysis
- **YouTube Analytics**: Retention data and demographic analysis
- **Effectiveness Scoring**: Multi-component scoring system with correlations
- **Standardized Outputs**: JSON and CSV outputs for further analysis

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd product-placement-analysis

# Create and activate a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Environment Setup

Create a `.env` file with your API keys:

```
OPENAI_API_KEY=your_openai_api_key
```

You'll also need a Google Auth Client Secret file for YouTube API access.

## Usage

### Quick Start

```bash
# Run complete product placement analysis
python run_complete_analysis.py
```

### Custom Analysis

```python
from data_collectors import collect_all_data
from effectiveness_analyzer import analyze_effectiveness

# Define your product configuration
product_config = {
    "product_name": "red glasses",
    "product_type": "accessories",
    "product_variants": ["red glasses", "red sunglasses", "red specs"],
    "visual_attributes": {
        "colors": ["red"],
        "shapes": ["rectangular", "oval", "round"]
    }
}

# Collect raw data
raw_data = collect_all_data("Video Name", "output_dir", product_config)

# Analyze effectiveness
results = analyze_effectiveness(raw_data, product_config)
```

## Output Structure

The analysis produces:

1. **Raw Data Collection** (`*_raw_data_*.json`):
   - Transcript analysis with mentions and sentiment
   - Frame analysis with product visibility metrics
   - YouTube analytics with retention data

2. **Effectiveness Analysis** (`*_complete_analysis_*.json`):
   - Overall effectiveness score (0-10)
   - Component scores (visual presence, sentiment, retention, demographics)
   - Correlations between metrics
   - Visualization-ready data

## Key Metrics

- **Visual Presence Rate**: Percentage of frames containing the product
- **Average Product Size**: Average screen coverage of the product
- **Sentiment Score**: Overall sentiment of product mentions (-1 to 1)
- **Mention Proportion**: Time proportion of product mentions
- **Effectiveness Score**: Weighted combination of all metrics

## Project Structure

```
├── run_complete_analysis.py      # Main analysis pipeline
├── data_collectors.py            # Raw data collection modules
├── effectiveness_analyzer.py     # Effectiveness scoring and analysis
├── frame_analysis.py             # Frame analysis with GPT-4o mini
├── youtube_analytics.py          # YouTube API integration
├── video_transcription.py        # Audio transcription
└── test_outputs/                 # Analysis results
```

## License

MIT 