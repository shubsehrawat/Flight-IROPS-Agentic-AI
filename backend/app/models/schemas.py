from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from enum import Enum


class LoyaltyTier(str, Enum):
    DIAMOND = "DIAMOND"
    PLATINUM = "PLATINUM"
    GOLD = "GOLD"
    SILVER = "SILVER"
    BASIC = "BASIC"


class PriorityTier(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class CompensationLevel(str, Enum):
    NONE = "NONE"
    STANDARD = "STANDARD"
    ENHANCED = "ENHANCED"


class FlightStatus(str, Enum):
    ON_TIME = "ON_TIME"
    DELAYED = "DELAYED"
    CANCELLED = "CANCELLED"


class Terminal(BaseModel):
    origin: str
    destination: str


class Flight(BaseModel):
    flightNumber: str
    origin: str
    destination: str
    date: str
    std: str
    sta: str
    terminal: Terminal
    equipment: str


class FlightStatusInfo(BaseModel):
    flightNumber: str
    date: str
    origin: str
    destination: str
    status: FlightStatus
    delayMinutes: Optional[int] = 0
    delayReason: Optional[str] = None


class FareClassBuckets(BaseModel):
    pass


class AvailableFlight(BaseModel):
    flightNumber: str
    date: str
    origin: str
    destination: str
    std: str
    sta: str
    equipment: str
    terminal: Terminal
    availableSeats: int
    fareClassBuckets: Dict[str, int]


class Availability(BaseModel):
    origin: str
    destination: str
    flights: List[AvailableFlight]


class Seat(BaseModel):
    seatId: str
    seatType: str
    isOccupied: bool
    isBlocked: bool
    loyaltyEligibility: List[str]
    allowedSsrs: List[str]


class CabinRow(BaseModel):
    rowNumber: int
    seats: List[Seat]


class Cabin(BaseModel):
    cabinName: str
    cabinCode: str
    rows: List[CabinRow]


class SeatMap(BaseModel):
    flightNumber: str
    date: str
    cabins: List[Cabin]


class LoungeAccessRules(BaseModel):
    allowedCabins: List[str]
    allowedTiers: List[str]
    airlineRestriction: Optional[str] = None
    dayPassAvailable: bool
    dayPassNote: Optional[str] = None
    currency: Optional[str] = None


class LoungeAmenities(BaseModel):
    hotFood: Union[bool, str]
    selfServiceBuffet: bool
    showers: bool
    quietZone: bool
    spaOrTreatmentArea: Optional[bool] = False
    workstations: bool
    meetingRooms: bool
    kidsArea: Optional[bool] = False
    barService: bool
    wifi: bool


class LoungeBusinessProfile(BaseModel):
    isBusinessFocused: bool
    typicalBusinessGuestShare: float
    goodForOvernightTransit: bool


class Lounge(BaseModel):
    loungeId: str
    name: str
    operator: str
    terminal: str
    hall: Optional[str] = None
    locationDescription: str
    openingHours: str
    accessRules: LoungeAccessRules
    amenities: LoungeAmenities
    businessProfile: LoungeBusinessProfile
    tags: List[str]


class HotelBusinessProfile(BaseModel):
    isBusinessFocused: bool
    quietWorkspaces: Any
    meetingRooms: bool
    highSpeedWifi: bool
    earlyCheckinAvailable: bool
    lateCheckoutAvailable: bool
    typicalBusinessGuestShare: float


class RoomSegmentFit(BaseModel):
    business: float
    family: float
    budget: float


class HotelRoom(BaseModel):
    roomTypeId: str
    name: str
    maxOccupancy: int
    bedType: str
    approxSizeSqm: int
    isDayUse: bool
    baseRate: float
    amenities: List[str]
    segmentFit: RoomSegmentFit


class Hotel(BaseModel):
    hotelId: str
    name: str
    brand: str
    distanceFromAirportKm: float
    isAirportHotel: bool
    insideAirport: bool
    terminalAccess: List[str]
    locationNote: str
    averageNightlyRate: float
    dayUseAvailable: bool
    dayUseRate: Optional[float] = None
    rating: float
    businessProfile: HotelBusinessProfile
    rooms: List[HotelRoom]
    tags: List[str]


class HotelResponse(BaseModel):
    airportCode: str
    currency: str
    hotels: List[Hotel]


class LoungeResponse(BaseModel):
    airportCode: str
    lounges: List[Lounge]


class MCT(BaseModel):
    airport: str
    domestic: bool
    minimumConnectionTimeMinutes: int


class ItinerarySegment(BaseModel):
    flightNumber: str = Field(alias="flight_number")
    origin: str
    destination: str
    date: str
    fareClass: str = Field(alias="fare_class")
    seat: str

    class Config:
        populate_by_name = True


class Passenger(BaseModel):
    pnr: str
    passengerId: str = Field(alias="passenger_id")
    ticketNumber: str = Field(alias="ticket_number")
    ssr: List[str]
    checkedIn: bool = Field(alias="checked_in")
    loyaltyTier: str = Field(alias="loyalty_tier")
    itinerary: List[ItinerarySegment]

    class Config:
        populate_by_name = True


class PassengerContact(BaseModel):
    partitionKey: str
    rowKey: str
    fullName: str
    countryCode: str
    mobileNumber: str
    whatsAppNumber: str
    preferredChannel: str
    email: str


class DisruptionEvent(BaseModel):
    case_id: str
    flight_number: str
    delay_minutes: int


class ImpactResult(BaseModel):
    case_id: str
    flight_number: str
    pnr_number: str
    passenger_id: str
    loyalty_tier: str
    ssrs: List[str]
    next_flight: Dict[str, Any]
    next_flight_data: Dict[str, Any]
    required_connection_time: float
    available_connection_time: float
    minutes_short_of_mct: float
    misconnect_risk: bool
    priority_score: int
    priority_tier: str


class RecommendationRequest(BaseModel):
    case_id: str
    pnr_number: str
    passenger_id: str


class ChosenFlight(BaseModel):
    flight_number: str
    reason: str


class AssignedSeat(BaseModel):
    seat_number: str
    reason: str


class HotelSelection(BaseModel):
    include: bool
    hotel_id: Optional[str] = None
    reason: str


class LoungeSelection(BaseModel):
    include: bool
    lounge_id: Optional[str] = None
    reason: str


class CompensationSelection(BaseModel):
    compensation_level: CompensationLevel
    reason: str


class RecommendationDecision(BaseModel):
    chosen_flight: ChosenFlight
    assigned_seat: AssignedSeat
    hotel_selection: HotelSelection
    lounge_selection: LoungeSelection
    compensation_selection: CompensationSelection


class RecommendationResponse(BaseModel):
    case_id: str
    pnr_number: str
    passenger_id: str
    new_arrival_time: str
    waiting_time_minutes: float
    decision: RecommendationDecision


class MealVoucher(BaseModel):
    voucher_id: str
    passenger_id: str
    pnr_number: str
    amount: float
    currency: str
    valid_until: str
    restrictions: List[str]
    redemption_locations: List[str]