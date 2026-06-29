from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from app.models.schemas import (
    Flight, FlightStatusInfo, Availability, SeatMap,
    LoungeResponse, HotelResponse, MCT, Passenger
)
from app.utils.data_service import data_service

router = APIRouter(prefix="/api", tags=["data"])


@router.get("/flights", response_model=List[Flight])
async def get_all_flights():
    """Get all flights."""
    return data_service.get_all_flights()


@router.get("/flights/{flight_number}", response_model=Flight)
async def get_flight(flight_number: str):
    """Get a specific flight by flight number."""
    flight = data_service.get_flight_by_number(flight_number)
    if not flight:
        raise HTTPException(status_code=404, detail=f"Flight {flight_number} not found")
    return flight


@router.get("/flightstatus", response_model=List[FlightStatusInfo])
async def get_all_flight_statuses():
    """Get all flight statuses."""
    return data_service.get_all_flight_statuses()


@router.get("/flightstatus/{flight_number}", response_model=FlightStatusInfo)
async def get_flight_status(flight_number: str):
    """Get flight status by flight number."""
    status = data_service.get_flight_status(flight_number)
    if not status:
        raise HTTPException(status_code=404, detail=f"Status for flight {flight_number} not found")
    return status


@router.get("/availability", response_model=Availability)
async def get_availability(
    origin: str = Query(..., description="Origin airport code"),
    destination: str = Query(..., description="Destination airport code")
):
    """Get flight availability for a route."""
    availability = data_service.get_availability(origin, destination)
    if not availability:
        raise HTTPException(
            status_code=404,
            detail=f"No availability found for route {origin}-{destination}"
        )
    return availability


@router.get("/seatmap", response_model=SeatMap)
async def get_seat_map(flight_number: str = Query(..., description="Flight number")):
    """Get seat map for a flight."""
    seatmap = data_service.get_seat_map(flight_number)
    if not seatmap:
        raise HTTPException(status_code=404, detail=f"Seat map for flight {flight_number} not found")
    return seatmap


@router.get("/lounges", response_model=LoungeResponse)
async def get_lounges(airport_code: str = Query(..., description="Airport code")):
    """Get lounges at an airport."""
    lounges = data_service.get_lounges(airport_code)
    if not lounges:
        raise HTTPException(status_code=404, detail=f"No lounges found for airport {airport_code}")
    return lounges


@router.get("/hotels", response_model=HotelResponse)
async def get_hotels(airport_code: str = Query(..., description="Airport code")):
    """Get hotels at an airport."""
    hotels = data_service.get_hotels(airport_code)
    if not hotels:
        raise HTTPException(status_code=404, detail=f"No hotels found for airport {airport_code}")
    return hotels


@router.get("/routing/mct")
async def get_mct(airport_code: str = Query(..., description="Airport code")):
    """Get minimum connection time for an airport."""
    mct = data_service.get_mct(airport_code, domestic=False)
    if mct is None:
        raise HTTPException(status_code=404, detail=f"MCT not found for airport {airport_code}")
    return {
        "airport": airport_code,
        "minimum_connection_time_minutes": mct
    }


@router.get("/pnrs", response_model=List[Passenger])
async def get_passengers_by_flight(
    flight_number: str = Query(..., description="Flight number")
):
    """Get all passengers on a specific flight."""
    passengers = data_service.get_passengers_by_flight(flight_number)
    if not passengers:
        raise HTTPException(status_code=404, detail=f"No passengers found for flight {flight_number}")
    return passengers


@router.get("/pnrs/{pnr_number}/{passenger_id}", response_model=Passenger)
async def get_passenger(pnr_number: str, passenger_id: str):
    """Get a specific passenger by PNR and passenger ID."""
    passenger = data_service.get_passenger_by_id(pnr_number, passenger_id)
    if not passenger:
        raise HTTPException(
            status_code=404,
            detail=f"Passenger {passenger_id} not found in PNR {pnr_number}"
        )
    return passenger