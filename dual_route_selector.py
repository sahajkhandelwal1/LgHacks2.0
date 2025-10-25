"""
Dual route selector that completely separates Google Maps (standard) and Mapbox (safety).
This ensures maximum visual and algorithmic separation between routes.
"""

import numpy as np
from typing import List, Dict, Tuple, Optional
from google_routing import GoogleRouteGenerator
from mapbox_safety_routing import MapboxSafetyRouteGenerator
from risk_model import RiskScorer

class DualRouteSelector:
    """
    Dual route selector with complete separation:
    - Google Maps: Standard/fastest routes (what everyone uses)
    - Mapbox: AI-powered safety routes (completely different paths)
    """
    
    def __init__(self, risk_scorer: RiskScorer, google_api_key: str = None, mapbox_api_key: str = None):
        """
        Initialize dual route selector.
        
        Args:
            risk_scorer: RiskScorer instance for safety analysis
            google_api_key: Google Maps API key
            mapbox_api_key: Mapbox API key
        """
        self.risk_scorer = risk_scorer
        self.google_router = GoogleRouteGenerator(google_api_key)
        self.mapbox_safety_router = MapboxSafetyRouteGenerator(mapbox_api_key)
        
        print("🔄 Dual Route Selector initialized")
        print("  📍 Google Maps: Standard routes (what everyone uses)")
        print("  🛡️ Mapbox: AI-powered safety routes (completely different)")
    
    def get_dual_routes(self, origin: Tuple[float, float], destination: Tuple[float, float], 
                       safety_weight: float = 0.7, day_of_week: int = 0, hour: int = 20) -> Tuple[Dict, Dict]:
        """
        Get both standard and safety routes with complete separation.
        
        Args:
            origin: (lat, lon) tuple
            destination: (lat, lon) tuple
            safety_weight: Safety prioritization (0.0-1.0)
            day_of_week: Day of week (0=Monday, 6=Sunday)
            hour: Hour of day (0-23)
            
        Returns:
            Tuple of (standard_route, safety_route)
        """
        print(f"🔄 Getting dual routes with complete separation...")
        print(f"📍 Origin: {origin}")
        print(f"📍 Destination: {destination}")
        print(f"⚖️ Safety weight: {safety_weight}")
        
        # Get Google Maps standard route (what everyone uses)
        print(f"\\n🗺️ Getting Google Maps standard route...")
        standard_route = self._get_google_standard_route(origin, destination)
        
        # Get Mapbox safety route (AI-powered, completely different)
        print(f"\\n🛡️ Getting Mapbox AI safety route...")
        safety_route = self._get_mapbox_safety_route(origin, destination, safety_weight, day_of_week, hour)
        
        if standard_route and safety_route:
            print(f"\\n✅ Dual routes generated successfully!")
            print(f"📍 Google Maps standard: {standard_route.get('distance', 0):.0f}m")
            print(f"🛡️ Mapbox AI safety: {safety_route.get('distance', 0):.0f}m")
            print(f"📊 Distance difference: {abs(standard_route.get('distance', 0) - safety_route.get('distance', 0)):.0f}m")
            
            # Verify complete separation
            self._verify_route_separation(standard_route, safety_route)
        else:
            print(f"❌ Failed to generate dual routes")
            if not standard_route:
                print(f"  - Google Maps route failed (check GOOGLE_MAPS_API_KEY)")
            if not safety_route:
                print(f"  - Mapbox safety route failed (check MAPBOX_API_KEY)")
            
            # Provide fallback routes if one fails
            if standard_route and not safety_route:
                print(f"⚠️ Using Google Maps route only")
                return standard_route, None
            elif safety_route and not standard_route:
                print(f"⚠️ Using Mapbox route only")
                return None, safety_route
        
        return standard_route, safety_route
    
    def _get_google_standard_route(self, origin: Tuple[float, float], destination: Tuple[float, float]) -> Optional[Dict]:
        """Get Google Maps standard route (what everyone uses)."""
        try:
            # Get multiple Google routes and select the best standard one
            google_routes = self.google_router.get_multiple_google_routes(origin, destination, num_routes=3)
            
            if not google_routes:
                print("❌ No Google Maps routes available")
                return None
            
            # Select the standard route (first one, what everyone uses)
            standard_route = google_routes[0]
            standard_route['route_type'] = 'standard'
            standard_route['source'] = 'google_maps'
            standard_route['strategy'] = 'google_standard'
            
            print(f"✅ Google Maps standard route: {standard_route.get('distance', 0):.0f}m")
            return standard_route
            
        except Exception as e:
            print(f"❌ Google Maps standard route failed: {e}")
            return None
    
    def _get_mapbox_safety_route(self, origin: Tuple[float, float], destination: Tuple[float, float], 
                                safety_weight: float, day_of_week: int, hour: int) -> Optional[Dict]:
        """Get Mapbox AI-powered safety route."""
        try:
            # Get multiple Mapbox safety routes
            safety_routes = self.mapbox_safety_router.get_multiple_safety_routes(
                origin, destination, safety_weight, num_routes=4
            )
            
            if not safety_routes:
                print("❌ No Mapbox safety routes available")
                return None
            
            # Analyze safety routes and select the safest one
            best_safety_route = self._analyze_safety_routes(safety_routes, day_of_week, hour)
            
            if best_safety_route:
                best_safety_route['route_type'] = 'safety'
                best_safety_route['source'] = 'mapbox_safety'
                print(f"✅ Mapbox AI safety route: {best_safety_route.get('distance', 0):.0f}m")
                return best_safety_route
            else:
                # Fallback to first available route
                fallback_route = safety_routes[0]
                fallback_route['route_type'] = 'safety'
                fallback_route['source'] = 'mapbox_safety'
                print(f"✅ Mapbox fallback safety route: {fallback_route.get('distance', 0):.0f}m")
                return fallback_route
                
        except Exception as e:
            print(f"❌ Mapbox safety route failed: {e}")
            return None
    
    def _analyze_safety_routes(self, routes: List[Dict], day_of_week: int, hour: int) -> Optional[Dict]:
        """Analyze safety routes and select the safest one."""
        if not routes:
            return None
        
        print(f"🔍 Analyzing {len(routes)} Mapbox safety routes...")
        
        best_route = None
        best_score = float('inf')
        
        for i, route in enumerate(routes):
            coords = route.get('coordinates', [])
            if not coords:
                continue
            
            print(f"  📍 Safety Route {i+1}: {len(coords)} points, {route.get('distance', 0):.0f}m")
            
            # Score route segments for safety
            risk_scores = self.risk_scorer.score_route_segments(coords, day_of_week, hour)
            
            # Calculate safety score (lower is safer)
            avg_risk = np.mean(risk_scores)
            max_risk = np.max(risk_scores)
            safety_score = avg_risk + (max_risk * 0.3)  # Weight max risk more heavily
            
            print(f"    ⚠️ Avg Risk: {avg_risk:.1f}, Max Risk: {max_risk:.1f}, Safety Score: {safety_score:.1f}")
            
            if safety_score < best_score:
                best_score = safety_score
                best_route = route
                best_route['scoring'] = {
                    'avg_risk': avg_risk,
                    'max_risk': max_risk,
                    'safety_score': safety_score,
                    'risk_scores': risk_scores
                }
        
        if best_route:
            print(f"✅ Selected safest route with score: {best_score:.1f}")
        else:
            print(f"❌ No safe route found")
        
        return best_route
    
    def _verify_route_separation(self, standard_route: Dict, safety_route: Dict):
        """Verify that routes are completely separated."""
        if not standard_route or not safety_route:
            return
        
        # Check distance difference
        standard_dist = standard_route.get('distance', 0)
        safety_dist = safety_route.get('distance', 0)
        distance_diff = abs(standard_dist - safety_dist)
        
        # Check coordinate difference
        standard_coords = standard_route.get('coordinates', [])
        safety_coords = safety_route.get('coordinates', [])
        
        coord_difference = 0
        if standard_coords and safety_coords:
            # Compare first few coordinates
            min_len = min(len(standard_coords), len(safety_coords), 5)
            for i in range(min_len):
                if i < len(standard_coords) and i < len(safety_coords):
                    lat_diff = abs(standard_coords[i][0] - safety_coords[i][0])
                    lon_diff = abs(standard_coords[i][1] - safety_coords[i][1])
                    coord_difference += lat_diff + lon_diff
        
        print(f"\\n🔍 ROUTE SEPARATION VERIFICATION:")
        print(f"  📏 Distance difference: {distance_diff:.0f}m")
        print(f"  📍 Coordinate difference: {coord_difference:.6f}")
        print(f"  🗺️ Standard source: {standard_route.get('source', 'unknown')}")
        print(f"  🛡️ Safety source: {safety_route.get('source', 'unknown')}")
        
        if distance_diff > 500 and coord_difference > 0.001:
            print(f"  ✅ Routes are completely separated!")
        elif distance_diff > 200:
            print(f"  ⚠️ Routes are somewhat different")
        else:
            print(f"  ❌ Routes are too similar!")
    
    def get_route_comparison(self, standard_route: Dict, safety_route: Dict) -> Dict:
        """Get detailed comparison between standard and safety routes."""
        if not standard_route or not safety_route:
            return {}
        
        comparison = {
            'standard': {
                'distance': standard_route.get('distance', 0),
                'duration': standard_route.get('duration', 0),
                'source': standard_route.get('source', 'unknown'),
                'strategy': standard_route.get('strategy', 'unknown'),
                'points': len(standard_route.get('coordinates', []))
            },
            'safety': {
                'distance': safety_route.get('distance', 0),
                'duration': safety_route.get('duration', 0),
                'source': safety_route.get('source', 'unknown'),
                'strategy': safety_route.get('strategy', 'unknown'),
                'points': len(safety_route.get('coordinates', [])),
                'avg_risk': safety_route.get('scoring', {}).get('avg_risk', 0),
                'max_risk': safety_route.get('scoring', {}).get('max_risk', 0)
            }
        }
        
        # Calculate differences
        comparison['differences'] = {
            'distance_diff': abs(comparison['standard']['distance'] - comparison['safety']['distance']),
            'duration_diff': abs(comparison['standard']['duration'] - comparison['safety']['duration']),
            'distance_ratio': comparison['safety']['distance'] / comparison['standard']['distance'] if comparison['standard']['distance'] > 0 else 1
        }
        
        return comparison
