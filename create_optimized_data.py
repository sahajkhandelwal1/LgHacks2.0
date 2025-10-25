#!/usr/bin/env python3
"""
Create an optimized, preprocessed data file for faster loading.
This script samples and preprocesses the crime data once.
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime

def create_optimized_data():
    """Create optimized crime data file."""
    print("🚀 Creating optimized crime data file...")
    print("=" * 50)
    
    # Check if source data exists
    source_file = 'data/sf_crime_data.csv'
    if not os.path.exists(source_file):
        print(f"❌ Source file not found: {source_file}")
        return False
    
    try:
        # Load and sample data
        print("📊 Loading source data...")
        df = pd.read_csv(source_file)
        print(f"📈 Original records: {len(df):,}")
        
        # Sample data for performance
        if len(df) > 20000:
            df = df.sample(n=20000, random_state=42)
            print(f"📊 Sampled to: {len(df):,} records")
        
        # Clean and preprocess
        print("🧹 Cleaning data...")
        
        # Remove rows with missing coordinates
        df = df.dropna(subset=['Latitude', 'Longitude'])
        
        # Map columns to expected format
        df_optimized = pd.DataFrame({
            'lat': df['Latitude'],
            'lon': df['Longitude'],
            'datetime': df['Incident Datetime'],
            'crime_type': df['Incident Category']
        })
        
        # Parse datetime
        print("📅 Processing datetime...")
        df_optimized['datetime'] = pd.to_datetime(df_optimized['datetime'])
        df_optimized['day_of_week'] = df_optimized['datetime'].dt.dayofweek
        df_optimized['hour'] = df_optimized['datetime'].dt.hour
        
        # Remove any remaining NaN values
        df_optimized = df_optimized.dropna()
        
        # Save optimized data
        output_file = 'data/sf_crime_optimized.csv'
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        df_optimized.to_csv(output_file, index=False)
        
        print(f"✅ Optimized data saved to: {output_file}")
        print(f"📊 Final records: {len(df_optimized):,}")
        print(f"💾 File size: {os.path.getsize(output_file) / (1024*1024):.1f} MB")
        
        # Show sample of data
        print("\n📋 Sample data:")
        print(df_optimized.head())
        
        print("\n🎉 Data optimization completed!")
        print("💡 Use this optimized file for faster app startup")
        
        return True
        
    except Exception as e:
        print(f"❌ Error during optimization: {e}")
        return False

if __name__ == "__main__":
    success = create_optimized_data()
    exit(0 if success else 1)
