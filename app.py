"""Main Streamlit application for Pharos."""
import streamlit as st
import folium
from streamlit_folium import st_folium
import pandas as pd
from typing import Tuple, Optional
import os

from config import MAPBOX_API_KEY, OPENAI_API_KEY, CRIME_DATA_PATH
from data_processor import CrimeDataProcessor, create_sample_crime_csv
from risk_model import initialize_risk_scorer
from routing import initialize_route_generator
from route_selector import initialize_route_selector
from map_visualizer import initialize_map_visualizer
from explainer import initialize_route_explainer


# Page configuration
st.set_page_config(
    page_title="Pharos - AI-Safe Walking Routes",
    page_icon="🗺️",
    layout="wide"
)

# Initialize session state
if 'initialized' not in st.session_state:
    st.session_state.initialized = False
    st.session_state.routes = None
    st.session_state.selected_route = None
    st.session_state.explanation = None


def initialize_app():
    """Initialize the application and load models."""
    if st.session_state.initialized:
        return
    
    # Create sample data if needed
    if not os.path.exists(CRIME_DATA_PATH):
        os.makedirs(os.path.dirname(CRIME_DATA_PATH), exist_ok=True)
        create_sample_crime_csv(CRIME_DATA_PATH, n_samples=200)
    
    # Initialize components with progress tracking
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    status_text.text("🔄 Loading crime data...")
    progress_bar.progress(20)
    st.session_state.crime_processor = CrimeDataProcessor(CRIME_DATA_PATH)
    
    status_text.text("🤖 Initializing risk model...")
    progress_bar.progress(40)
    st.session_state.risk_scorer = initialize_risk_scorer(CRIME_DATA_PATH)
    
    status_text.text("🗺️ Setting up routing...")
    progress_bar.progress(60)
    st.session_state.route_generator = initialize_route_generator(MAPBOX_API_KEY)
    
    status_text.text("🎯 Configuring route selector...")
    progress_bar.progress(80)
    st.session_state.route_selector = initialize_route_selector(st.session_state.risk_scorer)
    st.session_state.map_visualizer = initialize_map_visualizer(st.session_state.crime_processor)
    
    status_text.text("💬 Loading AI explainer...")
    progress_bar.progress(100)
    st.session_state.explainer = initialize_route_explainer(OPENAI_API_KEY)
    
    status_text.text("✅ Ready!")
    progress_bar.empty()
    status_text.empty()
    
    st.session_state.initialized = True


def parse_location(location_str: str) -> Optional[Tuple[float, float]]:
    """
    Parse location string to coordinates.
    
    Args:
        location_str: Location as "lat,lon" or address
    
    Returns:
        (lat, lon) tuple or None
    """
    try:
        # Try parsing as "lat,lon"
        parts = location_str.split(',')
        if len(parts) == 2:
            lat = float(parts[0].strip())
            lon = float(parts[1].strip())
            return (lat, lon)
    except:
        pass
    
    return None


def main():
    """Main application entry point."""
    # Header
    st.title("🗺️ Pharos - AI-Safe Walking Routes")
    st.markdown("Get AI-powered route recommendations that optimize safety while balancing speed.")
    
    # Initialize app
    initialize_app()
    
    # Sidebar for user inputs
    with st.sidebar:
        st.header("Route Input")
        
        st.subheader("Origin")
        origin_input = st.text_input(
            "Enter origin (lat,lon or address)",
            value="37.7749, -122.4194",
            help="Enter coordinates as 'latitude,longitude'"
        )
        
        st.subheader("Destination")
        dest_input = st.text_input(
            "Enter destination (lat,lon or address)",
            value="37.7849, -122.4094",
            help="Enter coordinates as 'latitude,longitude'"
        )
        
        st.subheader("Time Settings")
        day_of_week = st.selectbox(
            "Day of week",
            options=list(range(7)),
            format_func=lambda x: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"][x],
            index=0
        )
        
        hour = st.slider("Hour of day", 0, 23, 20)
        
        st.subheader("Advanced")
        safety_weight = st.slider("Safety vs Speed", 0.0, 1.0, 0.7, help="Higher = prioritize safety")
        
        generate_button = st.button("Generate Routes", type="primary", use_container_width=True)
    
    # Parse locations
    origin = parse_location(origin_input)
    destination = parse_location(dest_input)
    
    if not origin or not destination:
        st.warning("Please enter valid coordinates for both origin and destination.")
        st.info("💡 Example format: 37.7749, -122.4194")
        return
    
    # Generate routes
    if generate_button or st.session_state.routes is None:
        if generate_button:
            st.session_state.routes = None
            st.session_state.selected_route = None
            st.session_state.explanation = None
        
        with st.spinner("Generating routes..."):
            # Get multiple candidate routes
            routes = st.session_state.route_generator.get_multiple_routes(
                origin, destination, num_routes=3
            )
            
            if not routes:
                st.error("Failed to generate routes. Please check your inputs.")
                return
            
            st.session_state.routes = routes
            
            # Select safest route
            selected_route, route_scores = st.session_state.route_selector.select_safest_route(
                routes, day_of_week, hour
            )
            
            st.session_state.selected_route = selected_route
            st.session_state.route_scores = route_scores
            
            # Generate explanation
            if selected_route:
                st.session_state.explanation = st.session_state.explainer.explain_route(
                    selected_route, route_scores
                )
    
    # Display results
    if st.session_state.routes and st.session_state.selected_route:
        st.success("Routes generated successfully!")
        
        # Comparison metrics
        col1, col2, col3, col4 = st.columns(4)
        
        fastest = st.session_state.routes[0]
        safest = st.session_state.selected_route
        
        with col1:
            st.metric("Fastest Distance", f"{fastest.get('distance', 0):.0f} m")
        with col2:
            st.metric("Safest Distance", f"{safest.get('distance', 0):.0f} m")
        with col3:
            avg_risk = safest.get('scoring', {}).get('avg_risk', 0)
            st.metric("Avg Risk Score", f"{avg_risk:.1f}/100")
        with col4:
            max_risk = safest.get('scoring', {}).get('max_risk', 0)
            st.metric("Max Risk Score", f"{max_risk:.1f}/100")
        
        # Map visualization
        st.subheader("Route Comparison Map")
        
        map_obj = st.session_state.map_visualizer.create_route_map(
            fastest, safest, show_crimes=True
        )
        
        st_folium(map_obj, width=1200, height=600)
        
        # Route explanation
        st.subheader("Route Explanation")
        st.info(st.session_state.explanation)
        
        # Detailed scoring
        with st.expander("View Detailed Scoring"):
            scoring_df = pd.DataFrame(st.session_state.route_scores).T
            st.dataframe(scoring_df[['cost', 'avg_risk', 'max_risk']], use_container_width=True)
            
            st.markdown("**Scoring Details:**")
            st.markdown("- **Cost**: Combined metric balancing distance and risk")
            st.markdown("- **Avg Risk**: Average risk score along the route")
            st.markdown("- **Max Risk**: Highest risk score encountered")
        
        # High-risk areas
        if safest.get('scoring', {}).get('risk_scores'):
            risk_scores = safest['scoring']['risk_scores']
            high_risk = [r for r in risk_scores if r > 60]
            
            if high_risk:
                st.subheader("⚠️ High-Risk Areas")
                explanations = st.session_state.explainer.explain_risk_areas(
                    risk_scores, safest.get('coordinates', [])
                )
                for explanation in explanations:
                    st.warning(explanation)
    
    # Footer
    st.markdown("---")
    st.markdown("### About Pharos")
    st.markdown("""
    Pharos uses AI to analyze historical crime data and recommend safer walking routes.
    The system balances safety and speed to provide practical navigation suggestions.
    
    **Tech Stack**: Python, Streamlit, XGBoost, Folium, Mapbox
    """)


if __name__ == "__main__":
    main()

