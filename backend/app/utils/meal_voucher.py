from datetime import datetime, timedelta
from typing import Dict, Any
import uuid


def generate_meal_voucher(
    passenger_id: str,
    pnr_number: str,
    waiting_time_minutes: float,
    airport_code: str
) -> Dict[str, Any]:
    """
    Generate a meal voucher for a passenger.
    
    Meal vouchers are provided when waiting time is less than 4 hours
    but the passenger is still affected by the disruption.
    
    Args:
        passenger_id: Unique passenger identifier
        pnr_number: Passenger Name Record number
        waiting_time_minutes: Waiting time in minutes
        airport_code: Airport where the voucher is valid
        
    Returns:
        Dictionary containing meal voucher details
    """
    # Calculate voucher amount based on waiting time
    if waiting_time_minutes < 120:  # Less than 2 hours
        amount = 15.0
    elif waiting_time_minutes < 180:  # 2-3 hours
        amount = 25.0
    else:  # 3-4 hours
        amount = 40.0
    
    # Voucher is valid for 24 hours
    valid_until = (datetime.now() + timedelta(hours=24)).isoformat()
    
    # Get airport-specific redemption locations
    redemption_locations = _get_redemption_locations(airport_code)
    
    voucher = {
        "voucher_id": f"MV-{uuid.uuid4().hex[:8].upper()}",
        "passenger_id": passenger_id,
        "pnr_number": pnr_number,
        "amount": amount,
        "currency": "USD",  # In production, this would be based on airport location
        "valid_until": valid_until,
        "restrictions": [
            "Valid for food and non-alcoholic beverages only",
            "Cannot be redeemed for cash",
            "One-time use only",
            f"Valid only at {airport_code} airport"
        ],
        "redemption_locations": redemption_locations,
        "qr_code": f"QR-{uuid.uuid4().hex[:12].upper()}",  # Mock QR code
        "barcode": f"BC-{uuid.uuid4().hex[:16].upper()}"   # Mock barcode
    }
    
    return voucher


def _get_redemption_locations(airport_code: str) -> list:
    """Get redemption locations for an airport."""
    # Mock data - in production, this would come from a database
    locations_by_airport = {
        "JFK": [
            "Shake Shack - Terminal 4",
            "Starbucks - Terminal 4",
            "Au Bon Pain - Terminal 4",
            "Pret A Manger - Terminal 4"
        ],
        "CDG": [
            "Paul - Terminal 2E",
            "Starbucks - Terminal 2E",
            "Brioche Dorée - Terminal 2E",
            "Ladurée - Terminal 2E"
        ],
        "BLR": [
            "Cafe Coffee Day - Terminal 2",
            "McDonald's - Terminal 2",
            "Subway - Terminal 2",
            "Nando's - Terminal 2"
        ],
        "DEL": [
            "Cafe Coffee Day - Terminal 3",
            "McDonald's - Terminal 3",
            "Subway - Terminal 3",
            "Costa Coffee - Terminal 3"
        ]
    }
    
    return locations_by_airport.get(airport_code, [
        f"Food Court - {airport_code}",
        f"Cafe - {airport_code}",
        f"Restaurant - {airport_code}"
    ])