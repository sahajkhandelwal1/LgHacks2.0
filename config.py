"""Configuration settings for Pharos."""
import os
from dotenv import load_dotenv

load_dotenv()

# API Keys
MAPBOX_API_KEY = os.getenv("MAPBOX_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# Data paths
CRIME_DATA_PATH = os.getenv("CRIME_DATA_PATH", "data/sf_crime_optimized.csv")

# Mapbox API settings
MAPBOX_DIRECTIONS_URL = "https://api.mapbox.com/directions/v5/mapbox/walking"

# Model settings
RISK_MODEL_PATH = "models/risk_model.pkl"
SEGMENT_LENGTH_METERS = 15  # Distance between nodes for risk scoring

# Route selection parameters
SAFETY_WEIGHT = 0.7  # Weight for safety (vs speed)
DEFAULT_AVOID_CRIME_WEIGHT = 1.0  # Baseline cost multiplier

# Explanation settings
USE_OPENAI_EXPLANATIONS = True if OPENAI_API_KEY else False

