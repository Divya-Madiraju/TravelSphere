import React, { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { Plane } from 'lucide-react';
import { apiRequest } from '../../api/client';
import type { Flight } from '../../types';
import { useAuth } from '../../context/AuthContext';
import { EmptyState, ErrorBanner, LoadingState, PageHeader, SandboxTag, StatusBadge } from '../../components/ui';

export function FlightsPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [origin, setOrigin] = useState('');
  const [destination, setDestination] = useState('');
  const [error, setError] = useState('');

  const { data: flights = [], isLoading } = useQuery({
    queryKey: ['flights', origin, destination],
    queryFn: () => {
      const p = new URLSearchParams();
      if (origin) p.set('origin', origin);
      if (destination) p.set('destination', destination);
      return apiRequest<Flight[]>(`/flights?${p.toString()}`);
    },
  });

  const bookFlight = useMutation({
    mutationFn: (fl: Flight) =>
      apiRequest('/bookings', {
        method: 'POST',
        body: JSON.stringify({
          booking_type: 'individual',
          travel_start_date: fl.departure_at.slice(0, 10),
          is_sandbox: true,
          items: [{
            service_type: 'flight',
            service_id: fl.id,
            title: `Flight ${fl.flight_number} (${fl.origin_code} → ${fl.destination_code})`,
            quantity: 1,
            unit_price: fl.fare_price,
            is_sandbox: true,
          }],
          passengers: [{ full_name: user?.full_name || 'Passenger', email: user?.email }],
        }),
      }),
    onSuccess: () => navigate('/bookings'),
    onError: (e) => setError(e instanceof Error ? e.message : 'Unable to reserve seat'),
  });

  return (
    <div>
      <PageHeader title="Flights & Fare Comparison" subtitle="Browse schedules, compare cabin fares, and reserve seats safely with atomic inventory locking." />
      <div className="ts-card p-4 mb-6 flex flex-col sm:flex-row gap-3">
        <input className="ts-input sm:max-w-xs" placeholder="Origin city or code (e.g. JFK, DEL)…" value={origin} onChange={(e) => setOrigin(e.target.value)} />
        <input className="ts-input sm:max-w-xs" placeholder="Destination city or code (e.g. CDG, SIN)…" value={destination} onChange={(e) => setDestination(e.target.value)} />
      </div>
      {error && <div className="mb-4"><ErrorBanner message={error} /></div>}
      {isLoading ? (
        <LoadingState />
      ) : flights.length === 0 ? (
        <EmptyState title="No flights found" description="Adjust origin/destination filters." />
      ) : (
        <div className="ts-card overflow-x-auto">
          <table className="w-full min-w-[720px]">
            <thead>
              <tr>
                <th className="ts-table-th">Flight</th>
                <th className="ts-table-th">Route</th>
                <th className="ts-table-th">Departure</th>
                <th className="ts-table-th">Cabin</th>
                <th className="ts-table-th">Seats Left</th>
                <th className="ts-table-th">Fare</th>
                <th className="ts-table-th">Status</th>
                <th className="ts-table-th text-right">Action</th>
              </tr>
            </thead>
            <tbody>
              {flights.map((f) => (
                <tr key={f.id}>
                  <td className="ts-table-td font-semibold text-slate-900">
                    <div className="flex items-center gap-2"><Plane className="h-4 w-4 text-navy-700" /> {f.flight_number}</div>
                    <SandboxTag show={f.is_sandbox} />
                  </td>
                  <td className="ts-table-td">{f.origin_code} → {f.destination_code}<div className="text-xs text-slate-500">{f.origin_city} to {f.destination_city}</div></td>
                  <td className="ts-table-td text-xs">{new Date(f.departure_at).toLocaleString()}<div className="text-slate-400">{Math.floor(f.duration_minutes / 60)}h {f.duration_minutes % 60}m</div></td>
                  <td className="ts-table-td capitalize">{f.cabin_class}</td>
                  <td className="ts-table-td tabular-nums">{f.seats_available} / {f.seats_total}</td>
                  <td className="ts-table-td font-semibold tabular-nums text-navy-900">${f.fare_price}</td>
                  <td className="ts-table-td"><StatusBadge status={f.status} /></td>
                  <td className="ts-table-td text-right">
                    <button
                      className="ts-btn-primary !py-1.5 !px-3 !text-xs"
                      disabled={f.status === 'cancelled' || f.seats_available === 0 || bookFlight.isPending}
                      onClick={() => {
                        if (!user) { navigate('/login'); return; }
                        bookFlight.mutate(f);
                      }}
                    >
                      {user ? 'Book Seat' : 'Sign in'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
