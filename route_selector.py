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
                           hour: int = 20, exclude_fastest: bool = True, 
                           safety_weight: float = 0.7) -> Tuple[Dict, Dict]:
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
        
        # Find the fastest route index to exclude it from safety analysis
        fastest_idx = None
        if exclude_fastest:
            fastest_idx = min(range(len(routes)), key=lambda x: routes[x].get('distance', float('inf')))
            fastest_distance = routes[fastest_idx].get('distance', 0)
            print(f"🚫 Excluding Route {fastest_idx+1} (fastest/shortest: {fastest_distance:.0f}m) from safety analysis")
        
        for i, route in enumerate(routes):
            # Skip the fastest route if we're excluding it
            if exclude_fastest and i == fastest_idx:
                print(f"  ⏭️ Skipping Route {i+1} (fastest route)")
                continue
            coords = route.get('coordinates', [])
            if not coords:
                continue
            
            print(f"  📍 Route {i+1}: {len(coords)} points, {route.get('distance', 0):.0f}m")
            
            # Score route segments
            risk_scores = self.risk_scorer.score_route_segments(coords, day_of_week, hour)
            
            # Calculate total cost with safety weight
            total_cost = self._calculate_route_cost(coords, risk_scores, route.get('distance', 0), safety_weight)
            
            route_scores[i] = {
                'cost': total_cost,
                'avg_risk': np.mean(risk_scores),
                'max_risk': np.max(risk_scores),
                'risk_scores': risk_scores,
                'route_id': route.get('route_id', i),
                'strategy': route.get('strategy', 'unknown'),
                'source': route.get('source', 'unknown')
            }
            
            print(f"    ⚠️ Avg Risk: {np.mean(risk_scores):.1f}, Max Risk: {np.max(risk_scores):.1f}")
        
        # ENHANCED: Analyze all routes and find the truly safest one
        print(f"🗺️ Analyzing {len(routes)} Mapbox routes for safety...")
        
        # Find safest route from all available routes
        if route_scores:
            # Show all route costs for debugging
            print("📊 Route Safety Analysis:")
            for i, score_data in route_scores.items():
                cost = score_data.get('cost', 0)
                avg_risk = score_data.get('avg_risk', 0)
                max_risk = score_data.get('max_risk', 0)
                strategy = score_data.get('strategy', 'unknown')
                print(f"  Route {i+1}: Cost {cost:.1f}, Avg Risk {avg_risk:.1f}, Max Risk {max_risk:.1f} ({strategy})")
            
            # Find the route with the lowest cost (safest)
            best_idx = min(route_scores.keys(), key=lambda x: route_scores[x]['cost'])
            selected_route = routes[best_idx]
            selected_route['scoring'] = route_scores[best_idx]
            
            # Verify we're not selecting the same route as fastest
            if exclude_fastest and best_idx == fastest_idx:
                print(f"⚠️ WARNING: Safest route is the same as fastest route!")
                print(f"🔧 Trying alternative selection...")
                
                # Try to find the second-best route
                if len(route_scores) > 1:
                    sorted_scores = sorted(route_scores.items(), key=lambda x: x[1]['cost'])
                    best_idx = sorted_scores[1][0]  # Second best
                    selected_route = routes[best_idx]
                    selected_route['scoring'] = route_scores[best_idx]
                    print(f"✅ Selected alternative Route {best_idx+1} as safest")
                else:
                    print(f"❌ No alternative routes available")
            
            # Mark as safest route
            selected_route['source'] = 'mapbox'
            selected_route['route_type'] = 'safest'
            
            print(f"✅ Selected Mapbox Route {best_idx+1} as safest (strategy: {route_scores[best_idx]['strategy']})")
            print(f"🛡️ Mapbox route selected for safety analysis")
            print(f"📊 Safest route cost: {route_scores[best_idx]['cost']:.1f}")
            print(f"📏 Safest route distance: {selected_route.get('distance', 0):.0f}m")
        else:
            print("❌ No route scores available for safety analysis")
            return None, {}
        
        # Also find the shortest route for comparison
        shortest_idx = min(route_scores.keys(), key=lambda x: routes[x].get('distance', float('inf')))
        shortest_route = routes[shortest_idx]
        
        print(f"📏 Shortest route: Route {shortest_idx+1} ({shortest_route.get('distance', 0):.0f}m)")
        
        # Show safety vs distance trade-off
        safest_distance = selected_route.get('distance', 0)
        shortest_distance = shortest_route.get('distance', 0)
        
        if safest_distance > shortest_distance * 1.2:  # 20% longer
            print(f"⚠️ Safest route is {((safest_distance/shortest_distance)-1)*100:.0f}% longer than shortest")
            print(f"💡 Safety prioritized over distance")
        else:
            print(f"✅ Safest route is also efficient (similar distance)")
        
        return selected_route, route_scores
    
    def select_fastest_route(self, routes: List[Dict]) -> Tuple[Dict, Dict]:
        """
        Select the fastest route (shortest distance from Mapbox routes).
        
        Args:
            routes: List of route dictionaries
            
        Returns:
            Tuple of (fastest_route, route_analysis)
        """
        if not routes:
            return None, {}
        
        print(f"🚀 Finding fastest route (shortest distance) from {len(routes)} Mapbox options...")
        
        # Find fastest route by SHORTEST DISTANCE (not duration)
        fastest_idx = min(range(len(routes)), key=lambda x: routes[x].get('distance', float('inf')))
        fastest_route = routes[fastest_idx]
        
        # Mark as fastest route
        fastest_route['route_type'] = 'fastest'
        fastest_route['source'] = 'mapbox'
        
        print(f"✅ Selected Mapbox Route {fastest_idx+1} as fastest (shortest distance)")
        print(f"🚀 Mapbox route selected for shortest distance")
        
        # Analyze all routes
        route_analysis = {}
        for i, route in enumerate(routes):
            route_analysis[i] = {
                'distance': route.get('distance', 0),
                'duration': route.get('duration', 0),
                'points': len(route.get('coordinates', [])),
                'strategy': route.get('strategy', 'unknown'),
                'source': route.get('source', 'unknown')
            }
        
        print(f"🚀 Fastest Route: {fastest_route.get('distance', 0):.0f}m, {fastest_route.get('duration', 0):.0f}s")
        
        return fastest_route, route_analysis
    
    def select_shortest_route(self, routes: List[Dict]) -> Tuple[Dict, Dict]:
        """
        Select the shortest route by distance.
        
        Args:
            routes: List of route dictionaries
            
        Returns:
            Tuple of (shortest_route, route_analysis)
        """
        if not routes:
            return None, {}
        
        print(f"🔍 Finding shortest route from {len(routes)} options...")
        
        # Find route with minimum distance
        shortest_idx = min(range(len(routes)), key=lambda x: routes[x].get('distance', float('inf')))
        shortest_route = routes[shortest_idx]
        
        # Analyze all routes
        route_analysis = {}
        for i, route in enumerate(routes):
            route_analysis[i] = {
                'distance': route.get('distance', 0),
                'duration': route.get('duration', 0),
                'points': len(route.get('coordinates', [])),
                'strategy': route.get('strategy', 'unknown')
            }
        
        print(f"✅ Selected Route {shortest_idx+1} as shortest ({shortest_route.get('distance', 0):.0f}m)")
        
        return shortest_route, route_analysis
    
    def _calculate_route_cost(self, coords: List[Tuple[float, float]], 
                              risk_scores: List[float], 
                              distance: float, safety_weight: float = 0.7) -> float:
        """
        Calculate combined cost for a route with enhanced sensitivity.
        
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
        
        # SAFETY-WEIGHTED cost calculation
        # safety_weight: 0.0 = prioritize distance, 1.0 = prioritize safety
        total_cost = 0
        
        # Analyze route characteristics
        avg_risk = np.mean(risk_scores)
        max_risk = np.max(risk_scores)
        risk_variance = np.var(risk_scores)
        
        # Count risk segments
        low_risk_segments = sum(1 for risk in risk_scores if risk < 5.0)
        medium_risk_segments = sum(1 for risk in risk_scores if 5.0 <= risk < 5.5)
        high_risk_segments = sum(1 for risk in risk_scores if 5.5 <= risk < 6.0)
        very_high_risk_segments = sum(1 for risk in risk_scores if risk >= 6.0)
        
        # Calculate segment costs with safety weight
        for length, risk in zip(segment_lengths, risk_scores):
            # Base segment cost (distance)
            base_cost = length
            
            # Enhanced safety penalty with more dramatic scaling
            if risk >= 6.0:
                # Very high risk - exponential penalty
                safety_penalty = (10.0 + (risk - 6.0) * 20.0) * safety_weight
            elif risk >= 5.5:
                # High risk - strong penalty
                safety_penalty = (5.0 + (risk - 5.5) * 10.0) * safety_weight
            elif risk >= 5.0:
                # Medium risk - moderate penalty
                safety_penalty = (2.0 + (risk - 5.0) * 3.0) * safety_weight
            else:
                # Low risk - small bonus
                safety_penalty = (0.1 + (5.0 - risk) * 0.2) * safety_weight
            
            # Combine distance and safety with enhanced scaling
            segment_cost = base_cost + (base_cost * safety_penalty)
            total_cost += segment_cost
        
        # Enhanced route-level penalties with dramatic safety weight scaling
        total_cost += high_risk_segments * 2000 * safety_weight
        total_cost += very_high_risk_segments * 5000 * safety_weight
        
        # Route consistency penalty (enhanced)
        if risk_variance > 0.5:
            total_cost += risk_variance * 2000 * safety_weight
        
        # Distance penalty (inverse of safety weight) - more dramatic
        if distance > 2000:
            distance_penalty = (distance - 2000) * 2.0 * (1.0 - safety_weight)
            total_cost += distance_penalty
        
        # Add a base distance cost that gets reduced with higher safety weight
        base_distance_cost = distance * (1.0 - safety_weight * 0.5)
        total_cost += base_distance_cost
        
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

