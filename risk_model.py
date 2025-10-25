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
        with open(config.RISK_MODEL_PATH, 'rb') as f:
            self.model = pickle.load(f)
    
    def _train_model(self):
        """Train XGBoost model on crime data."""
        # Create training data from crime incidents
        crime_gdf = self.crime_processor.crime_gdf
        
        if crime_gdf is None or len(crime_gdf) == 0:
            # Create a dummy model that returns moderate risk
            self.model = None
            return
        
        # Extract features
        X = []
        y = []
        
        for idx, row in crime_gdf.iterrows():
            # Features: lat, lon, day_of_week, hour
            lat = row['lat']
            lon = row['lon']
            day_of_week = row.get('day_of_week', 0)
            hour = row.get('hour', 12)
            
            # Crime type as severity indicator
            crime_type = row.get('crime_type', 'other')
            severity = self._get_crime_severity(crime_type)
            
            X.append([lat, lon, day_of_week, hour])
            y.append(severity)
        
        # Create surrounding negative samples (no crime areas)
        for _ in range(len(crime_gdf)):
            lat = np.random.uniform(37.70, 37.80)
            lon = np.random.uniform(-122.50, -122.40)
            day_of_week = np.random.randint(0, 7)
            hour = np.random.randint(0, 24)
            
            X.append([lat, lon, day_of_week, hour])
            y.append(0)  # No crime
        
        X = np.array(X)
        y = np.array(y)
        
        # Train Random Forest model
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=5,
            random_state=42
        )
        self.model.fit(X, y)
        
        # Save model
        os.makedirs(os.path.dirname(config.RISK_MODEL_PATH), exist_ok=True)
        with open(config.RISK_MODEL_PATH, 'wb') as f:
            pickle.dump(self.model, f)
    
    def _get_crime_severity(self, crime_type: str) -> int:
        """Map crime type to severity score (0-3)."""
        severity_map = {
            'assault': 3,
            'burglary': 2,
            'theft': 1,
            'vandalism': 1,
            'other': 1
        }
        return severity_map.get(crime_type.lower(), 1)
    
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
        
        # Convert to 0-100 scale
        # Higher severity = higher risk
        risk_score = sum(prediction[i] * i for i in range(len(prediction))) * 25
        return min(100, max(0, risk_score))
    
    def _heuristic_risk(self, lat: float, lon: float) -> float:
        """Fallback heuristic risk scoring based on nearby crimes."""
        point = Point(lon, lat)
        nearby = self.crime_processor.get_crimes_near_point(point, radius_meters=200)
        
        if len(nearby) == 0:
            return 10.0
        
        # Calculate risk based on crime count and distance
        risk = min(100, len(nearby) * 15)
        return risk
    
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

