import time
from logging import getLogger
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional, Tuple
from langchain_core.tools import tool

from app.utils.data_service import data_service
from app.models.schemas import Passenger, Flight, ImpactResult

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


def compute_priority_score_and_tier(
    passenger: Passenger,
    available_connection_time: float,
    minimum_connection_time: int,
    fare_class: str = None
) -> Tuple[int, str]:
    """
    Compute a numeric priority score and a simple priority tier.
    
    Factors:
    - Severity of misconnect: minutes below MCT
    - Loyalty tier
    - SSRs (e.g. MEDA, WCHR, INF, BLND, DEAF)
    - Fare class priority (J > D > Y > M > B)
    """
    score = 0
    
    # Minutes short of MCT
    minutes_short = max(minimum_connection_time - available_connection_time, 0)
    if minutes_short > 0:
        score += min(40, int(minutes_short))
    
    # Loyalty tier
    tier = passenger.loyaltyTier.upper()
    loyalty_weights = {
        'DIAMOND': 30,
        'PLATINUM': 25,
        'GOLD': 20,
        'SILVER': 10
    }
    score += loyalty_weights.get(tier, 0)
    
    # SSRs
    ssr_codes = [str(s).upper() for s in passenger.ssr]
    high_care_ssrs = {'MEDA', 'WCHC', 'WCHR', 'WCHS', 'BLND', 'DEAF', 'INF'}
    if any(code in high_care_ssrs for code in ssr_codes):
        score += 30
    
    # Fare class
    if fare_class:
        fare_weights = {'J': 20, 'D': 15, 'Y': 10, 'M': 5, 'B': 2}
        score += fare_weights.get(fare_class.upper(), 0)
    
    # Normalize score
    score = max(0, min(score, 100))
    
    # Determine priority tier
    if score >= 80:
        priority_tier = 'CRITICAL'
    elif score >= 60:
        priority_tier = 'HIGH'
    elif score >= 40:
        priority_tier = 'MEDIUM'
    else:
        priority_tier = 'LOW'
    
    return score, priority_tier


@tool
def FlightIropsImpactAnalysisEngineTool(case_id: str, flight_number: str, delay_minutes: int) -> Dict[str, Any]:
    """
    Calculate the disruption impact for a specific flight with delay information.
    
    This tool:
    1. Gets the flight data
    2. Calculates the new arrival time based on delay
    3. Gets all passengers on the flight
    4. Identifies connecting passengers
    5. Determines which passengers will miss their connections
    6. Calculates priority scores
    7. Returns impact analysis
    
    Args:
        case_id: Unique identifier for this disruption case
        flight_number: The delayed flight number
        delay_minutes: Number of minutes the flight is delayed
        
    Returns:
        Dictionary containing impact analysis results
    """
    logger.info(f"Starting impact analysis for case {case_id}, flight {flight_number}, delay {delay_minutes} mins")
    
    # Get flight data
    flight = data_service.get_flight_by_number(flight_number)
    if not flight:
        return {
            'error': f'Flight {flight_number} not found',
            'case_id': case_id,
            'flight_number': flight_number
        }
    
    destination = flight.destination
    
    # Get minimum connection time
    minimum_connection_time = data_service.get_mct(destination, domestic=False)
    if minimum_connection_time is None:
        minimum_connection_time = 90  # Default to 90 minutes
        logger.warning(f"MCT not found for {destination}, using default 90 minutes")
    
    # Calculate new arrival time
    arrival_time = _parse_iso_utc(flight.sta)
    if not arrival_time:
        return {
            'error': f'Invalid arrival time for flight {flight_number}',
            'case_id': case_id,
            'flight_number': flight_number
        }
    
    new_arrival_time = arrival_time + timedelta(minutes=delay_minutes)
    
    # Get all passengers on this flight
    passengers = data_service.get_passengers_by_flight(flight_number)
    
    connecting_passengers: List[Dict[str, Any]] = []
    misconnected_passengers: List[Dict[str, Any]] = []
    
    # Analyze each passenger
    for passenger in passengers:
        itinerary = passenger.itinerary
        
        # Check if passenger has a connection
        if len(itinerary) > 1:
            for i, segment in enumerate(itinerary):
                # Find this flight in the itinerary
                if segment.flightNumber == flight_number and i < len(itinerary) - 1:
                    # Get next flight
                    next_segment = itinerary[i + 1]
                    next_flight = data_service.get_flight_by_number(next_segment.flightNumber)
                    
                    if not next_flight:
                        logger.warning(f"Next flight {next_segment.flightNumber} not found for passenger {passenger.passengerId}")
                        continue
                    
                    # Calculate connection time
                    next_flight_std = _parse_iso_utc(next_flight.std)
                    if not next_flight_std:
                        continue
                    
                    available_connection_time = (next_flight_std - new_arrival_time).total_seconds() / 60.0
                    misconnect_risk = available_connection_time < minimum_connection_time
                    minutes_short_of_mct = max(minimum_connection_time - available_connection_time, 0)
                    
                    # Calculate priority
                    priority_score, priority_tier = compute_priority_score_and_tier(
                        passenger,
                        available_connection_time=available_connection_time,
                        minimum_connection_time=minimum_connection_time,
                        fare_class=next_segment.fareClass
                    )
                    
                    # Build passenger impact info
                    passenger_info = {
                        'case_id': case_id,
                        'flight_number': flight_number,
                        'pnr_number': passenger.pnr,
                        'passenger_id': passenger.passengerId,
                        'loyalty_tier': passenger.loyaltyTier,
                        'ssrs': passenger.ssr,
                        'next_flight': {
                            'flight_number': next_segment.flightNumber,
                            'origin': next_segment.origin,
                            'destination': next_segment.destination,
                            'fare_class': next_segment.fareClass,
                            'seat': next_segment.seat
                        },
                        'next_flight_data': {
                            'flight_number': next_flight.flightNumber,
                            'origin': next_flight.origin,
                            'destination': next_flight.destination,
                            'std': next_flight.std,
                            'sta': next_flight.sta,
                            'terminal': {
                                'origin': next_flight.terminal.origin,
                                'destination': next_flight.terminal.destination
                            },
                            'equipment': next_flight.equipment
                        },
                        'required_connection_time': minimum_connection_time,
                        'available_connection_time': available_connection_time,
                        'minutes_short_of_mct': minutes_short_of_mct,
                        'misconnect_risk': misconnect_risk,
                        'priority_score': priority_score,
                        'priority_tier': priority_tier
                    }
                    
                    connecting_passengers.append(passenger_info)
                    
                    if misconnect_risk:
                        misconnected_passengers.append(passenger_info)
                        logger.warning(
                            f'Misconnect risk for passenger {passenger.passengerId} - '
                            f'Available: {available_connection_time:.1f} min, '
                            f'Required: {minimum_connection_time} min, '
                            f'priority_score={priority_score}, priority_tier={priority_tier}'
                        )
    
    # Sort misconnected passengers by priority score (highest first)
    sorted_misconnected = sorted(
        misconnected_passengers,
        key=lambda x: x.get('priority_score', 0),
        reverse=True
    )
    
    logger.info(f'Found {len(connecting_passengers)} passengers with connections on flight {flight_number}')
    logger.info(f'Found {len(misconnected_passengers)} passengers with misconnect risk on flight {flight_number}')
    
    return {
        'case_id': case_id,
        'flight_number': flight.flightNumber,
        'origin': flight.origin,
        'destination': flight.destination,
        'delay_minutes': delay_minutes,
        'new_arrival_time': _iso_utc(new_arrival_time),
        'minimum_connection_time': minimum_connection_time,
        'connecting_passenger_count': len(connecting_passengers),
        'misconnected_passenger_count': len(misconnected_passengers),
        'connecting_passengers': connecting_passengers,
        'misconnected_passengers': sorted_misconnected,
        'impact_calculated': True
    }