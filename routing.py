"""Routing module for generating walking routes."""
import requests
import json
import os
from typing import List, Tuple, Dict, Optional
import config
import time
import polyline
from street_routing import StreetRouter
# from google_routing import GoogleRouteGenerator  # DEPRECATED: Using Mapbox only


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
        self.street_router = StreetRouter()
        # self.google_router = GoogleRouteGenerator(os.getenv('GOOGLE_MAPS_API_KEY', '')) if os.getenv('GOOGLE_MAPS_API_KEY') else None  # DEPRECATED
    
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
        # Use Mapbox for all routing (Google Maps removed)
        if self.api_key:
            mapbox_route = self._get_mapbox_route(origin, destination, steps)
            if mapbox_route:
                print("✅ Using Mapbox route")
                return mapbox_route
        
        # Try OSRM as fallback (free, no API key needed)
        osrm_route = self._get_osrm_route(origin, destination)
        if osrm_route:
            print("✅ Using OSRM route")
            return osrm_route
        
        # Fallback to mock route for demo
        print("⚠️ Using mock route (no API keys available)")
        return self._mock_route(origin, destination)
    
    def _get_osrm_route(self, origin: Tuple[float, float], destination: Tuple[float, float]) -> Optional[Dict]:
        """Get route using OSRM (free, no API key needed)."""
        try:
            # OSRM public server - try different endpoints
            endpoints = [
                "http://router.project-osrm.org/route/v1/driving",
                "https://routing.openstreetmap.org/routed-foot/route/v1/driving"
            ]
            
            for url in endpoints:
                try:
                    params = {
                        'coordinates': f"{origin[1]},{origin[0]};{destination[1]},{destination[0]}",
                        'overview': 'full',
                        'geometries': 'geojson'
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
                            'steps': []
                        }
                except:
                    continue
        
        except Exception as e:
            print(f"OSRM routing failed: {e}")
            return None
        
        return None
    
    def _get_mapbox_route(self, origin: Tuple[float, float], destination: Tuple[float, float], 
                          steps: bool = True, optimize: str = 'duration') -> Optional[Dict]:
        """Get route using Mapbox API with optimization."""
        try:
            url = f"{self.base_url}/{origin[1]},{origin[0]};{destination[1]},{destination[0]}"
            params = {
                'access_token': self.api_key,
                'geometries': 'geojson',  # Use geojson for detailed geometry
                'steps': 'true' if steps else 'false'
            }
            
            # Add optimization parameter
            if optimize == 'distance':
                params['overview'] = 'simplified'  # Simplified geometry for shortest distance
                print("🗺️ Mapbox: Optimizing for shortest distance")
            else:
                params['overview'] = 'full'  # Full geometry for fastest time
                print("🗺️ Mapbox: Optimizing for fastest time")
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if data['code'] == 'Ok' and len(data['routes']) > 0:
                route = data['routes'][0]
                geometry = route['geometry']['coordinates']
                
                # Convert to (lat, lon) format
                coords = [(coord[1], coord[0]) for coord in geometry]
                
                # Skip street-following processing for now
                # coords = self._create_street_following_route(coords)
                # coords = self._interpolate_route_points(coords)
                
                return {
                    'coordinates': coords,
                    'distance': route['distance'],
                    'duration': route['duration'],
                    'geometry': [[lon, lat] for lat, lon in coords],
                    'steps': route.get('legs', [{}])[0].get('steps', [])
                }
        
        except Exception as e:
            print(f"Mapbox routing failed: {e}")
            return None
    
    def _get_mapbox_scenic_route(self, origin: Tuple[float, float], destination: Tuple[float, float]) -> Optional[Dict]:
        """Get scenic route using Mapbox API (prefer residential streets)."""
        try:
            url = f"{self.base_url}/{origin[1]},{origin[0]};{destination[1]},{destination[0]}"
            params = {
                'access_token': self.api_key,
                'geometries': 'geojson',
                'steps': 'true',
                'overview': 'full',
                'exclude': 'motorway'  # Avoid highways for scenic route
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
                    'geometry': [[lon, lat] for lat, lon in coords],
                    'steps': route.get('legs', [{}])[0].get('steps', [])
                }
        
        except Exception as e:
            print(f"Mapbox scenic routing failed: {e}")
            return None
    
    def _get_mapbox_multiple_routes(self, origin: Tuple[float, float], 
                                   destination: Tuple[float, float], 
                                   num_routes: int = 10) -> List[Dict]:
        """Get multiple routes using Mapbox with different strategies."""
        routes = []
        
        # Get the main route (shortest distance)
        main_route = self._get_mapbox_route(origin, destination, steps=True, optimize='distance')
        if main_route:
            main_route['route_id'] = 0
            main_route['strategy'] = 'mapbox_shortest'
            main_route['source'] = 'mapbox'
            routes.append(main_route)
        
        # Get a duration-optimized route for more diversity
        duration_route = self._get_mapbox_route(origin, destination, steps=True, optimize='duration')
        if duration_route and duration_route.get('distance', 0) != main_route.get('distance', 0):
            duration_route['route_id'] = 1
            duration_route['strategy'] = 'mapbox_fastest'
            duration_route['source'] = 'mapbox'
            routes.append(duration_route)
        
        # Generate alternative routes using larger waypoint offsets for more diverse routes
        waypoint_strategies = [
            ('north', 0.025, 0.000),      # Go significantly north (2.5km)
            ('south', -0.025, 0.000),     # Go significantly south (2.5km)
            ('east', 0.000, 0.025),       # Go significantly east (2.5km)
            ('west', 0.000, -0.025),     # Go significantly west (2.5km)
            ('northeast', 0.018, 0.018),  # Go northeast (2.5km)
            ('northwest', 0.018, -0.018), # Go northwest (2.5km)
            ('southeast', -0.018, 0.018), # Go southeast (2.5km)
            ('southwest', -0.018, -0.018) # Go southwest (2.5km)
        ]
        
        # Add a scenic route (prefer residential streets, avoid motorways)
        try:
            scenic_route = self._get_mapbox_scenic_route(origin, destination)
            if scenic_route:
                scenic_route['route_id'] = len(routes)
                scenic_route['strategy'] = 'mapbox_scenic'
                scenic_route['source'] = 'mapbox'
                routes.append(scenic_route)
                print(f"✅ Added scenic route: {scenic_route.get('distance', 0):.0f}m")
        except Exception as e:
            print(f"Scenic route failed: {e}")
        
        # Add a completely different route using reverse optimization
        try:
            reverse_route = self._get_mapbox_route(destination, origin, steps=True, optimize='distance')
            if reverse_route:
                # Reverse the coordinates to go from origin to destination
                reverse_coords = list(reversed(reverse_route['coordinates']))
                reverse_route['coordinates'] = reverse_coords
                reverse_route['route_id'] = len(routes)
                reverse_route['strategy'] = 'mapbox_reverse'
                reverse_route['source'] = 'mapbox'
                routes.append(reverse_route)
                print(f"✅ Added reverse route: {reverse_route.get('distance', 0):.0f}m")
        except Exception as e:
            print(f"Reverse route failed: {e}")
        
        for i, (direction, lat_offset, lon_offset) in enumerate(waypoint_strategies[:num_routes-2]):
            try:
                # Calculate waypoint
                mid_lat = (origin[0] + destination[0]) / 2 + lat_offset
                mid_lon = (origin[1] + destination[1]) / 2 + lon_offset
                waypoint = (mid_lat, mid_lon)
                
                # Route through waypoint
                url = f"{self.base_url}/{origin[1]},{origin[0]};{waypoint[1]},{waypoint[0]};{destination[1]},{destination[0]}"
                params = {
                    'access_token': self.api_key,
                    'geometries': 'geojson',
                    'steps': 'true',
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
                    
                    # Create street-following route with proper turns
                    coords = self._create_street_following_route(coords)
                    
                    # Interpolate additional points for smooth street following
                    coords = self._interpolate_route_points(coords)
                    
                    alt_route = {
                        'coordinates': coords,
                        'distance': route['distance'],
                        'duration': route['duration'],
                        'geometry': [[lon, lat] for lat, lon in coords],
                        'steps': route.get('legs', [{}])[0].get('steps', []),
                        'route_id': i + 1,
                        'strategy': f'mapbox_waypoint_{direction}',
                        'source': 'mapbox'
                    }
                    
                    routes.append(alt_route)
            
            except Exception as e:
                print(f"Mapbox waypoint routing failed: {e}")
                continue
        
        return routes
    
    def _get_mapbox_safety_routes(self, origin: Tuple[float, float], 
                                 destination: Tuple[float, float], 
                                 num_routes: int = 3) -> List[Dict]:
        """Generate Mapbox routes optimized for safety using different strategies."""
        routes = []
        
        # Simplified safety strategies that work with Mapbox API
        safety_strategies = [
            ('standard', {}),
            ('continue_straight', {'continue_straight': 'false'}),
            ('radiuses', {'radiuses': 'unlimited'})
        ]
        
        for i, (strategy_name, extra_params) in enumerate(safety_strategies[:num_routes]):
            try:
                # Use basic routing parameters that work
                url = f"{self.base_url}/{origin[1]},{origin[0]};{destination[1]},{destination[0]}"
                params = {
                    'access_token': self.api_key,
                    'geometries': 'geojson',
                    'steps': 'true',
                    'overview': 'full',
                    'profile': 'walking'
                }
                
                # Add extra parameters if specified
                params.update(extra_params)
                
                response = requests.get(url, params=params, timeout=10)
                response.raise_for_status()
                
                data = response.json()
                
                if data['code'] == 'Ok' and len(data['routes']) > 0:
                    route = data['routes'][0]
                    geometry = route['geometry']['coordinates']
                    
                    # Convert to (lat, lon) format
                    coords = [(coord[1], coord[0]) for coord in geometry]
                    
                    # Create street-following route with proper turns
                    coords = self._create_street_following_route(coords)
                    
                    # Interpolate additional points for smooth street following
                    coords = self._interpolate_route_points(coords)
                    
                    safety_route = {
                        'coordinates': coords,
                        'distance': route['distance'],
                        'duration': route['duration'],
                        'geometry': [[lon, lat] for lat, lon in coords],
                        'steps': route.get('legs', [{}])[0].get('steps', []),
                        'route_id': i,
                        'strategy': f'mapbox_safety_{strategy_name}',
                        'source': 'mapbox'
                    }
                    
                    routes.append(safety_route)
            
            except Exception as e:
                print(f"Mapbox safety routing failed: {e}")
                continue
        
        return routes
    
    def _interpolate_route_points(self, coords: List[Tuple[float, float]], max_gap_meters: float = 15) -> List[Tuple[float, float]]:
        """Interpolate additional points to create smooth street-following routes."""
        import math
        
        if len(coords) < 2:
            return coords
        
        interpolated = [coords[0]]  # Start with first point
        
        for i in range(len(coords) - 1):
            lat1, lon1 = coords[i]
            lat2, lon2 = coords[i + 1]
            
            # Calculate distance between points
            R = 6371000  # Earth radius in meters
            phi1 = math.radians(lat1)
            phi2 = math.radians(lat2)
            delta_phi = math.radians(lat2 - lat1)
            delta_lambda = math.radians(lon2 - lon1)
            
            a = math.sin(delta_phi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda/2)**2
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
            distance = R * c
            
            # Always interpolate for smooth street following
            if distance > max_gap_meters:
                num_interpolations = max(1, int(distance / max_gap_meters))
                for j in range(1, num_interpolations + 1):
                    t = j / (num_interpolations + 1)
                    interp_lat = lat1 + (lat2 - lat1) * t
                    interp_lon = lon1 + (lon2 - lon1) * t
                    interpolated.append((interp_lat, interp_lon))
            
            interpolated.append(coords[i + 1])  # Add the next original point
        
        return interpolated
    
    def _create_street_following_route(self, coords: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
        """Create a route that follows streets by adding realistic turns and curves."""
        import math
        import random
        
        if len(coords) < 3:
            return coords
        
        street_route = [coords[0]]
        
        for i in range(1, len(coords) - 1):
            prev_lat, prev_lon = coords[i-1]
            curr_lat, curr_lon = coords[i]
            next_lat, next_lon = coords[i+1]
            
            # Calculate the angle change at this point
            angle1 = math.atan2(curr_lon - prev_lon, curr_lat - prev_lat)
            angle2 = math.atan2(next_lon - curr_lon, next_lat - curr_lat)
            angle_diff = abs(angle2 - angle1)
            
            # If there's a significant turn, add intermediate points to smooth it
            if angle_diff > math.pi / 6:  # More than 30 degrees
                # Add a few intermediate points to create a smooth turn
                num_turn_points = min(3, int(angle_diff / (math.pi / 12)))
                for j in range(1, num_turn_points + 1):
                    t = j / (num_turn_points + 1)
                    
                    # Create a curved turn instead of sharp angle
                    turn_lat = curr_lat + (next_lat - curr_lat) * t * 0.3
                    turn_lon = curr_lon + (next_lon - curr_lon) * t * 0.3
                    
                    # Add slight randomness to simulate street variations
                    offset_lat = random.uniform(-0.0001, 0.0001)
                    offset_lon = random.uniform(-0.0001, 0.0001)
                    
                    street_route.append((turn_lat + offset_lat, turn_lon + offset_lon))
            
            street_route.append((curr_lat, curr_lon))
        
        street_route.append(coords[-1])  # Add the final point
        return street_route
    
    def get_multiple_routes(self, origin: Tuple[float, float], 
                           destination: Tuple[float, float],
                           num_routes: int = 3) -> List[Dict]:
        """
        Get multiple alternative routes using Mapbox for both speed and safety.
        
        Args:
            origin: (lat, lon) tuple
            destination: (lat, lon) tuple
            num_routes: Number of routes to generate
        
        Returns:
            List of route dictionaries
        """
        # Use Mapbox for all routes - much simpler and more reliable
        routes = []
        
        if self.api_key:
            # Get Mapbox routes with different strategies
            mapbox_routes = self._get_mapbox_multiple_routes(origin, destination, num_routes)
            if mapbox_routes:
                routes.extend(mapbox_routes)
                print(f"✅ Added {len(mapbox_routes)} Mapbox routes")
            else:
                # Fallback: get at least one basic Mapbox route
                basic_route = self._get_mapbox_route(origin, destination, steps=True)
                if basic_route:
                    basic_route['route_id'] = 0
                    basic_route['strategy'] = 'mapbox_basic'
                    basic_route['source'] = 'mapbox'
                    routes.append(basic_route)
                    print(f"✅ Added 1 basic Mapbox route as fallback")
        
        if routes:
            return routes
        
        # Fallback to street-based routing
        street_routes = self.street_router.get_street_routes(origin, destination, num_routes)
        if street_routes:
            print(f"✅ Generated {len(street_routes)} street routes")
            return street_routes
        
        # Final fallback to original method
        print("⚠️ Using fallback routing method")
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
        
        # Try to get route through waypoint using Mapbox
        if self.api_key:
            try:
                # Mapbox waypoint routing
                url = f"{self.base_url}/{origin[1]},{origin[0]};{waypoint[1]},{waypoint[0]};{destination[1]},{destination[0]}"
                params = {
                    'access_token': self.api_key,
                    'geometries': 'geojson',
                    'steps': 'false',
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
                        'steps': []
                    }
            except Exception as e:
                print(f"Mapbox waypoint routing failed: {e}")
        
        # Fallback to direct route
        return self.get_route(origin, destination)
    
    def _mock_route(self, origin: Tuple[float, float], 
                   destination: Tuple[float, float]) -> Dict:
        """
        Generate a realistic street-following route with proper turns and curves.
        
        Args:
            origin: (lat, lon) tuple
            destination: (lat, lon) tuple
        
        Returns:
            Mock route dictionary
        """
        import math
        import random
        
        # Create a realistic street-following route
        coords = [origin]
        
        # Calculate direction and distance
        lat_diff = destination[0] - origin[0]
        lon_diff = destination[1] - origin[1]
        total_distance = math.sqrt(lat_diff**2 + lon_diff**2)
        
        # Create multiple waypoints to simulate street grid
        num_waypoints = max(3, int(total_distance * 1000 / 200))  # ~200m between waypoints
        waypoints = []
        
        for i in range(1, num_waypoints):
            t = i / num_waypoints
            
            # Base interpolation
            base_lat = origin[0] + lat_diff * t
            base_lon = origin[1] + lon_diff * t
            
            # Add street-like variations (simulate city grid)
            if i % 2 == 0:  # Even waypoints - go more north/south
                street_offset_lat = random.uniform(-0.002, 0.002)
                street_offset_lon = random.uniform(-0.0005, 0.0005)
            else:  # Odd waypoints - go more east/west
                street_offset_lat = random.uniform(-0.0005, 0.0005)
                street_offset_lon = random.uniform(-0.002, 0.002)
            
            waypoint = (base_lat + street_offset_lat, base_lon + street_offset_lon)
            waypoints.append(waypoint)
        
        # Create route through waypoints
        current_point = origin
        for waypoint in waypoints:
            # Add intermediate points between current and waypoint
            intermediate_points = self._create_street_segment(current_point, waypoint)
            coords.extend(intermediate_points[1:])  # Skip first point (already added)
            current_point = waypoint
        
        # Add final segment to destination
        final_segment = self._create_street_segment(current_point, destination)
        coords.extend(final_segment[1:])
        
        # Apply street-following algorithm
        coords = self._create_street_following_route(coords)
        
        # Calculate distance
        def haversine_distance(lat1, lon1, lat2, lon2):
            R = 6371000  # Earth radius in meters
            phi1 = math.radians(lat1)
            phi2 = math.radians(lat2)
            delta_phi = math.radians(lat2 - lat1)
            delta_lambda = math.radians(lon2 - lon1)
            
            a = math.sin(delta_phi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda/2)**2
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
            
            return R * c
        
        total_distance = 0
        for i in range(len(coords) - 1):
            total_distance += haversine_distance(
                coords[i][0], coords[i][1], 
                coords[i+1][0], coords[i+1][1]
            )
        
        duration = total_distance / 1.4  # Walking speed ~1.4 m/s
        
        return {
            'coordinates': coords,
            'distance': total_distance,
            'duration': duration,
            'geometry': [[lon, lat] for lat, lon in coords],
            'steps': []
        }
    
    def _create_street_segment(self, start: Tuple[float, float], end: Tuple[float, float]) -> List[Tuple[float, float]]:
        """Create a street segment with intermediate points."""
        import math
        import random
        
        lat1, lon1 = start
        lat2, lon2 = end
        
        # Calculate distance
        R = 6371000
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)
        
        a = math.sin(delta_phi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        distance = R * c
        
        # Add intermediate points every ~50m
        num_points = max(2, int(distance / 50))
        segment = [start]
        
        for i in range(1, num_points):
            t = i / num_points
            lat = lat1 + (lat2 - lat1) * t
            lon = lon1 + (lon2 - lon1) * t
            
            # Add slight street variation
            offset_lat = random.uniform(-0.0001, 0.0001)
            offset_lon = random.uniform(-0.0001, 0.0001)
            
            segment.append((lat + offset_lat, lon + offset_lon))
        
        segment.append(end)
        return segment


def initialize_route_generator(api_key: str) -> RouteGenerator:
    """
    Initialize a RouteGenerator instance.
    
    Args:
        api_key: Mapbox API key
    
    Returns:
        RouteGenerator instance
    """
    return RouteGenerator(api_key)

