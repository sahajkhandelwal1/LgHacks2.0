"""Data processing module for crime data loading and spatial operations."""
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point
import numpy as np
from typing import List, Tuple
import os


class CrimeDataProcessor:
    """Process and query crime data for spatial analysis."""
    
    def __init__(self, crime_data_path: str):
        """
        Initialize the crime data processor.
        
        Args:
            crime_data_path: Path to CSV file with crime data
        """
        self.crime_data_path = crime_data_path
        self.crime_gdf = None
        self._load_data()
    
    def _load_data(self):
        """Load crime data from CSV file with performance optimization."""
        if not os.path.exists(self.crime_data_path):
            # Create sample data if file doesn't exist
            self._create_sample_data()
            return
        
        # Load with sampling for performance
        df = pd.read_csv(self.crime_data_path)
        
        # Sample data for faster processing (use 25K records max for good coverage)
        if len(df) > 25000:
            df = df.sample(n=25000, random_state=42)
            print(f"📊 Sampled {len(df)} records from {len(pd.read_csv(self.crime_data_path))} total records for performance")
        
        # Handle different CSV formats
        if 'lat' in df.columns and 'lon' in df.columns:
            # Sample format: lat, lon, datetime, crime_type
            geometry = [Point(xy) for xy in zip(df['lon'], df['lat'])]
            self.crime_gdf = gpd.GeoDataFrame(df, geometry=geometry, crs='EPSG:4326')
            
            if 'datetime' in df.columns:
                self.crime_gdf['datetime'] = pd.to_datetime(self.crime_gdf['datetime'])
                self.crime_gdf['day_of_week'] = self.crime_gdf['datetime'].dt.dayofweek
                self.crime_gdf['hour'] = self.crime_gdf['datetime'].dt.hour
        else:
            # Real SF crime data format: Latitude, Longitude, Incident Datetime, Incident Category
            # Map to expected column names
            df_mapped = pd.DataFrame({
                'lat': df['Latitude'],
                'lon': df['Longitude'],
                'datetime': df['Incident Datetime'],
                'crime_type': df['Incident Category']
            })
            
            # Convert to GeoDataFrame
            geometry = [Point(xy) for xy in zip(df_mapped['lon'], df_mapped['lat'])]
            self.crime_gdf = gpd.GeoDataFrame(df_mapped, geometry=geometry, crs='EPSG:4326')
            
            # Parse datetime
            self.crime_gdf['datetime'] = pd.to_datetime(self.crime_gdf['datetime'])
            self.crime_gdf['day_of_week'] = self.crime_gdf['datetime'].dt.dayofweek
            self.crime_gdf['hour'] = self.crime_gdf['datetime'].dt.hour
    
    def _create_sample_data(self):
        """Create sample crime data for demo purposes."""
        # San Francisco downtown area sample data
        np.random.seed(42)
        n_samples = 100
        
        # SF downtown bounding box
        min_lat, max_lat = 37.76, 37.79
        min_lon, max_lon = -122.42, -122.40
        
        lats = np.random.uniform(min_lat, max_lat, n_samples)
        lons = np.random.uniform(min_lon, max_lon, n_samples)
        
        dates = pd.date_range('2023-01-01', periods=n_samples, freq='D')
        crime_types = np.random.choice(['theft', 'assault', 'burglary', 'vandalism'], n_samples)
        
        df = pd.DataFrame({
            'lat': lats,
            'lon': lons,
            'datetime': dates,
            'crime_type': crime_types
        })
        
        geometry = [Point(xy) for xy in zip(df['lon'], df['lat'])]
        self.crime_gdf = gpd.GeoDataFrame(df, geometry=geometry, crs='EPSG:4326')
        self.crime_gdf['day_of_week'] = self.crime_gdf['datetime'].dt.dayofweek
        self.crime_gdf['hour'] = self.crime_gdf['datetime'].dt.hour
    
    def get_crimes_near_point(self, point: Point, radius_meters: float = 100) -> gpd.GeoDataFrame:
        """
        Get crimes within radius of a point.
        
        Args:
            point: Shapely Point (lon, lat)
            radius_meters: Search radius in meters
            
        Returns:
            GeoDataFrame of nearby crimes
        """
        if self.crime_gdf is None:
            return gpd.GeoDataFrame()
        
        # Create buffer (convert meters to degrees approximately)
        radius_degrees = radius_meters / 111000  # Rough conversion
        buffer = point.buffer(radius_degrees)
        
        # Find crimes within buffer
        nearby = self.crime_gdf[self.crime_gdf.geometry.within(buffer)]
        return nearby
    
    def get_crimes_near_route(self, route_coords: List[Tuple[float, float]], 
                              radius_meters: float = 50) -> gpd.GeoDataFrame:
        """
        Get crimes near a route segment.
        
        Args:
            route_coords: List of (lat, lon) tuples
            radius_meters: Search radius in meters
            
        Returns:
            GeoDataFrame of nearby crimes
        """
        if self.crime_gdf is None or len(route_coords) == 0:
            return gpd.GeoDataFrame()
        
        all_crimes = []
        for lat, lon in route_coords:
            point = Point(lon, lat)
            nearby = self.get_crimes_near_point(point, radius_meters)
            all_crimes.append(nearby)
        
        if all_crimes:
            return pd.concat(all_crimes).drop_duplicates()
        return gpd.GeoDataFrame()


def create_sample_crime_csv(output_path: str, n_samples: int = 200):
    """
    Create a sample crime CSV file for testing.
    
    Args:
        output_path: Where to save the CSV
        n_samples: Number of sample records
    """
    np.random.seed(42)
    
    # SF downtown bounding box
    min_lat, max_lat = 37.76, 37.79
    min_lon, max_lon = -122.42, -122.40
    
    lats = np.random.uniform(min_lat, max_lat, n_samples)
    lons = np.random.uniform(min_lon, max_lon, n_samples)
    
    dates = pd.date_range('2023-01-01', periods=n_samples, freq='D')
    crime_types = np.random.choice(['theft', 'assault', 'burglary', 'vandalism'], n_samples)
    
    df = pd.DataFrame({
        'lat': lats,
        'lon': lons,
        'datetime': dates,
        'crime_type': crime_types
    })
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"Created sample crime data at {output_path}")

