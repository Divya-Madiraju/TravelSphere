import React from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiRequest } from '../../api/client';
import type { Flight } from '../../types';
import { PageHeader, SandboxTag, StatusBadge } from '../../components/ui';

export function AdminFlightsTransportPage() {
  const qc = useQueryClient();
  const { data: flights = [] } = useQuery({ queryKey: ['admin-flights'], queryFn: () => apiRequest<Flight[]>('/flights') });
  const { data: providers = [] } = useQuery({ queryKey: ['admin-providers'], queryFn: () => apiRequest<{ id: string; name: string; service_type: string; city: string; country: string; base_rate: number; rating: number; is_sandbox: boolean }[]>('/transport/providers') });
  const { data: transfers = [] } = useQuery({ queryKey: ['admin-transfers'], queryFn: () => apiRequest<{ id: string; service_type: string; pickup_location: string; dropoff_location: string; pickup_at: string; passengers: number; price: number; status: string }[]>('/transport/transfers') });

  const cancelFlight = useMutation({
    mutationFn: (id: string) => apiRequest(`/flights/${id}/cancel`, { method: 'PATCH' }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ['admin-flights'] }),
  });

  return (
    <div className="space-y-6">
      <PageHeader title="Flights & Ground Transportation" subtitle="Manage flight schedules, fares, ground fleet providers, and airport transfers." />
      <div className="ts-card overflow-x-auto">
        <div className="px-4 py-3 border-b border-slate-200 font-semibold text-sm text-slate-900">Flights</div>
        <table className="w-full min-w-[700px]">
          <thead><tr><th className="ts-table-th">Flight</th><th className="ts-table-th">Route</th><th className="ts-table-th">Cabin</th><th className="ts-table-th">Seats</th><th className="ts-table-th">Fare</th><th className="ts-table-th">Status</th><th className="ts-table-th text-right">Action</th></tr></thead>
          <tbody>
            {flights.map((f) => (
              <tr key={f.id}>
                <td className="ts-table-td font-semibold">{f.flight_number} <SandboxTag show={f.is_sandbox} /></td>
                <td className="ts-table-td">{f.origin_code} → {f.destination_code}</td>
                <td className="ts-table-td capitalize">{f.cabin_class}</td>
                <td className="ts-table-td tabular-nums">{f.seats_available}/{f.seats_total}</td>
                <td className="ts-table-td tabular-nums font-semibold">${f.fare_price}</td>
                <td className="ts-table-td"><StatusBadge status={f.status} /></td>
                <td className="ts-table-td text-right">
                  {f.status !== 'cancelled' && <button className="ts-btn-secondary !py-1 !px-2.5 !text-xs !text-rose-700" onClick={() => cancelFlight.mutate(f.id)}>Cancel</button>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="ts-card p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-900">Ground Transport Providers</h3>
          {providers.map((p) => (
            <div key={p.id} className="border border-slate-200 rounded-lg p-3 flex justify-between text-xs">
              <div><p className="font-semibold text-slate-900">{p.name}</p><p className="text-slate-500 capitalize">{p.service_type.replace('_', ' ')} · {p.city}, {p.country}</p></div>
              <div className="text-right"><p className="font-semibold tabular-nums">${p.base_rate}</p><SandboxTag show={p.is_sandbox} /></div>
            </div>
          ))}
        </div>
        <div className="ts-card p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-900">Scheduled Transfers</h3>
          {transfers.map((tr) => (
            <div key={tr.id} className="border border-slate-200 rounded-lg p-3 flex justify-between items-center text-xs">
              <div><p className="font-semibold text-slate-900">{tr.pickup_location} → {tr.dropoff_location}</p><p className="text-slate-500">{new Date(tr.pickup_at).toLocaleString()} · {tr.passengers} pax</p></div>
              <div className="text-right space-y-1"><p className="font-semibold tabular-nums">${tr.price}</p><StatusBadge status={tr.status} /></div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
