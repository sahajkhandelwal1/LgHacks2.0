# Quick Start Guide

## Fastest Way to Run Pharos

### Option 1: Using the Run Script (Recommended)

```bash
./run.sh
```

This script will:
- Create virtual environment if needed
- Install all dependencies
- Set up directory structure
- Launch the Streamlit app

### Option 2: Manual Setup

```bash
# 1. Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create directories
mkdir -p models data

# 4. Set up environment variables (optional)
cp .env.example .env
# Edit .env with your API keys if you have them

# 5. Run the app
streamlit run app.py
```

## First Run

1. **The app will automatically create sample crime data** on first run
2. **If you have a Mapbox API key**, add it to `.env` for better routing
3. **If you have an OpenAI API key**, add it to `.env` for AI explanations

## Testing the App

1. Open your browser to `http://localhost:8501`
2. Enter origin: `37.7749, -122.4194` (SF downtown)
3. Enter destination: `37.7849, -122.4094` (SF Mission)
4. Click "Generate Routes"
5. View the comparison map showing fastest vs AI-safe routes

## Using Without API Keys

The app works without API keys! It will:
- Use mock routes when Mapbox key is missing
- Use template-based explanations when OpenAI key is missing
- Generate sample crime data automatically

## Troubleshooting

### Issue: "Module not found"
```bash
pip install -r requirements.txt
```

### Issue: "Permission denied" on run.sh
```bash
chmod +x run.sh
```

### Issue: Port already in use
```bash
streamlit run app.py --server.port 8502
```

## Next Steps

- Add real crime data to `data/` directory
- Get a free Mapbox API key from mapbox.com
- Customize safety weight in the sidebar
- Explore different routes and time settings

