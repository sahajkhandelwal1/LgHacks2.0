"""Route selection algorithm balancing safety and speed."""
from typing import List, Tuple, Dict
import numpy as np
from risk_model import RiskScorer
import config


class RouteSelector:
    """Select optimal route balancing safety and speed."""
    
    def __init__(self, risk_scorer: RiskScorer):
        """
        Initialize route selector.
        
        Args:
            risk_scorer: RiskScorer instance for predicting risk scores
        """
        self.risk_scorer = risk_scorer
        self.safety_weight = config.SAFETY_WEIGHT
    
    def select_safest_route(self, routes: List[Dict], day_of_week: int = 0, 
                           hour: int = 20) -> Tuple[Dict, Dict]:
        """
        Select the safest route from real street routes.
        
        Args:
            routes: List of street route dictionaries with 'coordinates' and 'distance'
            day_of_week: Day of week (0=Monday, 6=Sunday)
            hour: Hour of day (0-23)
        
        Returns:
            Tuple of (selected_route, route_scores)
        """
        if not routes:
            return None, {}
        
        print(f"🔍 Analyzing {len(routes)} street routes for safety...")
        route_scores = {}
        
        for i, route in enumerate(routes):
            coords = route.get('coordinates', [])
            if not coords:
                continue
            
            print(f"  📍 Route {i+1}: {len(coords)} points, {route.get('distance', 0):.0f}m")
            
            # Score route segments
            risk_scores = self.risk_scorer.score_route_segments(coords, day_of_week, hour)
            
            # Calculate total cost
            total_cost = self._calculate_route_cost(coords, risk_scores, route.get('distance', 0))
            
            route_scores[i] = {
                'cost': total_cost,
                'avg_risk': np.mean(risk_scores),
                'max_risk': np.max(risk_scores),
                'risk_scores': risk_scores,
                'route_id': route.get('route_id', i),
                'strategy': route.get('strategy', 'unknown')
            }
            
            print(f"    ⚠️ Avg Risk: {np.mean(risk_scores):.1f}, Max Risk: {np.max(risk_scores):.1f}")
        
        # Select route with minimum cost (safest)
        best_idx = min(route_scores.keys(), key=lambda x: route_scores[x]['cost'])
        selected_route = routes[best_idx]
        
        # Add scoring info to route
        selected_route['scoring'] = route_scores[best_idx]
        
        print(f"✅ Selected Route {best_idx+1} as safest (strategy: {route_scores[best_idx]['strategy']})")
        
        return selected_route, route_scores
    
    def _calculate_route_cost(self, coords: List[Tuple[float, float]], 
                             risk_scores: List[float], 
                             distance: float) -> float:
        """
        Calculate combined cost for a route.
        
        Args:
            coords: Route coordinates
            risk_scores: Risk scores for each segment
            distance: Total route distance in meters
        
        Returns:
            Total cost score
        """
        if not coords or not risk_scores:
            return float('inf')
        
        # Calculate segment lengths
        segment_lengths = []
        for i in range(len(coords) - 1):
            length = self._haversine_distance(coords[i], coords[i+1])
            segment_lengths.append(length)
        
        # Calculate weighted cost
        # segment_cost = segment_length * (1 + risk_score/100 * safety_weight)
        total_cost = 0
        for length, risk in zip(segment_lengths, risk_scores):
            safety_factor = risk / 100 * self.safety_weight
            segment_cost = length * (1 + safety_factor)
            total_cost += segment_cost
        
        return total_cost
    
    def _haversine_distance(self, coord1: Tuple[float, float], 
                           coord2: Tuple[float, float]) -> float:
        """
        Calculate distance between two points using Haversine formula.
        
        Args:
            coord1: (lat, lon) tuple
            coord2: (lat, lon) tuple
        
        Returns:
            Distance in meters
        """
        import math
        
        R = 6371000  # Earth radius in meters
        lat1, lon1 = math.radians(coord1[0]), math.radians(coord1[1])
        lat2, lon2 = math.radians(coord2[0]), math.radians(coord2[1])
        
        delta_lat = lat2 - lat1
        delta_lon = lon2 - lon1
        
        a = math.sin(delta_lat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        
        return R * c
    
    def compare_routes(self, routes: List[Dict], day_of_week: int = 0, 
                      hour: int = 20) -> Dict:
        """
        Compare multiple routes and provide analysis.
        
        Args:
            routes: List of route dictionaries
            day_of_week: Day of week
            hour: Hour of day
        
        Returns:
            Dictionary with comparison data
        """
        if not routes:
            return {}
        
        comparison = {
            'fastest_route': routes[0],  # Assume first is fastest
            'safest_route': None,
            'scores': {}
        }
        
        # Score all routes
        _, route_scores = self.select_safest_route(routes, day_of_week, hour)
        
        # Find safest route
        safest_idx = min(route_scores.keys(), key=lambda x: route_scores[x]['avg_risk'])
        comparison['safest_route'] = routes[safest_idx]
        comparison['scores'] = route_scores
        
        return comparison


def initialize_route_selector(risk_scorer: RiskScorer) -> RouteSelector:
    """
    Initialize a RouteSelector instance.
    
    Args:
        risk_scorer: RiskScorer instance
    
    Returns:
        RouteSelector instance
    """
    return RouteSelector(risk_scorer)

