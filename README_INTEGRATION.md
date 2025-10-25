# Pharos - AI-Powered Route Planning

A full-stack application combining a Next.js TypeScript frontend with a Python FastAPI backend for intelligent route planning with safety analysis.

## 🏗️ Architecture

- **Frontend**: Next.js 16 with TypeScript, React 19, Mapbox GL, Tailwind CSS
- **Backend**: FastAPI with Python for route generation and safety analysis
- **APIs**: Mapbox for routing, Google Maps for geocoding, crime data for safety scoring

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- Node.js 18+
- pnpm (will be installed automatically)

### Installation

1. **Clone and setup Python environment:**
```bash
git clone <repository>
cd LgHacks2.0
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **Setup environment variables:**
```bash
cp .env.example .env
# Edit .env with your API keys:
# MAPBOX_API_KEY=your_mapbox_key
# GOOGLE_MAPS_API_KEY=your_google_key
```

3. **Install frontend dependencies:**
```bash
cd frontend
pnpm install
cd ..
```

### Running the Application

#### Option 1: Run Everything (Recommended)
```bash
./run_all.sh
```

#### Option 2: Run Separately

**Backend only:**
```bash
./run_backend.sh
```

**Frontend only:**
```bash
./run_frontend.sh
```

### Access Points

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## 🔧 Development

### Backend Development

The FastAPI backend provides two main endpoints:

- `POST /api/routes` - Generate multiple routes between origin and destination
- `POST /api/analyze-safety` - Analyze route safety using crime data

**Key files:**
- `api_server.py` - FastAPI application
- `routing.py` - Route generation logic
- `risk_model.py` - Safety analysis
- `data_processor.py` - Crime data processing

### Frontend Development

The Next.js frontend is a modern React application with:

- **Map Integration**: Mapbox GL for interactive maps
- **Route Visualization**: Multiple route types with different colors
- **Safety Analysis**: Real-time safety scoring and explanations
- **Navigation Mode**: Turn-by-turn navigation

**Key files:**
- `frontend/app/page.tsx` - Main application
- `frontend/components/map-view.tsx` - Map component
- `frontend/components/route-selector.tsx` - Route selection
- `frontend/public/map.html` - Mapbox integration

## 📊 API Endpoints

### POST /api/routes

Generate multiple routes between two addresses.

**Request:**
```json
{
  "origin": "Chase Center, San Francisco",
  "destination": "Ghirardelli Square, San Francisco"
}
```

**Response:**
```json
{
  "routes": [
    {
      "geometry": {...},
      "distance": 1500,
      "duration": 1200,
      "steps": [...],
      "index": 0
    }
  ],
  "origin": {"lat": 37.7680, "lng": -122.3877},
  "destination": {"lat": 37.8059, "lng": -122.4200}
}
```

### POST /api/analyze-safety

Analyze route safety and assign route types.

**Request:**
```json
{
  "routes": [...],
  "origin": {"lat": 37.7680, "lng": -122.3877},
  "destination": {"lat": 37.8059, "lng": -122.4200}
}
```

**Response:**
```json
{
  "routes": [
    {
      "type": "safest",
      "safetyScore": 85,
      "explanation": "This route prioritizes safety...",
      "crimeStats": {
        "total": 5,
        "violent": 1,
        "property": 4
      }
    }
  ]
}
```

## 🗺️ Route Types

- **Safest**: Highest safety score, avoids high-crime areas
- **Fastest**: Shortest duration, may pass through riskier areas
- **Balanced**: Good compromise between safety and speed
- **Best**: Optimal overall route (when only one available)

## 🛡️ Safety Analysis

The system analyzes routes using:

- **Crime Data**: San Francisco crime incidents from 2023
- **Risk Scoring**: AI model trained on historical crime patterns
- **Real-time Analysis**: Current time and day of week factors
- **Geographic Analysis**: Proximity to high-crime areas

## 🚀 Production Deployment

### Build for Production

1. **Build frontend:**
```bash
cd frontend
pnpm build
cd ..
```

2. **Run production server:**
```bash
uvicorn api_server:app --host 0.0.0.0 --port 8000
```

### Environment Variables

Required environment variables:
- `MAPBOX_API_KEY` - Mapbox API key for routing and maps
- `GOOGLE_MAPS_API_KEY` - Google Maps API key for geocoding
- `CRIME_DATA_PATH` - Path to crime data CSV file

## 🔍 Troubleshooting

### Common Issues

1. **Import errors**: Make sure all dependencies are installed
2. **API key errors**: Verify your API keys in `.env`
3. **Frontend not loading**: Check if backend is running on port 8000
4. **Map not showing**: Verify Mapbox API key is valid

### Debug Mode

Enable debug logging:
```bash
export DEBUG=1
./run_all.sh
```

## 📁 Project Structure

```
LgHacks2.0/
├── api_server.py              # FastAPI backend
├── routing.py                 # Route generation
├── risk_model.py              # Safety analysis
├── data_processor.py           # Crime data processing
├── frontend/                   # Next.js frontend
│   ├── app/                   # Next.js app directory
│   ├── components/            # React components
│   ├── public/                # Static assets
│   └── package.json           # Frontend dependencies
├── data/                      # Crime data files
├── models/                    # Pre-trained ML models
├── requirements.txt           # Python dependencies
├── run_backend.sh             # Backend startup script
├── run_frontend.sh            # Frontend startup script
└── run_all.sh                 # Full application startup
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.
