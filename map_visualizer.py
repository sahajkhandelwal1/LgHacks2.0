"""Map visualization using folium."""
import folium
from folium import plugins
from typing import List, Tuple, Dict, Optional
import numpy as np
import pandas as pd
from data_processor import CrimeDataProcessor


class MapVisualizer:
    """Create interactive maps showing routes and crime data."""
    
    def __init__(self, crime_processor: CrimeDataProcessor):
        """
        Initialize map visualizer.
        
        Args:
            crime_processor: CrimeDataProcessor instance
        """
        self.crime_processor = crime_processor
    
    def create_route_map(self, fastest_route: Dict, safest_route: Dict,
                        show_crimes: bool = True) -> folium.Map:
        """
        Create a map showing fastest and safest routes.
        
        Args:
            fastest_route: Route dictionary for fastest route
            safest_route: Route dictionary for safest route
            show_crimes: Whether to overlay crime points
        
        Returns:
            folium.Map instance
        """
        # Determine map center and bounds
        fastest_coords = fastest_route.get('coordinates', []) if fastest_route else []
        safest_coords = safest_route.get('coordinates', []) if safest_route else []
        all_coords = fastest_coords + safest_coords
        
        if not all_coords:
            # Default to SF downtown
            center = (37.77, -122.41)
        else:
            lats = [c[0] for c in all_coords]
            lons = [c[1] for c in all_coords]
            center = (np.mean(lats), np.mean(lons))
        
        # Create map
        m = folium.Map(
            location=center,
            zoom_start=14,
            tiles='OpenStreetMap'
        )
        
        # Add fastest route (gray)
        if fastest_route:
            fastest_coords = fastest_route.get('coordinates', [])
            if fastest_coords:
                folium.PolyLine(
                    fastest_coords,
                    color='gray',
                    weight=5,
                    opacity=0.7,
                    popup='Fastest Route'
                ).add_to(m)
        
        # Add safest route (green)
        if safest_route:
            safest_coords = safest_route.get('coordinates', [])
            if safest_coords:
                folium.PolyLine(
                    safest_coords,
                    color='green',
                    weight=5,
                    opacity=0.7,
                    popup='AI-Safe Route'
                ).add_to(m)
        
        # Add origin and destination markers
        if fastest_route and fastest_route.get('coordinates'):
            fastest_coords = fastest_route.get('coordinates', [])
            if fastest_coords:
                folium.Marker(
                    fastest_coords[0],
                    popup='Origin',
                    icon=folium.Icon(color='blue', icon='home')
                ).add_to(m)
                
                folium.Marker(
                    fastest_coords[-1],
                    popup='Destination',
                    icon=folium.Icon(color='red', icon='flag')
                ).add_to(m)
        elif safest_route and safest_route.get('coordinates'):
            safest_coords = safest_route.get('coordinates', [])
            if safest_coords:
                folium.Marker(
                    safest_coords[0],
                    popup='Origin',
                    icon=folium.Icon(color='blue', icon='home')
                ).add_to(m)
                
                folium.Marker(
                    safest_coords[-1],
                    popup='Destination',
                    icon=folium.Icon(color='red', icon='flag')
                ).add_to(m)
        
        # Add crime points if requested
        if show_crimes and self.crime_processor.crime_gdf is not None:
            self._add_crime_points(m, all_coords)
        
        # Add legend
        self._add_legend(m)
        
        return m
    
    def _add_crime_points(self, m: folium.Map, route_coords: List[Tuple[float, float]]):
        """Add crime points to the map."""
        if not route_coords:
            return
        
        # Get crimes near the routes
        nearby_crimes = self.crime_processor.get_crimes_near_route(route_coords, radius_meters=100)
        
        # Create marker cluster for performance
        marker_cluster = plugins.MarkerCluster()
        
        for idx, crime in nearby_crimes.iterrows():
            lat = crime['lat']
            lon = crime['lon']
            crime_type = crime.get('crime_type', 'unknown')
            
            # Color code by crime type
            colors = {
                'assault': 'darkred',
                'burglary': 'orange',
                'theft': 'lightred',
                'vandalism': 'beige',
                'other': 'gray'
            }
            # Handle NaN or None values
            if pd.isna(crime_type) or crime_type is None:
                color = 'gray'
            else:
                color = colors.get(str(crime_type).lower(), 'gray')
            
            folium.CircleMarker(
                location=(lat, lon),
                radius=3,
                popup=f'{crime_type}',
                color=color,
                fill=True,
                fillOpacity=0.6
            ).add_to(marker_cluster)
        
        marker_cluster.add_to(m)
    
    def _add_legend(self, m: folium.Map):
        """Add legend to the map."""
        legend_html = '''
        <div style="position: fixed; 
                    bottom: 50px; left: 50px; width: 200px; height: 150px; 
                    background-color: white; border:2px solid grey; z-index:9999; 
                    font-size:14px; padding: 10px">
        <h4>Route Legend</h4>
        <p><i class="fa fa-square" style="color:gray"></i> Fastest Route</p>
        <p><i class="fa fa-square" style="color:green"></i> AI-Safe Route</p>
        <p><i class="fa fa-circle" style="color:red"></i> Crime Points</p>
        </div>
        '''
        m.get_root().html.add_child(folium.Element(legend_html))
    
    def create_risk_heatmap(self, route_coords: List[Tuple[float, float]], 
                           risk_scores: List[float]) -> folium.Map:
        """
        Create a heatmap showing risk along a route.
        
        Args:
            route_coords: Route coordinates
            risk_scores: Risk scores for each coordinate
        
        Returns:
            folium.Map instance
        """
        if not route_coords:
            return folium.Map(location=(37.77, -122.41), zoom_start=14)
        
        # Create map
        center = (np.mean([c[0] for c in route_coords]), np.mean([c[1] for c in route_coords]))
        m = folium.Map(location=center, zoom_start=14)
        
        # Add route with color-coded segments based on risk
        for i in range(len(route_coords) - 1):
            coord_pair = [route_coords[i], route_coords[i+1]]
            risk = risk_scores[i] if i < len(risk_scores) else 0
            
            # Color based on risk: green (low) to red (high)
            color = self._risk_to_color(risk)
            
            folium.PolyLine(
                coord_pair,
                color=color,
                weight=4,
                opacity=0.7
            ).add_to(m)
        
        return m
    
    def _risk_to_color(self, risk: float) -> str:
        """Convert risk score to color."""
        if risk < 20:
            return 'green'
        elif risk < 40:
            return 'yellow'
        elif risk < 60:
            return 'orange'
        else:
            return 'red'


def initialize_map_visualizer(crime_processor: CrimeDataProcessor) -> MapVisualizer:
    """
    Initialize a MapVisualizer instance.
    
    Args:
        crime_processor: CrimeDataProcessor instance
    
    Returns:
        MapVisualizer instance
    """
    return MapVisualizer(crime_processor)

