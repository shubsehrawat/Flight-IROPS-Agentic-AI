from typing import Dict, Any, List, Optional, TypedDict
from langgraph.graph import StateGraph
from datetime import datetime

# In-memory storage for impact results (in production, use a database)
_impact_results: Dict[str, Dict[str, Any]] = {}
_recommendations: Dict[str, Dict[str, Any]] = {}


class AgentState(TypedDict):
    """State for the IROPS agent workflow."""
    case_id: str
    flight_number: str
    delay_minutes: int
    impact_result: Optional[Dict[str, Any]]
    current_passenger_index: int
    total_passengers: int
    current_passenger: Optional[Dict[str, Any]]
    recommendation: Optional[Dict[str, Any]]
    whatsapp_sent: bool
    error: Optional[str]
    completed_passengers: List[str]


def store_impact_result(case_id: str, pnr_number: str, passenger_id: str, impact_data: Dict[str, Any]):
    """Store an impact result for a passenger."""
    key = f"{case_id}:{pnr_number}:{passenger_id}"
    _impact_results[key] = impact_data


def get_impact_result(case_id: str, pnr_number: str, passenger_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve an impact result for a passenger."""
    key = f"{case_id}:{pnr_number}:{passenger_id}"
    return _impact_results.get(key)


def store_recommendation(case_id: str, pnr_number: str, passenger_id: str, recommendation: Dict[str, Any]):
    """Store a recommendation for a passenger."""
    key = f"{case_id}:{pnr_number}:{passenger_id}"
    _recommendations[key] = recommendation


def get_recommendation(case_id: str, pnr_number: str, passenger_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve a recommendation for a passenger."""
    key = f"{case_id}:{pnr_number}:{passenger_id}"
    return _recommendations.get(key)


def get_all_recommendations_for_case(case_id: str) -> List[Dict[str, Any]]:
    """Get all recommendations for a case."""
    recommendations = []
    for key, value in _recommendations.items():
        if key.startswith(f"{case_id}:"):
            recommendations.append(value)
    return recommendations


def clear_case_data(case_id: str):
    """Clear all data for a case."""
    keys_to_delete = [key for key in _impact_results.keys() if key.startswith(f"{case_id}:")]
    for key in keys_to_delete:
        del _impact_results[key]
    
    keys_to_delete = [key for key in _recommendations.keys() if key.startswith(f"{case_id}:")]
    for key in keys_to_delete:
        del _recommendations[key]