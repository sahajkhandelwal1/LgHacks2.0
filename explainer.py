"""AI-powered route explanation generation."""
from typing import List, Tuple, Dict, Optional
import config


class RouteExplainer:
    """Generate human-readable explanations for route choices."""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize route explainer.
        
        Args:
            api_key: OpenAI API key (optional)
        """
        self.api_key = api_key
        self.use_openai = config.USE_OPENAI_EXPLANATIONS and api_key is not None
    
    def explain_route(self, route: Dict, route_scores: Dict) -> str:
        """
        Generate explanation for why a route was selected.
        
        Args:
            route: Selected route dictionary
            scores: Scoring information for the route
        
        Returns:
            Human-readable explanation string
        """
        if self.use_openai:
            return self._explain_with_gpt(route, route_scores)
        else:
            return self._explain_template(route, route_scores)
    
    def _explain_with_gpt(self, route: Dict, route_scores: Dict) -> str:
        """Generate explanation using OpenAI GPT."""
        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.api_key)
            
            scoring = route.get('scoring', {})
            avg_risk = scoring.get('avg_risk', 0)
            max_risk = scoring.get('max_risk', 0)
            distance = route.get('distance', 0)
            
            prompt = f"""You are an AI assistant helping explain walking route safety.
            
The AI selected this route with:
- Average risk score: {avg_risk:.1f}/100
- Maximum risk score: {max_risk:.1f}/100
- Distance: {distance:.0f} meters

Provide a brief, friendly explanation (2-3 sentences) of why this route is safer,
focusing on avoiding high-risk areas while maintaining reasonable walking time."""
            
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=150,
                temperature=0.7
            )
            
            return response.choices[0].message.content.strip()
        
        except Exception as e:
            print(f"Error generating GPT explanation: {e}")
            return self._explain_template(route, route_scores)
    
    def _explain_template(self, route: Dict, route_scores: Dict) -> str:
        """Generate explanation using template."""
        scoring = route.get('scoring', {})
        avg_risk = scoring.get('avg_risk', 0)
        max_risk = scoring.get('max_risk', 0)
        distance = route.get('distance', 0)
        
        # Categorize risk level
        if avg_risk < 20:
            risk_level = "very low"
            advice = "excellent safety standards"
        elif avg_risk < 40:
            risk_level = "low"
            advice = "good safety overall"
        elif avg_risk < 60:
            risk_level = "moderate"
            advice = "reasonably safe"
        else:
            risk_level = "high"
            advice = "some higher-risk areas"
        
        explanation = f"""This route balances safety and efficiency with an average risk score of {avg_risk:.1f}/100 ({risk_level}).
The AI analyzed historical crime data and selected a path that avoids the most dangerous areas 
(max risk: {max_risk:.1f}/100) while keeping your walk to {distance:.0f} meters.
This route prioritizes {advice} for your peace of mind."""
        
        return explanation
    
    def explain_risk_areas(self, risk_scores: List[float], 
                          route_coords: List[Tuple[float, float]]) -> List[str]:
        """
        Identify and explain high-risk areas along the route.
        
        Args:
            risk_scores: Risk scores for each segment
            route_coords: Route coordinates
        
        Returns:
            List of explanations for high-risk areas
        """
        explanations = []
        
        # Find high-risk segments (score > 60)
        high_risk_indices = [i for i, score in enumerate(risk_scores) if score > 60]
        
        if not high_risk_indices:
            return ["No high-risk areas detected along this route. Safe walk ahead!"]
        
        # Group consecutive high-risk segments
        for idx in high_risk_indices[:3]:  # Limit to first 3 high-risk areas
            risk = risk_scores[idx]
            lat, lon = route_coords[idx]
            
            explanation = f"Area near ({lat:.4f}, {lon:.4f}) has elevated risk ({risk:.1f}/100) "
            explanation += "due to historical crime patterns. The route minimizes time spent here."
            explanations.append(explanation)
        
        return explanations


def initialize_route_explainer(api_key: Optional[str] = None) -> RouteExplainer:
    """
    Initialize a RouteExplainer instance.
    
    Args:
        api_key: OpenAI API key (optional)
    
    Returns:
        RouteExplainer instance
    """
    return RouteExplainer(api_key)

