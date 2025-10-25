#!/usr/bin/env python3
"""
Pre-train the risk model for faster app startup.
Run this script once to create the pre-trained model file.
"""

import os
import sys
from data_processor import CrimeDataProcessor
from risk_model import initialize_risk_scorer

def main():
    """Pre-train the risk model."""
    print("🚀 Pre-training risk model for faster app startup...")
    print("=" * 60)
    
    # Check if data file exists
    crime_data_path = 'data/sf_crime_data.csv'
    if not os.path.exists(crime_data_path):
        print(f"❌ Crime data file not found: {crime_data_path}")
        print("Please ensure the crime data CSV file is in the data/ directory")
        return False
    
    try:
        # Initialize data processor (this will sample the data)
        print("📊 Loading and sampling crime data...")
        processor = CrimeDataProcessor(crime_data_path)
        print(f"✅ Loaded {len(processor.crime_gdf)} records")
        
        # Initialize risk scorer (this will train and save the model)
        print("🤖 Training risk model...")
        risk_scorer = initialize_risk_scorer(crime_data_path)
        
        # Test the model
        print("🧪 Testing model...")
        test_route = [(37.7749, -122.4194), (37.7849, -122.4094)]
        scores = risk_scorer.score_route_segments(test_route, day_of_week=0, hour=20)
        print(f"✅ Model test successful - scores: {scores[:3]}...")
        
        print("=" * 60)
        print("🎉 Model pre-training completed successfully!")
        print("💡 The app will now start much faster on subsequent runs.")
        print("🗂️ Pre-trained model saved to: models/risk_model.pkl")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during model pre-training: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
