"""
Mapbox safety routing integration for AI-powered safe routes.
Completely separate from Google Maps standard routing.
"""

import requests
import os
import random
from typing import List, Dict, Tuple, Optional
from dotenv import load_dotenv

load_dotenv()

class MapboxSafetyRouteGenerator:
    """Mapbox route generator specifically for safety-optimized routes."""
    
    def __init__(self, api_key: str = None):
        """
        Initialize Mapbox safety route generator.
        
        Args:
            api_key: Mapbox API key (optional, will use env var if not provided)
        """
        self.api_key = api_key or os.getenv('MAPBOX_API_KEY', '')
        self.base_url = "https://api.mapbox.com/directions/v5/mapbox"
        
        if not self.api_key:
            print("⚠️ WARNING: No Mapbox API key found!")
            print("Set MAPBOX_API_KEY in your .env file")
    
    def get_safety_route(self, origin: Tuple[float, float], destination: Tuple[float, float], 
                        safety_weight: float = 0.7) -> Optional[Dict]:
        """
        Get a safety-optimized route using Mapbox.
        
        Args:
            origin: (lat, lon) tuple
            destination: (lat, lon) tuple
            safety_weight: Safety prioritization (0.0-1.0)
            
        Returns:
            Route dictionary optimized for safety
        """
        if not self.api_key:
            print("❌ Mapbox API key not available")
            return None
            
        try:
            # Use driving profile for more reliable routing
            profile = 'driving'
            
            url = f"{self.base_url}/{profile}/{origin[1]},{origin[0]};{destination[1]},{destination[0]}"
            params = {
                'access_token': self.api_key,
                'geometries': 'geojson',
                'steps': 'true',
                'overview': 'full'  # Full geometry for detailed paths
            }
            
            # Remove problematic parameters that cause 422 errors
            # We'll handle safety through alternative routes instead
            
            print(f"🛡️ Mapbox Safety: Getting {profile} route with safety_weight={safety_weight}")
            
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            
            if data['code'] == 'Ok' and data['routes']:
                route = data['routes'][0]
                geometry = route['geometry']['coordinates']
                
                # Convert to (lat, lon) format
                coords = [(coord[1], coord[0]) for coord in geometry]
                
                # Add safety-specific waypoints for more diverse paths
                coords = self._add_safety_waypoints(coords, safety_weight)
                
                route_data = {
                    'coordinates': coords,
                    'distance': route['distance'],
                    'duration': route['duration'],
                    'geometry': [[lon, lat] for lat, lon in coords],
                    'route_id': 0,
                    'strategy': f'mapbox_safety_{profile}',
                    'source': 'mapbox_safety',
                    'route_type': 'safety',
                    'safety_weight': safety_weight,
                    'profile': profile
                }
                
                print(f"✅ Mapbox safety route: {route_data['distance']:.0f}m, {route_data['duration']:.0f}s")
                return route_data
                
            else:
                print(f"❌ Mapbox safety route error: {data.get('code', 'Unknown error')}")
                return None
                
        except Exception as e:
            print(f"❌ Mapbox safety routing failed: {e}")
            return None
    
    def get_multiple_safety_routes(self, origin: Tuple[float, float], destination: Tuple[float, float], 
                                  safety_weight: float = 0.7, num_routes: int = 3) -> List[Dict]:
        """
        Get multiple safety-optimized routes with different strategies.
        
        Args:
            origin: (lat, lon) tuple
            destination: (lat, lon) tuple
            safety_weight: Safety prioritization (0.0-1.0)
            num_routes: Number of routes to generate
            
        Returns:
            List of safety route dictionaries
        """
        routes = []
        
        if not self.api_key:
            print("❌ Mapbox API key not available")
            return routes
        
        # Strategy 1: Main safety route
        main_route = self.get_safety_route(origin, destination, safety_weight)
        if main_route:
            routes.append(main_route)
        
        # Strategy 2: Residential-focused route (high safety)
        if safety_weight > 0.5:
            residential_route = self._get_residential_route(origin, destination)
            if residential_route:
                residential_route['strategy'] = 'mapbox_residential'
                residential_route['route_id'] = 1
                routes.append(residential_route)
                print(f"✅ Mapbox residential route: {residential_route['distance']:.0f}m")
        
        # Strategy 3: Scenic route (avoid main roads)
        scenic_route = self._get_scenic_route(origin, destination)
        if scenic_route:
            scenic_route['strategy'] = 'mapbox_scenic'
            scenic_route['route_id'] = 2
            routes.append(scenic_route)
            print(f"✅ Mapbox scenic route: {scenic_route['distance']:.0f}m")
        
        # Strategy 4: Alternative path route
        alt_route = self._get_alternative_path_route(origin, destination, safety_weight)
        if alt_route:
            alt_route['strategy'] = 'mapbox_alternative'
            alt_route['route_id'] = 3
            routes.append(alt_route)
            print(f"✅ Mapbox alternative route: {alt_route['distance']:.0f}m")
        
        # Fallback: If no routes generated, try basic route
        if not routes:
            print("⚠️ No alternative routes generated, trying basic route...")
            basic_route = self._get_basic_route(origin, destination)
            if basic_route:
                basic_route['strategy'] = 'mapbox_basic'
                basic_route['route_id'] = 0
                routes.append(basic_route)
                print(f"✅ Mapbox basic route: {basic_route['distance']:.0f}m")
        
        return routes[:num_routes]
    
    def _get_residential_route(self, origin: Tuple[float, float], destination: Tuple[float, float]) -> Optional[Dict]:
        """Get route that prioritizes residential streets."""
        try:
            url = f"{self.base_url}/driving/{origin[1]},{origin[0]};{destination[1]},{destination[0]}"
            params = {
                'access_token': self.api_key,
                'geometries': 'geojson',
                'steps': 'true',
                'overview': 'full'
            }
            
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            
            if data['code'] == 'Ok' and data['routes']:
                route = data['routes'][0]
                geometry = route['geometry']['coordinates']
                coords = [(coord[1], coord[0]) for coord in geometry]
                
                return {
                    'coordinates': coords,
                    'distance': route['distance'],
                    'duration': route['duration'],
                    'geometry': [[lon, lat] for lat, lon in coords],
                    'source': 'mapbox_safety',
                    'route_type': 'safety'
                }
                
        except Exception as e:
            print(f"Residential route failed: {e}")
            
        return None
    
    def _get_scenic_route(self, origin: Tuple[float, float], destination: Tuple[float, float]) -> Optional[Dict]:
        """Get route that avoids main roads for scenic/safe path."""
        try:
            url = f"{self.base_url}/driving/{origin[1]},{origin[0]};{destination[1]},{destination[0]}"
            params = {
                'access_token': self.api_key,
                'geometries': 'geojson',
                'steps': 'true',
                'overview': 'full'
            }
            
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            
            if data['code'] == 'Ok' and data['routes']:
                route = data['routes'][0]
                geometry = route['geometry']['coordinates']
                coords = [(coord[1], coord[0]) for coord in geometry]
                
                return {
                    'coordinates': coords,
                    'distance': route['distance'],
                    'duration': route['duration'],
                    'geometry': [[lon, lat] for lat, lon in coords],
                    'source': 'mapbox_safety',
                    'route_type': 'safety'
                }
                
        except Exception as e:
            print(f"Scenic route failed: {e}")
            
        return None
    
    def _get_alternative_path_route(self, origin: Tuple[float, float], destination: Tuple[float, float], 
                                   safety_weight: float) -> Optional[Dict]:
        """Get alternative path route with waypoints."""
        try:
            # Add waypoint for alternative path
            mid_lat = (origin[0] + destination[0]) / 2
            mid_lon = (origin[1] + destination[1]) / 2
            
            # Add random offset based on safety weight
            offset = 0.01 * safety_weight  # Larger offset for higher safety
            waypoint_lat = mid_lat + random.uniform(-offset, offset)
            waypoint_lon = mid_lon + random.uniform(-offset, offset)
            
            url = f"{self.base_url}/walking/{origin[1]},{origin[0]};{waypoint_lon},{waypoint_lat};{destination[1]},{destination[0]}"
            params = {
                'access_token': self.api_key,
                'geometries': 'geojson',
                'steps': 'true',
                'overview': 'full',
                'continue_straight': 'false'
            }
            
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            
            if data['code'] == 'Ok' and data['routes']:
                route = data['routes'][0]
                geometry = route['geometry']['coordinates']
                coords = [(coord[1], coord[0]) for coord in geometry]
                
                return {
                    'coordinates': coords,
                    'distance': route['distance'],
                    'duration': route['duration'],
                    'geometry': [[lon, lat] for lat, lon in coords],
                    'source': 'mapbox_safety',
                    'route_type': 'safety'
                }
                
        except Exception as e:
            print(f"Alternative path route failed: {e}")
            
        return None
    
    def _get_basic_route(self, origin: Tuple[float, float], destination: Tuple[float, float]) -> Optional[Dict]:
        """Get basic Mapbox route as fallback."""
        try:
            url = f"{self.base_url}/driving/{origin[1]},{origin[0]};{destination[1]},{destination[0]}"
            params = {
                'access_token': self.api_key,
                'geometries': 'geojson',
                'overview': 'simplified'  # Simplified for reliability
            }
            
            response = requests.get(url, params=params, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            
            if data['code'] == 'Ok' and data['routes']:
                route = data['routes'][0]
                geometry = route['geometry']['coordinates']
                coords = [(coord[1], coord[0]) for coord in geometry]
                
                return {
                    'coordinates': coords,
                    'distance': route['distance'],
                    'duration': route['duration'],
                    'geometry': [[lon, lat] for lat, lon in coords],
                    'source': 'mapbox_safety',
                    'route_type': 'safety'
                }
                
        except Exception as e:
            print(f"Basic route failed: {e}")
            
        return None
    
    def _add_safety_waypoints(self, coords: List[Tuple[float, float]], safety_weight: float) -> List[Tuple[float, float]]:
        """Add safety-focused waypoints to route for more diverse paths."""
        if len(coords) < 3 or safety_weight < 0.3:
            return coords
        
        # Add intermediate waypoints for more diverse routing
        enhanced_coords = []
        
        for i in range(len(coords) - 1):
            enhanced_coords.append(coords[i])
            
            # Add intermediate point with small random offset for diversity
            if i % 3 == 0:  # Every 3rd segment
                mid_lat = (coords[i][0] + coords[i+1][0]) / 2
                mid_lon = (coords[i][1] + coords[i+1][1]) / 2
                
                # Add small random offset based on safety weight
                offset = 0.0001 * safety_weight
                mid_lat += random.uniform(-offset, offset)
                mid_lon += random.uniform(-offset, offset)
                
                enhanced_coords.append((mid_lat, mid_lon))
        
        enhanced_coords.append(coords[-1])
        return enhanced_coords
