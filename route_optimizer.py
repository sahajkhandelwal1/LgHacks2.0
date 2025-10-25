"""Route optimization module for selecting optimal and safe routes."""
from typing import List, Dict, Optional, Tuple
import asyncio


class RouteOptimizer:
    """Optimize route selection for optimal and safe routes."""
    
    def __init__(self, risk_scorer):
        """
        Initialize route optimizer.
        
        Args:
            risk_scorer: RiskScorer instance for safety analysis
        """
        self.risk_scorer = risk_scorer
    
    def select_optimal_route(self, routes: List[Dict]) -> Optional[Dict]:
        """
        Select the optimal route (fastest/shortest).
        
        Args:
            routes: List of route dictionaries
            
        Returns:
            Optimal route dictionary or None if no routes
        """
        if not routes:
            return None
        
        print(f"🔍 Selecting optimal route from {len(routes)} candidates")
        
        # Sort by distance first, then by duration
        sorted_routes = sorted(routes, key=lambda r: (r.get('distance', float('inf')), r.get('duration', float('inf'))))
        
        optimal_route = sorted_routes[0]
        optimal_route['type'] = 'best'
        optimal_route['label'] = 'Best Route'
        
        print(f"✅ Selected optimal route: {optimal_route.get('distance', 0):.0f}m, {optimal_route.get('duration', 0):.0f}s")
        
        return optimal_route
    
    def select_fastest_route(self, routes: List[Dict], exclude_routes: List[Dict] = None) -> Optional[Dict]:
        """
        Select the fastest route (shortest duration).
        
        Args:
            routes: List of route dictionaries
            exclude_routes: Routes to exclude from selection
            
        Returns:
            Fastest route dictionary or None if no routes
        """
        if not routes:
            return None
        
        print(f"⚡ Selecting fastest route from {len(routes)} candidates")
        
        # Filter out excluded routes
        candidate_routes = routes
        if exclude_routes:
            candidate_routes = [r for r in routes if r not in exclude_routes]
        
        if not candidate_routes:
            print("⚠️ No candidate routes after exclusions")
            return None
        
        # Sort by duration (fastest first)
        sorted_routes = sorted(candidate_routes, key=lambda r: r.get('duration', float('inf')))
        
        fastest_route = sorted_routes[0]
        fastest_route['type'] = 'fastest'
        fastest_route['label'] = 'Fastest Route'
        
        print(f"✅ Selected fastest route: {fastest_route.get('duration', 0):.0f}s, {fastest_route.get('distance', 0):.0f}m")
        
        return fastest_route
    
    async def select_safe_route(self, routes: List[Dict], exclude_route: Optional[Dict] = None) -> Optional[Dict]:
        """
        Select the safest route with moderate difference from optimal.
        
        Args:
            routes: List of route dictionaries
            exclude_route: Route to exclude from selection (usually the optimal route)
            
        Returns:
            Safest route dictionary or None if no routes
        """
        if not routes:
            return None
        
        print(f"🛡️ Selecting safe route from {len(routes)} candidates")
        
        # Filter out the excluded route
        candidate_routes = [r for r in routes if r != exclude_route]
        
        if not candidate_routes:
            print("⚠️ No candidate routes after exclusion")
            return None
        
        # Analyze safety for all candidate routes
        safety_scores = []
        for i, route in enumerate(candidate_routes):
            try:
                # Extract coordinates
                geometry = route.get('geometry', {})
                coordinates = geometry.get('coordinates', [])
                
                if not coordinates:
                    print(f"⚠️ Route {i+1} has no coordinates, skipping")
                    continue
                
                # Analyze route safety
                safety_analysis = await self._analyze_route_safety(coordinates, i)
                safety_scores.append((route, safety_analysis['score']))
                
                print(f"📍 Route {i+1}: {route.get('distance', 0):.0f}m, safety score: {safety_analysis['score']}")
                
            except Exception as e:
                print(f"❌ Safety analysis failed for route {i+1}: {e}")
                continue
        
        if not safety_scores:
            print("⚠️ No routes with valid safety analysis")
            return None
        
        # Sort by safety score (highest first)
        safety_scores.sort(key=lambda x: x[1], reverse=True)
        
        # Select the safest route that's visually different from optimal
        optimal_distance = exclude_route.get('distance', 0) if exclude_route else 0
        
        for route, safety_score in safety_scores:
            route_distance = route.get('distance', 0)
            
            # Check if route is visually different (>15% distance difference)
            if optimal_distance > 0:
                distance_diff = abs(route_distance - optimal_distance) / optimal_distance
                if distance_diff < 0.15:  # Less than 15% difference
                    print(f"⚠️ Route {route.get('route_id', 'unknown')} too similar to optimal ({distance_diff:.1%} difference)")
                    continue
            
            route['type'] = 'safest'
            route['label'] = 'Safest Route'
            route['safety_score'] = safety_score
            
            print(f"✅ Selected safe route: {route_distance:.0f}m, safety score: {safety_score}")
            return route
        
        # If no route meets the difference criteria, return the safest anyway
        safest_route, safety_score = safety_scores[0]
        safest_route['type'] = 'safest'
        safest_route['label'] = 'Balanced Route'
        safest_route['safety_score'] = safety_score
        
        print(f"✅ Selected safest route (no alternatives): {safest_route.get('distance', 0):.0f}m, safety score: {safety_score}")
        return safest_route
    
    async def _analyze_route_safety(self, coordinates: List[List[float]], route_index: int) -> Dict:
        """Analyze route safety using the risk scorer."""
        try:
            # Convert coordinates to the format expected by risk scorer
            route_coords = [(coord[1], coord[0]) for coord in coordinates]  # lat, lon format
            
            # Sample every 5th point for better coverage (was 10th)
            sample_points = route_coords[::5]
            
            if not sample_points:
                return {
                    'score': 70 - route_index * 5,
                    'nearby_crimes': 0,
                    'violent_crimes': 0,
                    'property_crimes': 0
                }
            
            # Calculate safety score for each point
            risk_scores = []
            total_crimes = 0
            violent_crimes = 0
            property_crimes = 0
            
            for lat, lon in sample_points:
                # Get risk score for this point
                risk_score = self.risk_scorer.predict_risk(lat, lon, day_of_week=0, hour=20)
                risk_scores.append(risk_score)
                
                # Get nearby crimes for statistics (increased radius from 75m to 150m)
                from shapely.geometry import Point
                point = Point(lon, lat)
                nearby_crimes = self.risk_scorer.crime_processor.get_crimes_near_point(
                    point, 
                    radius_meters=150  # Increased from 75m
                )
                
                if len(nearby_crimes) > 0:
                    total_crimes += len(nearby_crimes)
                    
                    # Count violent crimes
                    violent_types = ['Assault', 'Robbery', 'Homicide', 'Sex Offense', 'Kidnapping']
                    violent_count = len(nearby_crimes[
                        nearby_crimes['crime_type'].str.contains('|'.join(violent_types), case=False, na=False)
                    ])
                    violent_crimes += violent_count
                    
                    # Count property crimes
                    property_types = ['Theft', 'Burglary', 'Vandalism']
                    property_count = len(nearby_crimes[
                        nearby_crimes['crime_type'].str.contains('|'.join(property_types), case=False, na=False)
                    ])
                    property_crimes += property_count
            
            # Calculate base safety score from ML model
            avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0
            base_safety = max(0, min(100, 100 - avg_risk))
            
            # Apply harsh penalties for high crime counts
            import math
            crime_penalty = 0
            
            if total_crimes > 0:
                # Logarithmic penalty for total crimes (harsh for high counts)
                crime_penalty += min(50, 12 * math.log10(total_crimes + 1))
                
                # Extra harsh penalty for violent crimes
                if violent_crimes > 0:
                    crime_penalty += min(35, 18 * math.log10(violent_crimes + 1))
                
                # Penalty for property crimes
                if property_crimes > 0:
                    crime_penalty += min(25, 10 * math.log10(property_crimes + 1))
            
            # Final safety score (much lower with many crimes)
            safety_score = max(0, base_safety - crime_penalty)
            
            print(f"🔍 Route {route_index}: {len(sample_points)} points, {total_crimes} crimes")
            print(f"   📊 Base safety: {base_safety:.0f}, Crime penalty: {crime_penalty:.0f}, Final safety: {safety_score:.0f}")
            
            return {
                'score': int(safety_score),
                'nearby_crimes': total_crimes,
                'violent_crimes': violent_crimes,
                'property_crimes': property_crimes
            }
            
        except Exception as e:
            print(f"❌ Route safety analysis error: {e}")
            return {
                'score': 70 - route_index * 5,
                'nearby_crimes': 0,
                'violent_crimes': 0,
                'property_crimes': 0
            }
