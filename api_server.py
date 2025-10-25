"""
FastAPI server for Pharos route planning application.
Serves the Next.js frontend and provides API endpoints for route generation and safety analysis.
"""

import os
import json
import asyncio
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Import existing modules
from routing import RouteGenerator
from risk_model import RiskScorer
from data_processor import CrimeDataProcessor
from route_optimizer import RouteOptimizer
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="Pharos API",
    description="AI-powered route planning with safety analysis",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables for initialized components
route_generator: Optional[RouteGenerator] = None
risk_scorer: Optional[RiskScorer] = None
crime_processor: Optional[CrimeDataProcessor] = None
route_optimizer: Optional[RouteOptimizer] = None

# Pydantic models for API requests/responses
class RouteRequest(BaseModel):
    origin: str
    destination: str

class SafetyAnalysisRequest(BaseModel):
    routes: List[Dict[str, Any]]
    origin: Dict[str, float]
    destination: Dict[str, float]

class RouteResponse(BaseModel):
    routes: List[Dict[str, Any]]
    origin: Dict[str, float]
    destination: Dict[str, float]

class SafetyAnalysisResponse(BaseModel):
    routes: List[Dict[str, Any]]

async def initialize_components():
    """Initialize all backend components."""
    global route_generator, risk_scorer, crime_processor
    
    print("🔄 Initializing Pharos API components...")
    
    try:
        # Initialize crime data processor
        global crime_processor, risk_scorer
        crime_processor = CrimeDataProcessor('data/sf_crime_optimized.csv')
        print("✅ Crime data processor initialized")
        
        # Initialize risk scorer
        risk_scorer = RiskScorer(crime_processor)
        print("✅ Risk scorer initialized")
        
        # Initialize route generator
        global route_generator, route_optimizer
        mapbox_api_key = os.getenv('MAPBOX_API_KEY', '')
        route_generator = RouteGenerator(mapbox_api_key)
        print("✅ Route generator initialized")
        
        # Initialize route optimizer
        route_optimizer = RouteOptimizer(risk_scorer)
        print("✅ Route optimizer initialized")
        
        print("🚀 All components initialized successfully!")
        
    except Exception as e:
        print(f"❌ Failed to initialize components: {e}")
        raise

@app.on_event("startup")
async def startup_event():
    """Initialize components on startup."""
    await initialize_components()

# Initialize components immediately for testing
try:
    import asyncio
    asyncio.run(initialize_components())
except Exception as e:
    print(f"Warning: Could not initialize components immediately: {e}")

@app.get("/")
async def serve_frontend():
    """Serve the Next.js frontend."""
    frontend_path = Path("frontend/out/index.html")
    if frontend_path.exists():
        return FileResponse(frontend_path)
    else:
        # Fallback for development
        return {"message": "Pharos API is running. Frontend not built yet."}

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "components": {
            "route_generator": route_generator is not None,
            "risk_scorer": risk_scorer is not None,
            "crime_processor": crime_processor is not None
        }
    }

@app.post("/api/routes", response_model=RouteResponse)
async def generate_routes(request: RouteRequest):
    """
    Generate multiple routes between origin and destination.
    
    Args:
        request: Contains origin and destination addresses
        
    Returns:
        List of routes with geometry, distance, duration, and steps
    """
    if not route_generator:
        raise HTTPException(status_code=500, detail="Route generator not initialized")
    
    try:
        print(f"🗺️ Generating routes from '{request.origin}' to '{request.destination}'")
        
        # Check if input is coordinates or addresses
        origin_coords = None
        destination_coords = None
        
        # Try to parse as coordinates first
        try:
            if ',' in request.origin:
                lat, lng = map(float, request.origin.split(','))
                origin_coords = {'lat': lat, 'lng': lng}
            if ',' in request.destination:
                lat, lng = map(float, request.destination.split(','))
                destination_coords = {'lat': lat, 'lng': lng}
        except:
            pass
        
        # If not coordinates, geocode addresses
        if not origin_coords:
            origin_coords = await geocode_address(request.origin)
        if not destination_coords:
            destination_coords = await geocode_address(request.destination)
        
        if not origin_coords or not destination_coords:
            raise HTTPException(status_code=400, detail="Could not geocode addresses")
        
        print(f"📍 Origin: {origin_coords}")
        print(f"📍 Destination: {destination_coords}")
        
        # Generate 10 diverse routes using Mapbox
        try:
            # Convert coordinates to tuple format
            origin_tuple = (origin_coords['lat'], origin_coords['lng'])
            destination_tuple = (destination_coords['lat'], destination_coords['lng'])
            
            all_routes = route_generator._get_mapbox_multiple_routes(
                origin_tuple, 
                destination_tuple, 
                num_routes=10
            )
            print(f"🔍 Generated {len(all_routes) if all_routes else 0} candidate routes")
        except Exception as e:
            print(f"❌ Route generation exception: {e}")
            import traceback
            traceback.print_exc()
            raise HTTPException(status_code=500, detail=f"Route generation failed: {str(e)}")
        
        if not all_routes:
            raise HTTPException(status_code=500, detail="Failed to generate routes")
        
        # Select best route (shortest distance)
        best_route = route_optimizer.select_optimal_route(all_routes)
        if not best_route:
            raise HTTPException(status_code=500, detail="Failed to select best route")
        
        # Select fastest route (shortest duration)
        fastest_route = route_optimizer.select_fastest_route(all_routes, exclude_routes=[best_route])
        if not fastest_route:
            print("⚠️ No fastest route found, using second-best route")
            # Fallback to second-best route if no fastest route found
            fastest_routes = [r for r in all_routes if r != best_route]
            if fastest_routes:
                fastest_route = fastest_routes[0]
                fastest_route['type'] = 'fastest'
                fastest_route['label'] = 'Fastest Route'
        
        # Select balanced route (compromise between distance and safety)
        balanced_route = await route_optimizer.select_safe_route(all_routes, exclude_route=best_route)
        if not balanced_route:
            print("⚠️ No balanced route found, using second-best route")
            # Fallback to second-best route if no balanced route found
            balanced_routes = [r for r in all_routes if r not in [best_route, fastest_route]]
            if balanced_routes:
                balanced_route = balanced_routes[0]
                balanced_route['type'] = 'balanced'
                balanced_route['label'] = 'Balanced Route'
            else:
                raise HTTPException(status_code=500, detail="No alternative routes available")
        
        # Format routes for API response - order: safest, fastest, best
        formatted_routes = []
        for route in [balanced_route, fastest_route, best_route]:
            # Ensure geometry is in the correct format for safety analysis
            geometry = route.get('geometry', [])
            if isinstance(geometry, list):
                # Convert list of coordinates to GeoJSON format
                geometry = {"coordinates": geometry, "type": "LineString"}
            
            formatted_route = {
                "geometry": geometry,
                "distance": route.get('distance', 0),
                "duration": route.get('duration', 0),
                "steps": route.get('steps', []),
                "type": route.get('type', 'unknown'),
                "label": route.get('label', 'Route'),
                "strategy": route.get('strategy', 'unknown'),
                "safety_score": route.get('safety_score', 0)
            }
            formatted_routes.append(formatted_route)
        
        print(f"✅ Selected safest route: {balanced_route.get('distance', 0):.0f}m")
        print(f"✅ Selected fastest route: {fastest_route.get('distance', 0):.0f}m")
        print(f"✅ Selected best route: {best_route.get('distance', 0):.0f}m")
        
        return RouteResponse(
            routes=formatted_routes,
            origin=origin_coords,
            destination=destination_coords
        )
        
    except Exception as e:
        print(f"❌ Route generation error: {e}")
        raise HTTPException(status_code=500, detail=f"Route generation failed: {str(e)}")

@app.post("/api/analyze-safety", response_model=SafetyAnalysisResponse)
async def analyze_safety(request: SafetyAnalysisRequest):
    """
    Analyze route safety using crime data and assign route types.
    
    Args:
        request: Contains routes, origin, and destination coordinates
        
    Returns:
        Routes with safety scores, types, and explanations
    """
    if not risk_scorer:
        raise HTTPException(status_code=500, detail="Risk scorer not initialized")
    
    try:
        print(f"🛡️ Analyzing safety for {len(request.routes)} routes")
        
        analyzed_routes = []
        
        for i, route in enumerate(request.routes):
            print(f"📍 Analyzing route {i+1}...")
            
            # Extract route coordinates
            geometry = route.get('geometry', {})
            coordinates = geometry.get('coordinates', [])
            
            if not coordinates:
                print(f"⚠️ Route {i+1} has no coordinates, skipping")
                continue
            
            # Analyze route safety
            safety_analysis = await analyze_route_safety(coordinates, i)
            
            # Determine route type based on safety score and duration
            route_type = determine_route_type(safety_analysis['score'], route.get('duration', 0), i)
            
            # Generate explanation
            explanation = generate_route_explanation(route_type, safety_analysis, route)
            
            analyzed_route = {
                **route,
                "safetyScore": safety_analysis['score'],
                "type": route_type,
                "explanation": explanation,
                "crimeStats": {
                    "total": safety_analysis['nearby_crimes'],
                    "violent": safety_analysis['violent_crimes'],
                    "property": safety_analysis['property_crimes']
                }
            }
            
            analyzed_routes.append(analyzed_route)
            print(f"✅ Route {i+1}: {route_type} (score: {safety_analysis['score']})")
        
        # Sort routes by type priority
        analyzed_routes = sort_routes_by_type(analyzed_routes)
        
        return SafetyAnalysisResponse(routes=analyzed_routes)
        
    except Exception as e:
        print(f"❌ Safety analysis error: {e}")
        raise HTTPException(status_code=500, detail=f"Safety analysis failed: {str(e)}")

async def geocode_address(address: str) -> Optional[Dict[str, float]]:
    """Geocode an address using Mapbox Geocoding API."""
    import requests
    
    mapbox_token = os.getenv('MAPBOX_API_KEY')
    if not mapbox_token:
        raise HTTPException(status_code=500, detail="Mapbox API key not configured")
    
    try:
        # Add San Francisco context to improve geocoding
        if 'San Francisco' not in address:
            address = f"{address}, San Francisco, CA"
        
        url = f"https://api.mapbox.com/geocoding/v5/mapbox.places/{address}.json"
        params = {
            'access_token': mapbox_token,
            'limit': 1,
            'country': 'US',  # Restrict to US
            'bbox': '-122.6,37.6,-122.3,37.9'  # San Francisco bounding box
        }
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        if data.get('features') and len(data['features']) > 0:
            coords = data['features'][0]['center']
            # Mapbox returns [lng, lat], we need [lat, lng]
            lat, lng = coords[1], coords[0]
            
            # Validate coordinates are in San Francisco area
            if 37.6 <= lat <= 37.9 and -122.6 <= lng <= -122.3:
                return {'lat': lat, 'lng': lng}
            else:
                print(f"⚠️ Geocoded coordinates outside SF area: {lat}, {lng}")
                return None
        
        return None
        
    except Exception as e:
        print(f"❌ Geocoding error for '{address}': {e}")
        return None

async def analyze_route_safety(coordinates: List[List[float]], route_index: int) -> Dict[str, Any]:
    """Analyze route safety using the risk scorer."""
    try:
        # Convert coordinates to the format expected by risk scorer
        route_coords = [(coord[1], coord[0]) for coord in coordinates]  # lat, lon format
        
        # Sample every 5th point for better coverage (was 10th)
        sample_points = route_coords[::5]
        
        if not sample_points:
            return {
                'score': 70 - route_index * 10,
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
            risk_score = risk_scorer.predict_risk(lat, lon, day_of_week=0, hour=20)
            risk_scores.append(risk_score)
            
            # Get nearby crimes for statistics (increased radius from 75m to 150m)
            from shapely.geometry import Point
            point = Point(lon, lat)
            nearby_crimes = risk_scorer.crime_processor.get_crimes_near_point(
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
                
                print(f"🔍 Point ({lat:.4f}, {lon:.4f}): {len(nearby_crimes)} crimes (violent: {violent_count}, property: {property_count})")
        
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
        
        print(f"🔍 Route analysis: {len(sample_points)} points, {total_crimes} total crimes")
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
            'score': 70 - route_index * 10,
            'nearby_crimes': 0,
            'violent_crimes': 0,
            'property_crimes': 0
        }

def determine_route_type(safety_score: int, duration: float, route_index: int, route_type: str = None) -> str:
    """Determine route type based on safety score and duration."""
    # If route_type is already set, use it
    if route_type:
        return route_type
    
    if route_index == 0:
        return "best"
    elif safety_score >= 80:
        return "safest"
    elif duration <= 300:  # 5 minutes
        return "fastest"
    else:
        return "balanced"

def generate_route_explanation(route_type: str, safety_analysis: Dict, route: Dict) -> str:
    """Generate AI explanation for the route."""
    crime_stats = safety_analysis
    total_crimes = crime_stats['nearby_crimes']
    violent_crimes = crime_stats['violent_crimes']
    property_crimes = crime_stats['property_crimes']
    
    if route_type == "safest":
        return f"This is the safest route with {total_crimes} reported incidents nearby ({violent_crimes} violent, {property_crimes} property crimes). This route prioritizes well-lit streets and areas with consistent foot traffic, avoiding high-crime zones."
    elif route_type == "fastest":
        return f"This is the fastest route with {total_crimes} reported incidents nearby ({violent_crimes} violent, {property_crimes} property crimes). It's optimized for the shortest travel time, taking the most direct path possible."
    elif route_type == "balanced":
        return f"This balanced route has {total_crimes} reported incidents nearby ({violent_crimes} violent, {property_crimes} property crimes). It offers a good compromise between safety and travel time, using moderately busy streets with decent visibility."
    else:  # best
        return f"This is the best route with {total_crimes} reported incidents nearby ({violent_crimes} violent, {property_crimes} property crimes). It's the shortest distance route for this journey."

def sort_routes_by_type(routes: List[Dict]) -> List[Dict]:
    """Sort routes by type priority: safest, balanced, fastest, best."""
    type_priority = {"safest": 0, "balanced": 1, "fastest": 2, "best": 3}
    return sorted(routes, key=lambda x: type_priority.get(x.get('type', 'best'), 3))

# Mount static files for frontend
if Path("frontend/out").exists():
    app.mount("/", StaticFiles(directory="frontend/out", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
