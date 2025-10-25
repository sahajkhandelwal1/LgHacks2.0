"""
Real street-based routing using OpenStreetMap data.
This module generates actual street-following routes.
"""
import requests
import json
import math
from typing import List, Tuple, Dict, Optional
import random
import time


class StreetRouter:
    """Router that generates real street-following routes."""
    
    def __init__(self):
        """Initialize the street router."""
        self.osrm_base_url = "http://router.project-osrm.org"
        self.overpass_url = "https://overpass-api.de/api/interpreter"
    
    def get_street_routes(self, origin: Tuple[float, float], 
                         destination: Tuple[float, float], 
                         num_routes: int = 5) -> List[Dict]:
        """
        Generate multiple valid street routes.
        
        Args:
            origin: (lat, lon) start point
            destination: (lat, lon) end point
            num_routes: Number of routes to generate
            
        Returns:
            List of valid street routes
        """
        routes = []
        
        # Try different routing strategies
        strategies = [
            self._get_direct_route,
            self._get_scenic_route,
            self._get_alternative_route_1,
            self._get_alternative_route_2,
            self._get_alternative_route_3
        ]
        
        for i, strategy in enumerate(strategies[:num_routes]):
            try:
                route = strategy(origin, destination)
                if route and self._is_valid_route(route):
                    route['route_id'] = i
                    route['strategy'] = strategy.__name__
                    routes.append(route)
            except Exception as e:
                print(f"Route strategy {i} failed: {e}")
                continue
        
        return routes
    
    def _get_direct_route(self, origin: Tuple[float, float], 
                         destination: Tuple[float, float]) -> Optional[Dict]:
        """Get the most direct street route."""
        return self._call_osrm(origin, destination, profile="foot")
    
    def _get_scenic_route(self, origin: Tuple[float, float], 
                         destination: Tuple[float, float]) -> Optional[Dict]:
        """Get a scenic route with waypoints."""
        # Add a scenic waypoint
        mid_lat = (origin[0] + destination[0]) / 2
        mid_lon = (origin[1] + destination[1]) / 2
        
        # Offset for scenic route
        scenic_lat = mid_lat + random.uniform(-0.003, 0.003)
        scenic_lon = mid_lon + random.uniform(-0.003, 0.003)
        
        waypoint = (scenic_lat, scenic_lon)
        return self._call_osrm_with_waypoints(origin, waypoint, destination, profile="foot")
    
    def _get_alternative_route_1(self, origin: Tuple[float, float], 
                                destination: Tuple[float, float]) -> Optional[Dict]:
        """Get alternative route 1."""
        # Add waypoint to the north
        mid_lat = (origin[0] + destination[0]) / 2 + 0.002
        mid_lon = (origin[1] + destination[1]) / 2
        waypoint = (mid_lat, mid_lon)
        return self._call_osrm_with_waypoints(origin, waypoint, destination, profile="foot")
    
    def _get_alternative_route_2(self, origin: Tuple[float, float], 
                                destination: Tuple[float, float]) -> Optional[Dict]:
        """Get alternative route 2."""
        # Add waypoint to the south
        mid_lat = (origin[0] + destination[0]) / 2 - 0.002
        mid_lon = (origin[1] + destination[1]) / 2
        waypoint = (mid_lat, mid_lon)
        return self._call_osrm_with_waypoints(origin, waypoint, destination, profile="foot")
    
    def _get_alternative_route_3(self, origin: Tuple[float, float], 
                                destination: Tuple[float, float]) -> Optional[Dict]:
        """Get alternative route 3."""
        # Add waypoint to the east
        mid_lat = (origin[0] + destination[0]) / 2
        mid_lon = (origin[1] + destination[1]) / 2 + 0.002
        waypoint = (mid_lat, mid_lon)
        return self._call_osrm_with_waypoints(origin, waypoint, destination, profile="foot")
    
    def _call_osrm(self, origin: Tuple[float, float], 
                   destination: Tuple[float, float], 
                   profile: str = "foot") -> Optional[Dict]:
        """Call OSRM API for routing."""
        try:
            url = f"{self.osrm_base_url}/route/v1/{profile}/{origin[1]},{origin[0]};{destination[1]},{destination[0]}"
            params = {
                'overview': 'full',
                'geometries': 'geojson',
                'steps': 'true'
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('code') == 'Ok' and len(data.get('routes', [])) > 0:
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
            print(f"OSRM routing failed: {e}")
            return None
        
        return None
    
    def _call_osrm_with_waypoints(self, origin: Tuple[float, float], 
                                 waypoint: Tuple[float, float],
                                 destination: Tuple[float, float], 
                                 profile: str = "foot") -> Optional[Dict]:
        """Call OSRM API with waypoints."""
        try:
            url = f"{self.osrm_base_url}/route/v1/{profile}/{origin[1]},{origin[0]};{waypoint[1]},{waypoint[0]};{destination[1]},{destination[0]}"
            params = {
                'overview': 'full',
                'geometries': 'geojson',
                'steps': 'true'
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('code') == 'Ok' and len(data.get('routes', [])) > 0:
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
            print(f"OSRM waypoint routing failed: {e}")
            return None
        
        return None
    
    def _is_valid_route(self, route: Dict) -> bool:
        """Check if a route is valid."""
        if not route or 'coordinates' not in route:
            return False
        
        coords = route['coordinates']
        if len(coords) < 2:
            return False
        
        # Check if route has reasonable distance
        if route.get('distance', 0) < 10:  # Too short
            return False
        
        if route.get('distance', 0) > 10000:  # Too long
            return False
        
        # Check if route has enough detail
        if len(coords) < 5:
            return False
        
        return True
    
    def optimize_routes(self, routes: List[Dict], 
                       safety_scores: List[float]) -> List[Dict]:
        """
        Optimize route selection based on safety scores.
        
        Args:
            routes: List of valid routes
            safety_scores: Safety scores for each route
            
        Returns:
            Optimized routes sorted by safety
        """
        if not routes or not safety_scores:
            return routes
        
        # Combine routes with their safety scores
        route_scores = []
        for i, route in enumerate(routes):
            if i < len(safety_scores):
                route_scores.append({
                    'route': route,
                    'safety_score': safety_scores[i],
                    'distance': route.get('distance', 0),
                    'duration': route.get('duration', 0)
                })
        
        # Sort by safety score (lower is safer)
        route_scores.sort(key=lambda x: x['safety_score'])
        
        # Return optimized routes
        return [item['route'] for item in route_scores]


def initialize_street_router() -> StreetRouter:
    """Initialize a StreetRouter instance."""
    return StreetRouter()
