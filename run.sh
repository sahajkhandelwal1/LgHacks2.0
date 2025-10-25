#!/bin/bash
# Quick start script for Pharos

echo "🚀 Starting Pharos - AI-Safe Walking Routes"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt --quiet

# Check for .env file
if [ ! -f ".env" ]; then
    echo "⚠️  No .env file found. Creating from template..."
    cp .env.example .env
    echo "📝 Please edit .env file with your API keys"
fi

# Create necessary directories
mkdir -p models data

# Run the app
echo ""
echo "🎉 Starting Streamlit app..."
echo "📖 Open your browser at http://localhost:8501"
echo ""
streamlit run app.py

