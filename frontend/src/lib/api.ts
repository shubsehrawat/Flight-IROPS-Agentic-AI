import axios from 'axios';
import type {
  Flight,
  FlightStatus,
  DisruptionEvent,
  CaseRecommendations,
  Recommendation
} from '@/types';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Data API
export const dataApi = {
  getFlights: async (): Promise<Flight[]> => {
    const response = await api.get('/api/flights');
    return response.data;
  },

  getFlight: async (flightNumber: string): Promise<Flight> => {
    const response = await api.get(`/api/flights/${flightNumber}`);
    return response.data;
  },

  getFlightStatuses: async (): Promise<FlightStatus[]> => {
    const response = await api.get('/api/flightstatus');
    return response.data;
  },

  getFlightStatus: async (flightNumber: string): Promise<FlightStatus> => {
    const response = await api.get(`/api/flightstatus/${flightNumber}`);
    return response.data;
  },
};

// IROPS API
export const iropsApi = {
  createDisruption: async (event: Omit<DisruptionEvent, 'status'>): Promise<DisruptionEvent> => {
    const response = await api.post('/api/irops/disruption', event);
    return response.data;
  },

  getDisruption: async (caseId: string): Promise<DisruptionEvent> => {
    const response = await api.get(`/api/irops/disruption/${caseId}`);
    return response.data;
  },

  getAllDisruptions: async (): Promise<DisruptionEvent[]> => {
    const response = await api.get('/api/irops/disruption');
    return response.data;
  },

  getCaseRecommendations: async (caseId: string): Promise<CaseRecommendations> => {
    const response = await api.get(`/api/irops/recommendations/${caseId}`);
    return response.data;
  },

  getPassengerRecommendation: async (
    caseId: string,
    pnrNumber: string,
    passengerId: string
  ): Promise<Recommendation> => {
    const response = await api.get(
      `/api/irops/recommendations/${caseId}/${pnrNumber}/${passengerId}`
    );
    return response.data;
  },

  generateRecommendation: async (request: {
    case_id: string;
    pnr_number: string;
    passenger_id: string;
  }): Promise<Recommendation> => {
    const response = await api.post('/api/irops/recommendations/generate', request);
    return response.data;
  },
};

export default api;