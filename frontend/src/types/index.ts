export interface Flight {
  flightNumber: string;
  origin: string;
  destination: string;
  date: string;
  std: string;
  sta: string;
  terminal: {
    origin: string;
    destination: string;
  };
  equipment: string;
}

export interface FlightStatus {
  flightNumber: string;
  date: string;
  origin: string;
  destination: string;
  status: 'ON_TIME' | 'DELAYED' | 'CANCELLED';
  delayMinutes?: number;
  delayReason?: string;
}

export interface DisruptionEvent {
  case_id: string;
  flight_number: string;
  delay_minutes: number;
  status?: 'processing' | 'completed' | 'failed';
  created_at?: string;
  result?: any;
  error?: string;
}

export interface PassengerImpact {
  case_id: string;
  flight_number: string;
  pnr_number: string;
  passenger_id: string;
  loyalty_tier: string;
  ssrs: string[];
  next_flight: {
    flight_number: string;
    origin: string;
    destination: string;
    fare_class: string;
    seat: string;
  };
  required_connection_time: number;
  available_connection_time: number;
  minutes_short_of_mct: number;
  misconnect_risk: boolean;
  priority_score: number;
  priority_tier: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
}

export interface Recommendation {
  case_id: string;
  pnr_number: string;
  passenger_id: string;
  new_arrival_time: string;
  waiting_time_minutes: number;
  decision: {
    chosen_flight: {
      flight_number: string;
      reason: string;
    };
    assigned_seat: {
      seat_number: string;
      reason: string;
    };
    hotel_selection: {
      include: boolean;
      hotel_id: string | null;
      reason: string;
    };
    lounge_selection: {
      include: boolean;
      lounge_id: string | null;
      reason: string;
    };
    compensation_selection: {
      compensation_level: 'NONE' | 'STANDARD' | 'ENHANCED';
      reason: string;
    };
  };
  error?: string;
  message?: string;
}

export interface CaseRecommendations {
  case_id: string;
  status: 'processing' | 'completed' | 'failed';
  recommendations: Recommendation[];
  error?: string;
}