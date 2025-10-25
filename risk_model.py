"""AI risk scoring model for street nodes."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import pickle
import os
from typing import List, Tuple
from shapely.geometry import Point
from data_processor import CrimeDataProcessor
import config


class RiskScorer:
    """AI model to predict crime risk scores for street nodes."""
    
    def __init__(self, crime_processor: CrimeDataProcessor):
        """
        Initialize the risk scorer.
        
        Args:
            crime_processor: CrimeDataProcessor instance for querying crime data
        """
        self.crime_processor = crime_processor
        self.model = None
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize or load the risk prediction model."""
        # Check if pre-trained model exists
        if os.path.exists(config.RISK_MODEL_PATH):
            self._load_model()
        else:
            self._train_model()
    
    def _load_model(self):
        """Load pre-trained model from disk."""
        print(f"📁 Loading pre-trained model from {config.RISK_MODEL_PATH}")
        with open(config.RISK_MODEL_PATH, 'rb') as f:
            self.model = pickle.load(f)
        print("✅ Model loaded successfully")
    
    def _train_model(self):
        """Train Random Forest model on crime data with performance optimization."""
        print("🤖 Training risk model...")
        
        # Create training data from crime incidents
        crime_gdf = self.crime_processor.crime_gdf
        
        if crime_gdf is None or len(crime_gdf) == 0:
            # Create a dummy model that returns moderate risk
            self.model = None
            return
        
        # Sample for faster training (use max 10K records)
        if len(crime_gdf) > 10000:
            crime_gdf = crime_gdf.sample(n=10000, random_state=42)
            print(f"📊 Using {len(crime_gdf)} records for model training")
        
        # Extract features efficiently using vectorized operations
        valid_data = crime_gdf.dropna(subset=['lat', 'lon'])
        
        if len(valid_data) == 0:
            self.model = None
            return
        
        # Features: lat, lon, day_of_week, hour
        X = valid_data[['lat', 'lon', 'day_of_week', 'hour']].values
        
        # Crime type as severity indicator
        y = valid_data['crime_type'].apply(self._get_crime_severity).values
        
        # Create negative samples (no crime areas) - use fewer for faster training
        n_negative = min(len(valid_data), 5000)  # Limit negative samples
        negative_lats = np.random.uniform(37.70, 37.80, n_negative)
        negative_lons = np.random.uniform(-122.50, -122.40, n_negative)
        negative_days = np.random.randint(0, 7, n_negative)
        negative_hours = np.random.randint(0, 24, n_negative)
        
        X_negative = np.column_stack([negative_lats, negative_lons, negative_days, negative_hours])
        y_negative = np.zeros(n_negative)
        
        # Combine positive and negative samples
        X_combined = np.vstack([X, X_negative])
        y_combined = np.hstack([y, y_negative])
        
        # Train Random Forest model with optimized parameters
        self.model = RandomForestClassifier(
            n_estimators=50,  # Reduced for faster training
            max_depth=4,      # Reduced for faster training
            random_state=42,
            n_jobs=-1         # Use all CPU cores
        )
        
        print("🔄 Training model...")
        self.model.fit(X_combined, y_combined)
        
        # Save model
        os.makedirs(os.path.dirname(config.RISK_MODEL_PATH), exist_ok=True)
        with open(config.RISK_MODEL_PATH, 'wb') as f:
            pickle.dump(self.model, f)
        
        print(f"✅ Model trained and saved to {config.RISK_MODEL_PATH}")
    
    def _get_crime_severity(self, crime_type: str) -> int:
        """Map crime type to severity score (0-4) with higher variance."""
        # Handle NaN or None values
        if pd.isna(crime_type) or crime_type is None:
            return 1  # Default severity for missing data
        
        severity_map = {
            'assault': 4,      # Most severe
            'burglary': 3,     # High severity
            'theft': 2,        # Medium severity
            'vandalism': 1,    # Low severity
            'other': 1         # Default low severity
        }
        return severity_map.get(str(crime_type).lower(), 1)
    
    def predict_risk(self, lat: float, lon: float, day_of_week: int = 0, 
                    hour: int = 20) -> float:
        """
        Predict risk score for a location.
        
        Args:
            lat: Latitude
            lon: Longitude
            day_of_week: Day of week (0=Monday, 6=Sunday)
            hour: Hour of day (0-23)
        
        Returns:
            Risk score 0-100
        """
        if self.model is None:
            # Fallback: use simple heuristic based on nearby crimes
            return self._heuristic_risk(lat, lon)
        
        # Predict using model
        features = np.array([[lat, lon, day_of_week, hour]])
        prediction = self.model.predict_proba(features)[0]
        
        # Convert to 0-100 scale with higher variance
        # Higher severity = higher risk, with more dramatic scaling
        base_risk = sum(prediction[i] * i for i in range(len(prediction))) * 30
        
        # Add time-based risk factors
        time_factor = 1.0
        if hour >= 22 or hour <= 6:  # Night time
            time_factor = 1.5
        elif hour >= 18:  # Evening
            time_factor = 1.2
        
        # Add day-based risk factors
        day_factor = 1.0
        if day_of_week >= 5:  # Weekend
            day_factor = 1.3
        
        # Apply factors and ensure good variance
        risk_score = base_risk * time_factor * day_factor
        
        # Add some randomness for more realistic variance
        import random
        random_factor = random.uniform(0.8, 1.2)
        risk_score *= random_factor
        
        return min(100, max(5, risk_score))  # Minimum 5, maximum 100
    
    def _heuristic_risk(self, lat: float, lon: float) -> float:
        """Fallback heuristic risk scoring based on nearby crimes."""
        point = Point(lon, lat)
        nearby = self.crime_processor.get_crimes_near_point(point, radius_meters=200)
        
        if len(nearby) == 0:
            return 15.0  # Base risk even with no crimes
        
        # Deduplicate crimes in the same area to prevent double counting
        nearby = self._deduplicate_crimes(nearby)
        
        # Calculate risk with proper aggregation to prevent scores > 100
        crime_count = len(nearby)
        
        # Base risk with logarithmic scaling to prevent excessive scores
        if crime_count == 0:
            base_risk = 5
        elif crime_count <= 5:
            base_risk = 10 + (crime_count * 8)  # 10-50 for 0-5 crimes
        elif crime_count <= 15:
            base_risk = 50 + ((crime_count - 5) * 3)  # 50-80 for 5-15 crimes
        else:
            base_risk = 80 + min(20, (crime_count - 15) * 1)  # 80-100 for 15+ crimes
        
        # Add severity weighting with diminishing returns
        severity_bonus = 0
        crime_types = nearby['crime_type'].value_counts()
        
        for crime_type, count in crime_types.items():
            if crime_type == 'assault':
                # Diminishing returns: 15 + 7.5 + 5 + 3.75 + 3 + 2.5...
                bonus = sum(15 / (i + 1) for i in range(min(count, 8)))
                severity_bonus += bonus
            elif crime_type == 'burglary':
                bonus = sum(10 / (i + 1) for i in range(min(count, 8)))
                severity_bonus += bonus
            elif crime_type in ['theft', 'vandalism']:
                bonus = sum(5 / (i + 1) for i in range(min(count, 8)))
                severity_bonus += bonus
        
        total_risk = base_risk + severity_bonus
        
        # Add some randomness for realistic variance (reduced)
        import random
        random_factor = random.uniform(0.9, 1.1)  # Reduced variance
        total_risk *= random_factor
        
        # Ensure risk score is properly capped
        return min(100, max(5, total_risk))  # Minimum 5, maximum 100
    
    def score_route_segments(self, route_coords: List[Tuple[float, float]], 
                           day_of_week: int = 0, hour: int = 20) -> List[float]:
        """
        Score multiple route segments.
        
        Args:
            route_coords: List of (lat, lon) tuples
            day_of_week: Day of week
            hour: Hour of day
        
        Returns:
            List of risk scores (0-100) for each segment
        """
        risk_scores = []
        for lat, lon in route_coords:
            risk = self.predict_risk(lat, lon, day_of_week, hour)
            risk_scores.append(risk)
        
        return risk_scores
    
    def _deduplicate_crimes(self, crimes_df):
        """Remove duplicate crimes in the same area to prevent double counting."""
        if len(crimes_df) == 0:
            return crimes_df
        
        # Group crimes by rounded coordinates (within ~50m)
        crimes_df = crimes_df.copy()
        crimes_df['lat_rounded'] = crimes_df['lat'].round(3)  # ~100m precision
        crimes_df['lon_rounded'] = crimes_df['lon'].round(3)
        
        # Keep only one crime per rounded location
        deduplicated = crimes_df.drop_duplicates(subset=['lat_rounded', 'lon_rounded', 'crime_type'])
        
        return deduplicated.drop(['lat_rounded', 'lon_rounded'], axis=1)
    
    def analyze_route_safety(self, coordinates: List[List[float]], 
                           day_of_week: int = 0, hour: int = 20) -> dict:
        """
        Analyze route safety for API integration.
        
        Args:
            coordinates: List of [lon, lat] coordinates (GeoJSON format)
            day_of_week: Day of week (0=Monday, 6=Sunday)
            hour: Hour of day (0-23)
            
        Returns:
            Dictionary with safety analysis results
        """
        try:
            # Convert coordinates to (lat, lon) format
            route_coords = [(coord[1], coord[0]) for coord in coordinates]
            
            # Sample every 10th point for performance
            sample_points = route_coords[::10]
            
            if not sample_points:
                return {
                    'score': 50,
                    'nearby_crimes': 0,
                    'violent_crimes': 0,
                    'property_crimes': 0,
                    'avg_risk': 5.0,
                    'max_risk': 5.0
                }
            
            # Calculate risk scores
            risk_scores = []
            total_crimes = 0
            violent_crimes = 0
            property_crimes = 0
            
            for lat, lon in sample_points:
                # Get risk score
                risk_score = self.predict_risk(lat, lon, day_of_week, hour)
                risk_scores.append(risk_score)
                
                # Get nearby crimes for statistics
                point = self.crime_processor._create_point(lon, lat)
                nearby_crimes = self.crime_processor.get_crimes_near_point(point, radius_meters=75)
                
                if len(nearby_crimes) > 0:
                    total_crimes += len(nearby_crimes)
                    
                    # Count violent crimes
                    violent_types = ['Assault', 'Robbery', 'Homicide', 'Sex Offense', 'Kidnapping']
                    violent_count = len(nearby_crimes[
                        nearby_crimes['crime_type'].str.contains('|'.join(violent_types), case=False, na=False)
                    ])
                    violent_crimes += violent_count
                    
                    # Count property crimes
                    property_types = ['Theft', 'Burglary', 'Vandalism']
                    property_count = len(nearby_crimes[
                        nearby_crimes['crime_type'].str.contains('|'.join(property_types), case=False, na=False)
                    ])
                    property_crimes += property_count
            
            # Calculate safety metrics
            avg_risk = np.mean(risk_scores) if risk_scores else 5.0
            max_risk = np.max(risk_scores) if risk_scores else 5.0
            
            # Convert risk score to safety score (0-100, higher is safer)
            safety_score = max(0, min(100, 100 - avg_risk))
            
            return {
                'score': int(safety_score),
                'nearby_crimes': total_crimes,
                'violent_crimes': violent_crimes,
                'property_crimes': property_crimes,
                'avg_risk': float(avg_risk),
                'max_risk': float(max_risk)
            }
            
        except Exception as e:
            print(f"❌ Route safety analysis error: {e}")
            return {
                'score': 50,
                'nearby_crimes': 0,
                'violent_crimes': 0,
                'property_crimes': 0,
                'avg_risk': 5.0,
                'max_risk': 5.0
            }


def initialize_risk_scorer(crime_data_path: str) -> RiskScorer:
    """
    Initialize a RiskScorer instance.
    
    Args:
        crime_data_path: Path to crime data CSV
    
    Returns:
        RiskScorer instance
    """
    crime_processor = CrimeDataProcessor(crime_data_path)
    return RiskScorer(crime_processor)

