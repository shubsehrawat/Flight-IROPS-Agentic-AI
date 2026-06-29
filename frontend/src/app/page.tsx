'use client';

import { useState, useEffect } from 'react';
import { dataApi, iropsApi } from '@/lib/api';
import type { Flight, FlightStatus, DisruptionEvent, CaseRecommendations } from '@/types';
import { Plane, AlertTriangle, CheckCircle, Clock, RefreshCw } from 'lucide-react';
import { format } from 'date-fns';

export default function Dashboard() {
  const [flights, setFlights] = useState<Flight[]>([]);
  const [flightStatuses, setFlightStatuses] = useState<FlightStatus[]>([]);
  const [disruptions, setDisruptions] = useState<DisruptionEvent[]>([]);
  const [selectedFlight, setSelectedFlight] = useState<string | null>(null);
  const [delayMinutes, setDelayMinutes] = useState<number>(90);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [selectedCase, setSelectedCase] = useState<string | null>(null);
  const [recommendations, setRecommendations] = useState<CaseRecommendations | null>(null);
  const [autoRefresh, setAutoRefresh] = useState(true);

  // Load initial data
  useEffect(() => {
    loadData();
  }, []);

  // Auto-refresh disruptions every 5 seconds
  useEffect(() => {
    if (!autoRefresh) return;
    
    const interval = setInterval(() => {
      loadDisruptions();
      if (selectedCase) {
        loadRecommendations(selectedCase);
      }
    }, 5000);

    return () => clearInterval(interval);
  }, [autoRefresh, selectedCase]);

  const loadData = async () => {
    try {
      setLoading(true);
      const [flightsData, statusesData, disruptionsData] = await Promise.all([
        dataApi.getFlights(),
        dataApi.getFlightStatuses(),
        iropsApi.getAllDisruptions(),
      ]);
      setFlights(flightsData);
      setFlightStatuses(statusesData);
      setDisruptions(disruptionsData);
    } catch (error) {
      console.error('Error loading data:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadDisruptions = async () => {
    try {
      const data = await iropsApi.getAllDisruptions();
      setDisruptions(data);
    } catch (error) {
      console.error('Error loading disruptions:', error);
    }
  };

  const loadRecommendations = async (caseId: string) => {
    try {
      const data = await iropsApi.getCaseRecommendations(caseId);
      setRecommendations(data);
    } catch (error) {
      console.error('Error loading recommendations:', error);
    }
  };

  const handleCreateDisruption = async () => {
    if (!selectedFlight) {
      alert('Please select a flight');
      return;
    }

    try {
      setCreating(true);
      const caseId = `CASE${Date.now()}`;
      
      await iropsApi.createDisruption({
        case_id: caseId,
        flight_number: selectedFlight,
        delay_minutes: delayMinutes,
      });

      alert(`Disruption event created: ${caseId}\nProcessing in background...`);
      
      // Refresh disruptions
      await loadDisruptions();
      
      // Select the new case
      setSelectedCase(caseId);
    } catch (error) {
      console.error('Error creating disruption:', error);
      alert('Error creating disruption event');
    } finally {
      setCreating(false);
    }
  };

  const getFlightStatus = (flightNumber: string): FlightStatus | undefined => {
    return flightStatuses.find(s => s.flightNumber === flightNumber);
  };

  const getStatusColor = (status?: string) => {
    switch (status) {
      case 'ON_TIME':
        return 'text-green-600 bg-green-100';
      case 'DELAYED':
        return 'text-yellow-600 bg-yellow-100';
      case 'CANCELLED':
        return 'text-red-600 bg-red-100';
      default:
        return 'text-gray-600 bg-gray-100';
    }
  };

  const getDisruptionStatusColor = (status?: string) => {
    switch (status) {
      case 'completed':
        return 'text-green-600 bg-green-100';
      case 'processing':
        return 'text-blue-600 bg-blue-100';
      case 'failed':
        return 'text-red-600 bg-red-100';
      default:
        return 'text-gray-600 bg-gray-100';
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <RefreshCw className="animate-spin h-12 w-12 text-primary-600 mx-auto mb-4" />
          <p className="text-gray-600">Loading flight data...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <Plane className="h-8 w-8 text-primary-600" />
              <h1 className="text-3xl font-bold text-gray-900">
                Flight IROPS Agent
              </h1>
            </div>
            <div className="flex items-center space-x-4">
              <label className="flex items-center space-x-2">
                <input
                  type="checkbox"
                  checked={autoRefresh}
                  onChange={(e) => setAutoRefresh(e.target.checked)}
                  className="rounded text-primary-600"
                />
                <span className="text-sm text-gray-600">Auto-refresh</span>
              </label>
              <button
                onClick={loadData}
                className="flex items-center space-x-2 px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200"
              >
                <RefreshCw className="h-4 w-4" />
                <span>Refresh</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Column: Flights & Disruption Creator */}
          <div className="lg:col-span-2 space-y-6">
            {/* Create Disruption */}
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
                <AlertTriangle className="h-5 w-5 mr-2 text-red-600" />
                Create Disruption Event
              </h2>
              
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Select Flight
                  </label>
                  <select
                    value={selectedFlight || ''}
                    onChange={(e) => setSelectedFlight(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-primary-500 focus:border-primary-500 text-gray-900 bg-white"
                  >
                    <option value="" className="text-gray-900">Choose a flight...</option>
                    {flights.map((flight) => {
                      const status = getFlightStatus(flight.flightNumber);
                      return (
                        <option key={flight.flightNumber} value={flight.flightNumber} className="text-gray-900">
                          {flight.flightNumber} - {flight.origin} → {flight.destination}
                          {status && ` (${status.status})`}
                        </option>
                      );
                    })}
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Delay (minutes): {delayMinutes}
                  </label>
                  <input
                    type="range"
                    min="30"
                    max="300"
                    step="30"
                    value={delayMinutes}
                    onChange={(e) => setDelayMinutes(Number(e.target.value))}
                    className="w-full"
                  />
                  <div className="flex justify-between text-xs text-gray-500 mt-1">
                    <span>30 min</span>
                    <span>300 min</span>
                  </div>
                </div>

                <button
                  onClick={handleCreateDisruption}
                  disabled={!selectedFlight || creating}
                  className="w-full px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 disabled:bg-gray-300 disabled:cursor-not-allowed flex items-center justify-center space-x-2"
                >
                  {creating ? (
                    <>
                      <RefreshCw className="animate-spin h-4 w-4" />
                      <span>Creating...</span>
                    </>
                  ) : (
                    <>
                      <AlertTriangle className="h-4 w-4" />
                      <span>Trigger Disruption</span>
                    </>
                  )}
                </button>
              </div>
            </div>

            {/* Flights List */}
            <div className="bg-white rounded-lg shadow">
              <div className="p-6 border-b border-gray-200">
                <h2 className="text-xl font-semibold text-gray-900">
                  Flight Status
                </h2>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Flight
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Route
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Departure
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Status
                      </th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    {flights.map((flight) => {
                      const status = getFlightStatus(flight.flightNumber);
                      return (
                        <tr key={flight.flightNumber} className="hover:bg-gray-50">
                          <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                            {flight.flightNumber}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                            {flight.origin} → {flight.destination}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                            {format(new Date(flight.std), 'HH:mm')}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap">
                            <span
                              className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${getStatusColor(
                                status?.status
                              )}`}
                            >
                              {status?.status || 'UNKNOWN'}
                              {status?.delayMinutes ? ` +${status.delayMinutes}m` : ''}
                            </span>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          {/* Right Column: Disruptions & Recommendations */}
          <div className="space-y-6">
            {/* Disruptions List */}
            <div className="bg-white rounded-lg shadow">
              <div className="p-6 border-b border-gray-200">
                <h2 className="text-xl font-semibold text-gray-900">
                  Active Disruptions
                </h2>
              </div>
              <div className="p-6 space-y-4 max-h-96 overflow-y-auto">
                {disruptions.length === 0 ? (
                  <p className="text-sm text-gray-500 text-center py-4">
                    No disruptions yet
                  </p>
                ) : (
                  disruptions.map((disruption) => (
                    <div
                      key={disruption.case_id}
                      onClick={() => {
                        setSelectedCase(disruption.case_id);
                        loadRecommendations(disruption.case_id);
                      }}
                      className={`border rounded-lg p-4 cursor-pointer hover:shadow-md transition-shadow ${
                        selectedCase === disruption.case_id
                          ? 'border-primary-500 bg-primary-50'
                          : 'border-gray-200'
                      }`}
                    >
                      <div className="flex items-start justify-between mb-2">
                        <div className="flex-1">
                          <p className="text-sm font-medium text-gray-900">
                            {disruption.case_id}
                          </p>
                          <p className="text-xs text-gray-500">
                            Flight: {disruption.flight_number}
                          </p>
                        </div>
                        <span
                          className={`px-2 py-1 text-xs font-semibold rounded-full ${getDisruptionStatusColor(
                            disruption.status
                          )}`}
                        >
                          {disruption.status}
                        </span>
                      </div>
                      <p className="text-xs text-gray-500">
                        Delay: {disruption.delay_minutes} minutes
                      </p>
                      {disruption.result && (
                        <p className="text-xs text-gray-500 mt-1">
                          Passengers affected: {disruption.result.passengers_processed}
                        </p>
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* Recommendations */}
            {selectedCase && recommendations && (
              <div className="bg-white rounded-lg shadow">
                <div className="p-6 border-b border-gray-200">
                  <h2 className="text-xl font-semibold text-gray-900">
                    Recommendations
                  </h2>
                  <p className="text-sm text-gray-500 mt-1">
                    Case: {selectedCase}
                  </p>
                </div>
                <div className="p-6 space-y-4 max-h-96 overflow-y-auto">
                  {recommendations.status === 'processing' && (
                    <div className="text-center py-4">
                      <RefreshCw className="animate-spin h-8 w-8 text-primary-600 mx-auto mb-2" />
                      <p className="text-sm text-gray-500">
                        Processing recommendations...
                      </p>
                    </div>
                  )}

                  {recommendations.recommendations.length === 0 &&
                    recommendations.status !== 'processing' && (
                      <p className="text-sm text-gray-500 text-center py-4">
                        No recommendations available
                      </p>
                    )}

                  {recommendations.recommendations.map((rec, index) => (
                    <div
                      key={`${rec.pnr_number}-${rec.passenger_id}`}
                      className="border border-gray-200 rounded-lg p-4"
                    >
                      <div className="flex items-start justify-between mb-3">
                        <div>
                          <p className="text-sm font-medium text-gray-900">
                            Passenger {rec.passenger_id}
                          </p>
                          <p className="text-xs text-gray-500">PNR: {rec.pnr_number}</p>
                        </div>
                        <span className="text-xs text-gray-500">
                          Wait: {Math.round(rec.waiting_time_minutes)}m
                        </span>
                      </div>

                      {rec.error ? (
                        <p className="text-xs text-red-600">{rec.message}</p>
                      ) : (
                        <div className="space-y-2 text-xs">
                          <div className="flex items-center space-x-2">
                            <Plane className="h-3 w-3 text-primary-600" />
                            <span className="text-gray-700">
                              Flight: {rec.decision.chosen_flight.flight_number}
                            </span>
                          </div>
                          <div className="flex items-center space-x-2">
                            <CheckCircle className="h-3 w-3 text-green-600" />
                            <span className="text-gray-700">
                              Seat: {rec.decision.assigned_seat.seat_number}
                            </span>
                          </div>
                          {rec.decision.hotel_selection.include && (
                            <div className="flex items-center space-x-2">
                              <Clock className="h-3 w-3 text-blue-600" />
                              <span className="text-gray-700">
                                Hotel: {rec.decision.hotel_selection.hotel_id}
                              </span>
                            </div>
                          )}
                          {rec.decision.lounge_selection.include && (
                            <div className="flex items-center space-x-2">
                              <Clock className="h-3 w-3 text-purple-600" />
                              <span className="text-gray-700">
                                Lounge: {rec.decision.lounge_selection.lounge_id}
                              </span>
                            </div>
                          )}
                          {rec.decision.compensation_selection.compensation_level !==
                            'NONE' && (
                            <div className="text-gray-700">
                              Compensation:{' '}
                              {rec.decision.compensation_selection.compensation_level}
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}