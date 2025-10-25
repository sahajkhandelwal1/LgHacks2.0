# Pharos - AI-Safe Walking Routes

Pharos is an AI-powered web application that provides walking route recommendations optimized for safety. The system analyzes historical crime data to predict risk scores and balances safety with route efficiency.

## Features

- 🗺️ **Multi-Route Generation**: Generate multiple candidate walking routes between origin and destination
- 🤖 **AI Risk Scoring**: ML model predicts crime risk (0-100) for each street segment
- ⚖️ **Balanced Selection**: Automatically selects route that balances safety and speed
- 📊 **Visual Comparison**: Interactive map showing fastest vs AI-safe routes
- 🎯 **Crime Visualization**: Overlay crime points on map for context
- 💬 **AI Explanations**: Optional GPT-powered explanations of route choices

## Tech Stack

- **Frontend**: Streamlit 1.30+, streamlit-folium
- **Routing**: Mapbox Directions API / OSRM (with fallback)
- **AI/ML**: XGBoost for risk prediction
- **Data Processing**: GeoPandas, Pandas, NumPy
- **Spatial Operations**: Shapely, Rtree
- **Visualization**: Folium, Leaflet.js
- **Optional AI**: OpenAI GPT API for explanations

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd LgHacks2.0
   ```

2. **Create virtual environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env and add your API keys
   ```

5. **Optimize for performance** (recommended)
   ```bash
   python setup_optimized.py
   ```
   This creates optimized data files and pre-trained models for faster startup.

6. **Run the application**
   ```bash
   streamlit run app.py
   ```

## Performance Optimization

The app includes several performance optimizations to handle large crime datasets:

- **Data Sampling**: Reduces 977K records to 18K for faster processing
- **Pre-trained Models**: Cached ML models for instant loading  
- **Optimized Data Format**: Preprocessed CSV files for faster I/O
- **Vectorized Operations**: Efficient data processing with NumPy/Pandas

**Performance Results**:
- Startup time: ~60 seconds → ~0.3 seconds (200x faster!)
- Data size: 200MB → 1.3MB (99% reduction)
- Memory usage: Significantly reduced

## Configuration

### Required API Keys

- **Mapbox API Key** (optional but recommended): Get free API key from [Mapbox](https://www.mapbox.com/)
- **OpenAI API Key** (optional): For AI-generated explanations

### Data Files

The app includes sample crime data for San Francisco. To use real data:

1. Download crime data from [SF Open Data](https://data.sfgov.org/) or [Oakland Open Data](https://data.oaklandca.gov/)
2. Save as CSV with columns: `lat`, `lon`, `datetime`, `crime_type`
3. Update `CRIME_DATA_PATH` in `.env`

## Usage

1. **Enter Origin and Destination**
   - Use format: `latitude,longitude` (e.g., `37.7749, -122.4194`)
   - Example: SF downtown to Mission District

2. **Set Time Parameters**
   - Select day of week
   - Set hour of day (0-23)

3. **Adjust Safety Weight**
   - Higher values prioritize safety over speed
   - Default: 0.7 (balanced)

4. **Generate Routes**
   - Click "Generate Routes" button
   - View comparison map and scoring

## How It Works

### 1. Route Generation
- Uses Mapbox Directions API to generate multiple candidate walking routes
- Falls back to mock routes if API key not available

### 2. AI Risk Scoring
- Trains XGBoost model on historical crime data
- Predicts risk scores (0-100) for each route segment
- Considers location, time, and crime patterns

### 3. Route Selection
- Splits routes into segments (every 15 meters)
- Computes combined cost: `segment_cost = length * (1 + risk_score/100 * safety_weight)`
- Selects route with minimum total cost

### 4. Visualization
- Maps show fastest route (gray) vs AI-safe route (green)
- Overlays crime points as colored markers
- Color-coded by crime type (assault, theft, etc.)

## Project Structure

```
LgHacks2.0/
├── app.py                 # Main Streamlit application
├── config.py              # Configuration settings
├── data_processor.py      # Crime data loading and processing
├── risk_model.py          # AI risk scoring model
├── routing.py             # Route generation (Mapbox/OSRM)
├── route_selector.py      # Route selection algorithm
├── map_visualizer.py      # Folium map visualization
├── explainer.py           # AI route explanations
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
└── README.md             # This file
```

## Data Requirements

Crime data CSV should have columns:
- `lat`: Latitude
- `lon`: Longitude
- `datetime`: Date and time
- `crime_type`: Type of crime (assault, theft, burglary, etc.)

## Model Training

The XGBoost model trains automatically on first run using:
- Location features (lat, lon)
- Temporal features (day of week, hour)
- Crime type severity weighting

Model is saved to `models/risk_model.pkl` for reuse.

## Limitations

- Current implementation uses sample data for SF downtown
- Requires real crime datasets for production use
- Mapbox API rate limits apply (free tier available)
- Accuracy depends on quality and recency of crime data

## Future Enhancements

- [ ] Real-time traffic and lighting data
- [ ] Pedestrian infrastructure analysis
- [ ] Community safety reports integration
- [ ] Mobile app version
- [ ] Multi-modal routing (walking + transit)

## License

MIT License - See LICENSE file for details

## Contributors

Built for LgHacks 2.0 Hackathon

## Acknowledgments

- San Francisco Open Data Portal
- Mapbox for routing API
- OpenStreetMap for street data
