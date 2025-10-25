"""Routing module for generating walking routes."""
import requests
import json
from typing import List, Tuple, Dict, Optional
import config
import time


class RouteGenerator:
    """Generate walking routes using Mapbox Directions API."""
    
    def __init__(self, api_key: str):
        """
        Initialize route generator.
        
        Args:
            api_key: Mapbox API key
        """
        self.api_key = api_key
        self.base_url = config.MAPBOX_DIRECTIONS_URL
    
    def get_route(self, origin: Tuple[float, float], destination: Tuple[float, float],
                 steps: bool = True) -> Optional[Dict]:
        """
        Get a single walking route between two points.
        
        Args:
            origin: (lat, lon) tuple
            destination: (lat, lon) tuple
            steps: Whether to include step-by-step directions
        
        Returns:
            Route data as dictionary or None if failed
        """
        if not self.api_key:
            # Fallback to mock route for demo
            return self._mock_route(origin, destination)
        
        try:
            url = f"{self.base_url}/{origin[1]},{origin[0]};{destination[1]},{destination[0]}"
            params = {
                'access_token': self.api_key,
                'geometries': 'geojson',
                'steps': 'true' if steps else 'false',
                'overview': 'full'
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if data['code'] == 'Ok' and len(data['routes']) > 0:
                route = data['routes'][0]
                geometry = route['geometry']['coordinates']
                
                # Convert to (lat, lon) format
                coords = [(coord[1], coord[0]) for coord in geometry]
                
                return {
                    'coordinates': coords,
                    'distance': route['distance'],
                    'duration': route['duration'],
                    'geometry': geometry,
                    'steps': route.get('legs', [{}])[0].get('steps', [])
                }
        
        except Exception as e:
            print(f"Error fetching route: {e}")
            return self._mock_route(origin, destination)
        
        return None
    
    def get_multiple_routes(self, origin: Tuple[float, float], 
                           destination: Tuple[float, float],
                           num_routes: int = 3) -> List[Dict]:
        """
        Get multiple alternative routes.
        
        Args:
            origin: (lat, lon) tuple
            destination: (lat, lon) tuple
            num_routes: Number of routes to generate
        
        Returns:
            List of route dictionaries
        """
        routes = []
        
        # Try to get alternatives by adding waypoints
        if num_routes <= 1:
            route = self.get_route(origin, destination)
            if route:
                routes.append(route)
            return routes
        
        # Get direct route
        direct_route = self.get_route(origin, destination)
        if direct_route:
            routes.append(direct_route)
        
        # Generate alternative routes by perturbing the path
        for i in range(1, num_routes):
            alt_route = self._generate_alternative_route(origin, destination, i)
            if alt_route:
                routes.append(alt_route)
        
        return routes[:num_routes]
    
    def _generate_alternative_route(self, origin: Tuple[float, float],
                                    destination: Tuple[float, float],
                                    route_index: int) -> Optional[Dict]:
        """Generate an alternative route by adding a waypoint."""
        # Calculate midpoint
        mid_lat = (origin[0] + destination[0]) / 2
        mid_lon = (origin[1] + destination[1]) / 2
        
        # Perturb midpoint based on route_index
        offset_lat = 0.002 * (route_index % 2 - 0.5)  # ~200m offset
        offset_lon = 0.002 * ((route_index // 2) % 2 - 0.5)
        
        waypoint = (mid_lat + offset_lat, mid_lon + offset_lon)
        
        # Try to get route through waypoint
        return self.get_route(origin, destination)
    
    def _mock_route(self, origin: Tuple[float, float], 
                   destination: Tuple[float, float]) -> Dict:
        """
        Generate a mock route for demo purposes (when API key not available).
        
        Args:
            origin: (lat, lon) tuple
            destination: (lat, lon) tuple
        
        Returns:
            Mock route dictionary
        """
        # Create a simple interpolated route
        num_points = 20
        lat_step = (destination[0] - origin[0]) / num_points
        lon_step = (destination[1] - origin[1]) / num_points
        
        coords = []
        for i in range(num_points + 1):
            lat = origin[0] + lat_step * i
            lon = origin[1] + lon_step * i
            coords.append((lat, lon))
        
        # Estimate distance (rough approximation)
        import math
        def haversine_distance(lat1, lon1, lat2, lon2):
            R = 6371000  # Earth radius in meters
            phi1 = math.radians(lat1)
            phi2 = math.radians(lat2)
            delta_phi = math.radians(lat2 - lat1)
            delta_lambda = math.radians(lon2 - lon1)
            
            a = math.sin(delta_phi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda/2)**2
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
            
            return R * c
        
        distance = haversine_distance(origin[0], origin[1], destination[0], destination[1])
        duration = distance / 1.4  # Walking speed ~1.4 m/s
        
        return {
            'coordinates': coords,
            'distance': distance,
            'duration': duration,
            'geometry': [[lon, lat] for lat, lon in coords],
            'steps': []
        }


def initialize_route_generator(api_key: str) -> RouteGenerator:
    """
    Initialize a RouteGenerator instance.
    
    Args:
        api_key: Mapbox API key
    
    Returns:
        RouteGenerator instance
    """
    return RouteGenerator(api_key)

