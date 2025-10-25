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
from dual_route_selector import DualRouteSelector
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
    
    status_text.text("🗺️ Setting up dual route system...")
    progress_bar.progress(60)
    st.session_state.dual_route_selector = DualRouteSelector(
        risk_scorer=st.session_state.risk_scorer,
        google_api_key=os.getenv('GOOGLE_MAPS_API_KEY', ''),
        mapbox_api_key=MAPBOX_API_KEY
    )
    
    status_text.text("🎯 Configuring map visualizer...")
    progress_bar.progress(80)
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
            placeholder="37.7749, -122.4194",
            help="Enter coordinates as 'latitude,longitude'"
        )
        
        st.subheader("Destination")
        dest_input = st.text_input(
            "Enter destination (lat,lon or address)",
            placeholder="37.7849, -122.4094",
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
        
        col1, col2 = st.columns([3, 1])
        with col1:
            generate_button = st.button("Generate Routes", type="primary", use_container_width=True)
        with col2:
            clear_cache_button = st.button("🗑️ Clear Cache", help="Clear all cached data and start fresh")
    
    # Parse locations
    origin = parse_location(origin_input)
    destination = parse_location(dest_input)
    
    if not origin or not destination:
        st.warning("Please enter valid coordinates for both origin and destination.")
        st.info("💡 Example format: 37.7749, -122.4194")
        return
    
    # Clear cache if requested
    if clear_cache_button:
        st.session_state.routes = None
        st.session_state.standard_route = None
        st.session_state.safety_route = None
        st.session_state.selected_route = None
        st.session_state.explanation = None
        st.session_state.debug_info = None
        st.success("🗑️ Cache cleared! All data reset.")
        st.rerun()
    
    # Generate routes
    if generate_button or st.session_state.routes is None:
        if generate_button:
            st.session_state.routes = None
            st.session_state.fastest_route = None
            st.session_state.safest_route = None
            st.session_state.selected_route = None
            st.session_state.explanation = None
            st.session_state.debug_info = None
        
        with st.spinner("Generating dual routes (Google Maps + Mapbox AI)..."):
            # Get dual routes with complete separation
            standard_route, safety_route = st.session_state.dual_route_selector.get_dual_routes(
                origin, destination, safety_weight, day_of_week, hour
            )
            
            if not standard_route and not safety_route:
                st.error("Failed to generate any routes. Please check your inputs and API keys.")
                return
            elif not standard_route:
                st.warning("Google Maps route failed. Using Mapbox safety route only.")
            elif not safety_route:
                st.warning("Mapbox safety route failed. Using Google Maps standard route only.")
            
            # Store routes with clear separation
            st.session_state.standard_route = standard_route
            st.session_state.safety_route = safety_route
            
            # Get route comparison
            route_comparison = st.session_state.dual_route_selector.get_route_comparison(
                standard_route, safety_route
            )
            st.session_state.route_comparison = route_comparison
            
            # DEBUG: Print route details
            print(f"🔍 DEBUG: Safety weight used: {safety_weight}")
            print(f"🔍 DEBUG: Standard route distance: {standard_route.get('distance', 0):.0f}m" if standard_route else "🔍 DEBUG: Standard route distance: None")
            print(f"🔍 DEBUG: Safety route distance: {safety_route.get('distance', 0):.0f}m" if safety_route else "🔍 DEBUG: Safety route distance: None")
            print(f"🔍 DEBUG: Are routes the same object? {standard_route is safety_route}")
            print(f"🔍 DEBUG: Standard route ID: {standard_route.get('route_id', 'unknown')}" if standard_route else "🔍 DEBUG: Standard route ID: None")
            print(f"🔍 DEBUG: Safety route ID: {safety_route.get('route_id', 'unknown')}" if safety_route else "🔍 DEBUG: Safety route ID: None")
            
            # Verify routes are completely different (only if both exist)
            if standard_route and safety_route:
                distance_diff = abs(standard_route.get('distance', 0) - safety_route.get('distance', 0))
                if distance_diff < 100:
                    print(f"⚠️ WARNING: Routes are too similar! Distance difference: {distance_diff:.0f}m")
                else:
                    print(f"✅ Routes are properly separated! Distance difference: {distance_diff:.0f}m")
            else:
                print(f"⚠️ Cannot compare routes - one or both are None")
            
            # Generate explanation
            if safety_route:
                st.session_state.explanation = st.session_state.explainer.explain_route(
                    safety_route, {}
                )
            
            # Debug information
            st.session_state.debug_info = {
                'total_routes': 2,  # Dual route system
                'standard_route': standard_route is not None,
                'safety_route': safety_route is not None,
                'standard_source': standard_route.get('source', 'unknown') if standard_route else 'none',
                'safety_source': safety_route.get('source', 'unknown') if safety_route else 'none',
                'standard_distance': standard_route.get('distance', 0) if standard_route else 0,
                'safety_distance': safety_route.get('distance', 0) if safety_route else 0
            }
    
    # Debug information
    if hasattr(st.session_state, 'debug_info'):
        with st.expander("🔍 Debug Information"):
            debug = st.session_state.debug_info
            st.write(f"Total routes: {debug.get('total_routes', 0)}")
            st.write(f"Standard route found: {debug.get('standard_route', False)}")
            st.write(f"Safety route found: {debug.get('safety_route', False)}")
            st.write(f"Standard source: {debug.get('standard_source', 'unknown')}")
            st.write(f"Safety source: {debug.get('safety_source', 'unknown')}")
            st.write(f"Standard distance: {debug.get('standard_distance', 0):.0f}m")
            st.write(f"Safety distance: {debug.get('safety_distance', 0):.0f}m")
    
    # Display results
    has_standard = hasattr(st.session_state, 'standard_route') and st.session_state.standard_route
    has_safety = hasattr(st.session_state, 'safety_route') and st.session_state.safety_route
    
    if has_standard or has_safety:
        if has_standard and has_safety:
            st.success("Dual routes generated successfully!")
        elif has_standard:
            st.success("Google Maps standard route generated!")
        elif has_safety:
            st.success("Mapbox AI safety route generated!")
        
        # Comparison metrics
        if has_standard and has_safety:
            col1, col2, col3, col4 = st.columns(4)
            
            standard = st.session_state.standard_route
            safety = st.session_state.safety_route
            
            with col1:
                st.metric("🗺️ Google Maps Standard", f"{standard.get('distance', 0):.0f} m")
                st.caption(f"Duration: {standard.get('duration', 0):.0f}s")
            with col2:
                if has_safety:
                    safety = st.session_state.safety_route
                    st.metric("🛡️ Mapbox AI Safety", f"{safety.get('distance', 0):.0f} m")
                    st.caption(f"Duration: {safety.get('duration', 0):.0f}s")
                else:
                    st.metric("🛡️ Mapbox AI Safety", "N/A")
                    st.caption("Route not available")
            with col3:
                if has_safety:
                    safety = st.session_state.safety_route
                    avg_risk = safety.get('scoring', {}).get('avg_risk', 0)
                    st.metric("⚠️ Avg Risk Score", f"{avg_risk:.1f}/100")
                else:
                    st.metric("⚠️ Avg Risk Score", "N/A")
            with col4:
                if has_safety:
                    safety = st.session_state.safety_route
                    max_risk = safety.get('scoring', {}).get('max_risk', 0)
                    st.metric("🚨 Max Risk Score", f"{max_risk:.1f}/100")
                else:
                    st.metric("🚨 Max Risk Score", "N/A")
        elif has_standard:
            col1, col2 = st.columns(2)
            standard = st.session_state.standard_route
            
            with col1:
                st.metric("🗺️ Google Maps Standard", f"{standard.get('distance', 0):.0f} m")
                st.caption(f"Duration: {standard.get('duration', 0):.0f}s")
            with col2:
                st.info("🛡️ Mapbox AI Safety route not available")
        elif has_safety:
            col1, col2 = st.columns(2)
            safety = st.session_state.safety_route
            
            with col1:
                st.info("🗺️ Google Maps Standard route not available")
            with col2:
                st.metric("🛡️ Mapbox AI Safety", f"{safety.get('distance', 0):.0f} m")
                st.caption(f"Duration: {safety.get('duration', 0):.0f}s")
        
        # Route information
        st.subheader("Route Details")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 🗺️ Google Maps Standard Route")
            if has_standard:
                standard = st.session_state.standard_route
                st.info(f"""
                **Distance**: {standard.get('distance', 0):.0f}m  
                **Duration**: {standard.get('duration', 0):.0f}s  
                **Source**: {standard.get('source', 'unknown')}  
                **Strategy**: {standard.get('strategy', 'unknown')}  
                **Points**: {len(standard.get('coordinates', []))}
                """)
            else:
                st.warning("Google Maps standard route not available")
        
        with col2:
            st.markdown("### 🛡️ Mapbox AI Safety Route")
            if has_safety:
                safety = st.session_state.safety_route
                st.success(f"""
                **Distance**: {safety.get('distance', 0):.0f}m  
                **Duration**: {safety.get('duration', 0):.0f}s  
                **Source**: {safety.get('source', 'unknown')}  
                **Strategy**: {safety.get('strategy', 'unknown')}  
                **Points**: {len(safety.get('coordinates', []))}  
                **Avg Risk**: {safety.get('scoring', {}).get('avg_risk', 0):.1f}/100
                """)
            else:
                st.warning("Mapbox AI safety route not available")
        
        # Map visualization
        st.subheader("Route Comparison Map")
        st.info("Both routes are displayed on the map below - Google Maps (standard) and Mapbox (AI safety)")
        
        # Debug route information
        with st.expander("🔍 Route Debug Information"):
            st.write(f"**Coordinates Used:**")
            st.write(f"- Origin: {origin}")
            st.write(f"- Destination: {destination}")
            st.write(f"- Safety Weight: {safety_weight}")
            
            st.write(f"**Google Maps Standard Route (should be GRAY):**")
            st.write(f"- Distance: {standard.get('distance', 0):.0f}m")
            st.write(f"- Points: {len(standard.get('coordinates', []))}")
            st.write(f"- Strategy: {standard.get('strategy', 'unknown')}")
            st.write(f"- Source: {standard.get('source', 'unknown')}")
            st.write(f"- Route Type: {standard.get('route_type', 'unknown')}")
            st.write(f"- Route ID: {standard.get('route_id', 'unknown')}")
            
            st.write(f"**Mapbox AI Safety Route (should be GREEN):**")
            if has_safety:
                safety = st.session_state.safety_route
                st.write(f"- Distance: {safety.get('distance', 0):.0f}m")
                st.write(f"- Points: {len(safety.get('coordinates', []))}")
                st.write(f"- Strategy: {safety.get('strategy', 'unknown')}")
                st.write(f"- Source: {safety.get('source', 'unknown')}")
                st.write(f"- Route Type: {safety.get('route_type', 'unknown')}")
                st.write(f"- Route ID: {safety.get('route_id', 'unknown')}")
            else:
                st.write("- Distance: N/A (route not available)")
                st.write("- Points: N/A")
                st.write("- Strategy: N/A")
                st.write("- Source: N/A")
                st.write("- Route Type: N/A")
                st.write("- Route ID: N/A")
            
            # Check if routes are the same (only if both exist)
            if has_standard and has_safety:
                standard = st.session_state.standard_route
                safety = st.session_state.safety_route
                if standard.get('distance', 0) == safety.get('distance', 0):
                    st.error("⚠️ WARNING: Routes have the same distance! This should not happen.")
                else:
                    st.success(f"✅ Routes are different! Difference: {abs(standard.get('distance', 0) - safety.get('distance', 0)):.0f}m")
            else:
                st.warning("⚠️ Cannot compare routes - one or both are not available")
            
            # Show route comparison
            if hasattr(st.session_state, 'route_comparison') and st.session_state.route_comparison:
                comparison = st.session_state.route_comparison
                st.write(f"**Route Comparison:**")
                st.write(f"- Distance difference: {comparison.get('differences', {}).get('distance_diff', 0):.0f}m")
                st.write(f"- Distance ratio: {comparison.get('differences', {}).get('distance_ratio', 1):.2f}x")
        
        # Create map with available routes
        if has_standard and has_safety:
            map_obj = st.session_state.map_visualizer.create_route_map(
                st.session_state.standard_route, st.session_state.safety_route, show_crimes=True
            )
        elif has_standard:
            map_obj = st.session_state.map_visualizer.create_route_map(
                st.session_state.standard_route, None, show_crimes=True
            )
        elif has_safety:
            map_obj = st.session_state.map_visualizer.create_route_map(
                None, st.session_state.safety_route, show_crimes=True
            )
        else:
            st.error("No routes available for map visualization")
            return
        
        st_folium(map_obj, width=1200, height=600)
        
        # Route explanation
        st.subheader("Route Explanation")
        if hasattr(st.session_state, 'explanation') and st.session_state.explanation:
            st.info(st.session_state.explanation)
        else:
            st.info("AI explanation not available for dual route system.")
        
        # Detailed scoring
        with st.expander("View Detailed Scoring"):
            if hasattr(st.session_state, 'route_scores') and st.session_state.route_scores:
                scoring_df = pd.DataFrame(st.session_state.route_scores).T
                st.dataframe(scoring_df[['cost', 'avg_risk', 'max_risk']], use_container_width=True)
                
                st.markdown("**Scoring Details:**")
                st.markdown("- **Cost**: Combined metric balancing distance and risk")
                st.markdown("- **Avg Risk**: Average risk score along the route")
                st.markdown("- **Max Risk**: Highest risk score encountered")
            else:
                st.info("Detailed scoring not available for dual route system.")
        
        # High-risk areas
        if has_safety:
            safety = st.session_state.safety_route
            if safety.get('scoring', {}).get('risk_scores'):
                risk_scores = safety['scoring']['risk_scores']
                high_risk = [r for r in risk_scores if r > 60]
                
                if high_risk:
                    st.subheader("⚠️ High-Risk Areas")
                    explanations = st.session_state.explainer.explain_risk_areas(
                        risk_scores, safety.get('coordinates', [])
                    )
                    for explanation in explanations:
                        st.warning(explanation)
    else:
        # Show fallback if dual routes failed
        if hasattr(st.session_state, 'standard_route') and st.session_state.standard_route:
            st.warning("Google Maps route generated but Mapbox safety route failed. Please check API keys.")
        elif hasattr(st.session_state, 'safety_route') and st.session_state.safety_route:
            st.warning("Mapbox safety route generated but Google Maps route failed. Please check API keys.")
        else:
            st.info("Click 'Generate Routes' to get started with dual route system!")
            st.info("🗺️ Google Maps: Standard routes (what everyone uses)")
            st.info("🛡️ Mapbox: AI-powered safety routes (completely different paths)")
    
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

