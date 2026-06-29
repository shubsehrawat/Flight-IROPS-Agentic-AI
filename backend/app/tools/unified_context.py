from logging import getLogger
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta, timezone
from langchain_core.tools import tool

from app.utils.data_service import data_service

logger = getLogger(__name__)


def _parse_iso_utc(dt_str: str) -> Optional[datetime]:
    """Parse an ISO-8601 datetime string into a timezone-aware UTC datetime."""
    if not dt_str:
        return None
    try:
        cleaned = dt_str.replace("Z", "+00:00")
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        return dt
    except Exception as e:
        logger.error(f"Failed to parse datetime '{dt_str}': {e}")
        return None


def _iso_utc(dt: datetime) -> str:
    """Format datetime as ISO-8601 with UTC offset."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")


def _safe_get(d: Dict[str, Any], path: List[str], default=None):
    """Safely traverse nested dict using a list of keys."""
    cur = d
    for key in path:
        if not isinstance(cur, dict):
            return default
        cur = cur.get(key)
        if cur is None:
            return default
    return cur


def _compute_new_arrival_time(impact: Dict[str, Any]) -> Optional[str]:
    """
    Compute an approximate new arrival time of the inbound disrupted flight.
    
    We use:
      new_arrival_time = next_flight_std - available_connection_time (in minutes)
    
    If available_connection_time is negative, that means the arrival time is AFTER the
    onward STD, so:
      new_arrival_time = next_flight_std + abs(available_connection_time)
    """
    std_str = _safe_get(impact, ["next_flight_data", "std"])
    available_conn = impact.get("available_connection_time")
    
    if std_str is None or available_conn is None:
        return None
    
    std_dt = _parse_iso_utc(std_str)
    if std_dt is None:
        return None
    
    try:
        minutes = float(available_conn)
    except Exception:
        logger.error(f"Could not convert available_connection_time '{available_conn}' to float")
        return None
    
    if minutes >= 0:
        new_arrival = std_dt - timedelta(minutes=minutes)
    else:
        new_arrival = std_dt + timedelta(minutes=abs(minutes))
    
    return _iso_utc(new_arrival)


def _compute_waiting_minutes(new_arrival_iso: str, flight_std_str: str) -> Optional[float]:
    """Compute waiting time in minutes between new_arrival_time and a candidate flight's STD."""
    if not new_arrival_iso or not flight_std_str:
        return None
    arr_dt = _parse_iso_utc(new_arrival_iso)
    dep_dt = _parse_iso_utc(flight_std_str)
    if arr_dt is None or dep_dt is None:
        return None
    delta = dep_dt - arr_dt
    return delta.total_seconds() / 60.0


@tool
def UnifiedReaccomContextTool(case_id: str, pnr_number: str, passenger_id: str) -> Dict[str, Any]:
    """
    Unified tool for Reaccommodation Agent.
    
    Given a specific case_id, pnr_number, and passenger_id, this tool:
      1) Fetches the passenger impact record from in-memory storage.
      2) Computes an approximate new_arrival_time for the inbound disrupted flight.
      3) Fetches all candidate onward flights for the impacted route.
      4) For each candidate flight, fetches seatmap data.
      5) Fetches lounges and transit hotels at the connection airport.
      6) Computes waiting time (in minutes) from new_arrival_time to each candidate flight.
    
    It returns a single JSON structure for the LLM to reason over.
    The LLM should NOT call any other availability/seatmap/lounge/hotel tools;
    it should use only this payload for decision-making.
    
    Args:
        case_id: Unique identifier for this disruption case
        pnr_number: Passenger Name Record number
        passenger_id: Unique passenger identifier
        
    Returns:
        Dictionary containing all context needed for reaccommodation
    """
    logger.info(
        f"[UnifiedReaccomContextTool] Processing case={case_id}, pnr={pnr_number}, pax={passenger_id}"
    )
    
    result: Dict[str, Any] = {
        "case_id": case_id,
        "pnr_number": pnr_number,
        "passenger_id": passenger_id,
        "impact": None,
        "new_arrival_time": None,
        "availability": None,
        "flights_with_waiting": [],
        "seatmaps": {},
        "lounges": None,
        "hotels": None,
        "errors": {}
    }
    
    # ----------------------------------------------------
    # 1) Fetch impact record from in-memory storage
    # ----------------------------------------------------
    # In a real system, this would be fetched from a database
    # For now, we'll look for it in the global impact storage
    from app.agents.state import get_impact_result
    
    impact = get_impact_result(case_id, pnr_number, passenger_id)
    if not impact:
        result["errors"]["impact"] = "NotFound"
        logger.error(f"Impact record not found for case={case_id}, pnr={pnr_number}, pax={passenger_id}")
        return result
    
    result["impact"] = impact
    
    # ----------------------------------------------------
    # 2) Compute new_arrival_time (approx)
    # ----------------------------------------------------
    new_arrival_iso = _compute_new_arrival_time(impact)
    result["new_arrival_time"] = new_arrival_iso
    
    # Extract route info for subsequent calls
    origin = _safe_get(impact, ["next_flight", "origin"])
    destination = _safe_get(impact, ["next_flight", "destination"])
    
    if not origin or not destination:
        result["errors"]["route"] = "Missing origin/destination in impact.next_flight"
        logger.error("Missing route information in impact record")
    
    # ----------------------------------------------------
    # 3) Fetch availability for route
    # ----------------------------------------------------
    flights: List[Dict[str, Any]] = []
    if origin and destination:
        availability = data_service.get_availability(origin, destination)
        if availability:
            result["availability"] = {
                "origin": availability.origin,
                "destination": availability.destination,
                "flights": [f.model_dump() for f in availability.flights]
            }
            flights = [f.model_dump() for f in availability.flights]
        else:
            logger.info(f"No availability for {origin}-{destination}")
            result["availability"] = {
                "origin": origin,
                "destination": destination,
                "flights": []
            }
    else:
        result["availability"] = {
            "origin": origin,
            "destination": destination,
            "flights": []
        }
    
    # ----------------------------------------------------
    # 4) For each flight, fetch seatmap and compute waiting time
    # ----------------------------------------------------
    seatmaps: Dict[str, Any] = {}
    flights_with_waiting: List[Dict[str, Any]] = []
    
    for f in flights:
        flight_number = f.get("flightNumber")
        std_str = f.get("std")
        
        # Compute waiting minutes from new_arrival_time
        waiting_minutes = None
        if new_arrival_iso and std_str:
            waiting_minutes = _compute_waiting_minutes(new_arrival_iso, std_str)
        
        # Fetch seatmap
        if flight_number:
            seatmap = data_service.get_seat_map(flight_number)
            if seatmap:
                seatmaps[flight_number] = seatmap.model_dump()
            else:
                logger.info(f"No seatmap for flight {flight_number}")
                seatmaps[flight_number] = {
                    "flightNumber": flight_number,
                    "cabins": [],
                    "error": "NotFound"
                }
        
        # Attach waiting_minutes to flight copy
        f_copy = dict(f)
        f_copy["waiting_minutes_from_new_arrival"] = waiting_minutes
        flights_with_waiting.append(f_copy)
    
    result["seatmaps"] = seatmaps
    result["flights_with_waiting"] = flights_with_waiting
    
    # ----------------------------------------------------
    # 5) Fetch lounges for origin
    # ----------------------------------------------------
    if origin:
        lounges = data_service.get_lounges(origin)
        if lounges:
            result["lounges"] = lounges.model_dump()
        else:
            logger.info(f"No lounges found for airport {origin}")
            result["lounges"] = {"airportCode": origin, "lounges": []}
    else:
        result["lounges"] = {"airportCode": origin, "lounges": []}
    
    # ----------------------------------------------------
    # 6) Fetch transit hotels for origin
    # ----------------------------------------------------
    if origin:
        hotels = data_service.get_hotels(origin)
        if hotels:
            result["hotels"] = hotels.model_dump()
        else:
            logger.info(f"No hotels found for airport {origin}")
            result["hotels"] = {"airportCode": origin, "hotels": []}
    else:
        result["hotels"] = {"airportCode": origin, "hotels": []}
    
    logger.info(f"[UnifiedReaccomContextTool] Successfully processed case={case_id}")
    return result