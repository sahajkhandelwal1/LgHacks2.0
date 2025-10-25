"""
Google Maps routing integration for standard/fastest routes.
Completely separate from Mapbox safety routing.
"""

import requests
import os
from typing import List, Dict, Tuple, Optional
from dotenv import load_dotenv

load_dotenv()

class GoogleRouteGenerator:
    """Google Maps route generator for standard/fastest routes."""
    
    def __init__(self, api_key: str = None):
        """
        Initialize Google Maps route generator.
        
        Args:
            api_key: Google Maps API key (optional, will use env var if not provided)
        """
        self.api_key = api_key or os.getenv('GOOGLE_MAPS_API_KEY', '')
        self.base_url = "https://maps.googleapis.com/maps/api/directions/json"
        
        if not self.api_key:
            print("⚠️ WARNING: No Google Maps API key found!")
            print("Set GOOGLE_MAPS_API_KEY in your .env file")
    
    def get_standard_route(self, origin: Tuple[float, float], destination: Tuple[float, float]) -> Optional[Dict]:
        """
        Get the standard Google Maps route (what everyone uses).
        
        Args:
            origin: (lat, lon) tuple
            destination: (lat, lon) tuple
            
        Returns:
            Route dictionary with coordinates, distance, duration
        """
        if not self.api_key:
            print("❌ Google Maps API key not available")
            return None
            
        try:
            # Format coordinates for Google Maps API
            origin_str = f"{origin[0]},{origin[1]}"
            dest_str = f"{destination[0]},{destination[1]}"
            
            params = {
                'origin': origin_str,
                'destination': dest_str,
                'key': self.api_key,
                'mode': 'driving',  # Standard driving mode
                'traffic_model': 'best_guess',  # Use traffic data
                'departure_time': 'now',  # Current traffic conditions
                'alternatives': 'false'  # Get only the main route
            }
            
            print(f"🗺️ Google Maps: Getting standard route from {origin_str} to {dest_str}")
            
            response = requests.get(self.base_url, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            
            if data['status'] == 'OK' and data['routes']:
                route = data['routes'][0]
                leg = route['legs'][0]
                
                # Extract coordinates from polyline
                polyline = route['overview_polyline']['points']
                coords = self._decode_polyline(polyline)
                
                # Convert to (lat, lon) format
                coords = [(coord[0], coord[1]) for coord in coords]
                
                route_data = {
                    'coordinates': coords,
                    'distance': leg['distance']['value'],  # meters
                    'duration': leg['duration']['value'],   # seconds
                    'duration_in_traffic': leg.get('duration_in_traffic', {}).get('value', leg['duration']['value']),
                    'geometry': [[lon, lat] for lat, lon in coords],
                    'route_id': 0,
                    'strategy': 'google_standard',
                    'source': 'google_maps',
                    'route_type': 'standard',
                    'summary': route['summary'],
                    'warnings': route.get('warnings', [])
                }
                
                print(f"✅ Google Maps route: {route_data['distance']:.0f}m, {route_data['duration']:.0f}s")
                return route_data
                
            else:
                print(f"❌ Google Maps API error: {data.get('status', 'Unknown error')}")
                if 'error_message' in data:
                    print(f"Error message: {data['error_message']}")
                return None
                
        except Exception as e:
            print(f"❌ Google Maps routing failed: {e}")
            return None
    
    def get_multiple_google_routes(self, origin: Tuple[float, float], destination: Tuple[float, float], num_routes: int = 3) -> List[Dict]:
        """
        Get multiple Google Maps routes with different strategies.
        
        Args:
            origin: (lat, lon) tuple
            destination: (lat, lon) tuple
            num_routes: Number of routes to generate
            
        Returns:
            List of route dictionaries
        """
        routes = []
        
        if not self.api_key:
            print("❌ Google Maps API key not available")
            return routes
        
        # Strategy 1: Standard route (what everyone uses)
        standard_route = self.get_standard_route(origin, destination)
        if standard_route:
            routes.append(standard_route)
        
        # Strategy 2: Avoid tolls
        try:
            toll_route = self._get_route_with_avoidance(origin, destination, avoid=['tolls'])
            if toll_route and toll_route.get('distance', 0) != standard_route.get('distance', 0):
                toll_route['strategy'] = 'google_avoid_tolls'
                toll_route['route_id'] = 1
                routes.append(toll_route)
                print(f"✅ Google Maps toll-free route: {toll_route['distance']:.0f}m")
        except Exception as e:
            print(f"Toll-free route failed: {e}")
        
        # Strategy 3: Avoid highways
        try:
            highway_route = self._get_route_with_avoidance(origin, destination, avoid=['highways'])
            if highway_route and highway_route.get('distance', 0) != standard_route.get('distance', 0):
                highway_route['strategy'] = 'google_avoid_highways'
                highway_route['route_id'] = 2
                routes.append(highway_route)
                print(f"✅ Google Maps surface route: {highway_route['distance']:.0f}m")
        except Exception as e:
            print(f"Surface route failed: {e}")
        
        return routes[:num_routes]
    
    def _get_route_with_avoidance(self, origin: Tuple[float, float], destination: Tuple[float, float], avoid: List[str]) -> Optional[Dict]:
        """Get route with specific avoidance parameters."""
        try:
            origin_str = f"{origin[0]},{origin[1]}"
            dest_str = f"{destination[0]},{destination[1]}"
            
            params = {
                'origin': origin_str,
                'destination': dest_str,
                'key': self.api_key,
                'mode': 'driving',
                'avoid': '|'.join(avoid),
                'traffic_model': 'best_guess',
                'departure_time': 'now',
                'alternatives': 'false'
            }
            
            response = requests.get(self.base_url, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            
            if data['status'] == 'OK' and data['routes']:
                route = data['routes'][0]
                leg = route['legs'][0]
                
                polyline = route['overview_polyline']['points']
                coords = self._decode_polyline(polyline)
                coords = [(coord[0], coord[1]) for coord in coords]
                
                return {
                    'coordinates': coords,
                    'distance': leg['distance']['value'],
                    'duration': leg['duration']['value'],
                    'duration_in_traffic': leg.get('duration_in_traffic', {}).get('value', leg['duration']['value']),
                    'geometry': [[lon, lat] for lat, lon in coords],
                    'source': 'google_maps',
                    'route_type': 'standard'
                }
            
        except Exception as e:
            print(f"Google Maps avoidance route failed: {e}")
            
        return None
    
    def _decode_polyline(self, polyline: str) -> List[Tuple[float, float]]:
        """
        Decode Google Maps polyline string to coordinates.
        
        Args:
            polyline: Encoded polyline string
            
        Returns:
            List of (lat, lon) tuples
        """
        def _decode_point(encoded_point: str) -> Tuple[float, float]:
            """Decode a single point from polyline."""
            index = 0
            lat = 0
            lng = 0
            shift = 0
            result = 0
            
            # Decode latitude
            while index < len(encoded_point):
                b = ord(encoded_point[index]) - 63
                index += 1
                result |= (b & 0x1f) << shift
                shift += 5
                if b < 0x20:
                    lat += ~(result >> 1) if result & 1 else result >> 1
                    break
            
            shift = 0
            result = 0
            
            # Decode longitude
            while index < len(encoded_point):
                b = ord(encoded_point[index]) - 63
                index += 1
                result |= (b & 0x1f) << shift
                shift += 5
                if b < 0x20:
                    lng += ~(result >> 1) if result & 1 else result >> 1
                    break
            
            return (lat / 1e5, lng / 1e5)
        
        # Decode the entire polyline
        coordinates = []
        index = 0
        lat = 0
        lng = 0
        
        while index < len(polyline):
            # Decode latitude
            shift = 0
            result = 0
            while index < len(polyline):
                b = ord(polyline[index]) - 63
                index += 1
                result |= (b & 0x1f) << shift
                shift += 5
                if b < 0x20:
                    lat += ~(result >> 1) if result & 1 else result >> 1
                    break
            
            # Decode longitude
            shift = 0
            result = 0
            while index < len(polyline):
                b = ord(polyline[index]) - 63
                index += 1
                result |= (b & 0x1f) << shift
                shift += 5
                if b < 0x20:
                    lng += ~(result >> 1) if result & 1 else result >> 1
                    break
            
            coordinates.append((lat, lng))
        
        return coordinates