import json
import os
from typing import List, Optional, Dict, Any
from pathlib import Path

from app.models.schemas import (
    Flight, FlightStatusInfo, Availability, SeatMap, 
    Lounge, Hotel, MCT, Passenger, PassengerContact,
    LoungeResponse, HotelResponse
)


class DataService:
    def __init__(self):
        self.data_dir = Path(__file__).parent.parent / "data"
        self._flights: List[Flight] = []
        self._flight_status: List[FlightStatusInfo] = []
        self._availability: List[Availability] = []
        self._seat_maps: List[SeatMap] = []
        self._lounges: Dict[str, LoungeResponse] = {}
        self._hotels: Dict[str, HotelResponse] = {}
        self._mct: List[MCT] = []
        self._passengers: List[Passenger] = []
        self._passenger_contacts: List[PassengerContact] = []
        self.load_all_data()

    def load_json_file(self, filename: str) -> Any:
        """Load a JSON file from the data directory."""
        file_path = self.data_dir / filename
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Warning: {filename} not found")
            return None
        except json.JSONDecodeError as e:
            print(f"Error decoding {filename}: {e}")
            return None

    def load_all_data(self):
        """Load all JSON data files."""
        # Load flights
        flights_data = self.load_json_file("flights.json")
        if flights_data:
            self._flights = [Flight(**f) for f in flights_data]

        # Load flight status
        status_data = self.load_json_file("flightstatus.json")
        if status_data:
            self._flight_status = [FlightStatusInfo(**s) for s in status_data]

        # Load availability
        availability_data = self.load_json_file("availability.json")
        if availability_data:
            self._availability = [Availability(**a) for a in availability_data]

        # Load seat maps
        seatmap_data = self.load_json_file("seat-maps.json")
        if seatmap_data:
            self._seat_maps = [SeatMap(**s) for s in seatmap_data]

        # Load lounges
        lounges_data = self.load_json_file("lounges.json")
        if lounges_data:
            lounge_resp = LoungeResponse(**lounges_data)
            self._lounges[lounge_resp.airportCode] = lounge_resp

        # Load hotels
        hotels_data = self.load_json_file("hotels.json")
        if hotels_data:
            hotel_resp = HotelResponse(**hotels_data)
            self._hotels[hotel_resp.airportCode] = hotel_resp

        # Load MCT
        mct_data = self.load_json_file("mct.json")
        if mct_data:
            self._mct = [MCT(**m) for m in mct_data]

        # Load passengers
        passengers_data = self.load_json_file("pnr-service-passengers.json")
        if passengers_data:
            self._passengers = [Passenger(**p) for p in passengers_data]

        # Load passenger contacts
        contacts_data = self.load_json_file("passenger-contacts.json")
        if contacts_data:
            self._passenger_contacts = [PassengerContact(**c) for c in contacts_data]

        print(f"Loaded {len(self._flights)} flights")
        print(f"Loaded {len(self._flight_status)} flight statuses")
        print(f"Loaded {len(self._availability)} availability records")
        print(f"Loaded {len(self._seat_maps)} seat maps")
        print(f"Loaded {len(self._passengers)} passengers")

    # Flight methods
    def get_all_flights(self) -> List[Flight]:
        """Get all flights."""
        return self._flights

    def get_flight_by_number(self, flight_number: str) -> Optional[Flight]:
        """Get a specific flight by flight number."""
        for flight in self._flights:
            if flight.flightNumber == flight_number:
                return flight
        return None

    # Flight status methods
    def get_all_flight_statuses(self) -> List[FlightStatusInfo]:
        """Get all flight statuses."""
        return self._flight_status

    def get_flight_status(self, flight_number: str) -> Optional[FlightStatusInfo]:
        """Get flight status by flight number."""
        for status in self._flight_status:
            if status.flightNumber == flight_number:
                return status
        return None

    # Availability methods
    def get_availability(self, origin: str, destination: str) -> Optional[Availability]:
        """Get availability for a route."""
        for avail in self._availability:
            if avail.origin == origin and avail.destination == destination:
                return avail
        return None

    # Seat map methods
    def get_seat_map(self, flight_number: str) -> Optional[SeatMap]:
        """Get seat map for a flight."""
        for seatmap in self._seat_maps:
            if seatmap.flightNumber == flight_number:
                return seatmap
        return None

    # Lounge methods
    def get_lounges(self, airport_code: str) -> Optional[LoungeResponse]:
        """Get lounges at an airport."""
        return self._lounges.get(airport_code)

    # Hotel methods
    def get_hotels(self, airport_code: str) -> Optional[HotelResponse]:
        """Get hotels at an airport."""
        return self._hotels.get(airport_code)

    # MCT methods
    def get_mct(self, airport_code: str, domestic: bool = False) -> Optional[int]:
        """Get minimum connection time for an airport."""
        for mct in self._mct:
            if mct.airport == airport_code and mct.domestic == domestic:
                return mct.minimumConnectionTimeMinutes
        return None

    # Passenger methods
    def get_all_passengers(self) -> List[Passenger]:
        """Get all passengers."""
        return self._passengers

    def get_passengers_by_flight(self, flight_number: str) -> List[Passenger]:
        """Get all passengers on a specific flight."""
        passengers = []
        for passenger in self._passengers:
            for segment in passenger.itinerary:
                if segment.flightNumber == flight_number:
                    passengers.append(passenger)
                    break
        return passengers

    def get_passenger_by_id(self, pnr_number: str, passenger_id: str) -> Optional[Passenger]:
        """Get a specific passenger by PNR and passenger ID."""
        for passenger in self._passengers:
            if passenger.pnr == pnr_number and passenger.passengerId == passenger_id:
                return passenger
        return None

    # Passenger contact methods
    def get_passenger_contact(self, pnr_number: str, passenger_id: str) -> Optional[PassengerContact]:
        """Get contact information for a passenger."""
        for contact in self._passenger_contacts:
            if contact.partitionKey == pnr_number and contact.rowKey == passenger_id:
                return contact
        return None


# Singleton instance
data_service = DataService()