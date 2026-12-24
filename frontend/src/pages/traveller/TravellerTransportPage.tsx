import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Car } from 'lucide-react';
import { apiRequest } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { EmptyState, LoadingState, PageHeader, SandboxTag } from '../../components/ui';

export function TravellerTransportPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [city, setCity] = useState('');
  const [serviceType, setServiceType] = useState('');
  const [notice, setNotice] = useState('');

  const { data: providers = [], isLoading } = useQuery({
    queryKey: ['pub-transport', city, serviceType],
    queryFn: () => {
      const p = new URLSearchParams();
      if (city) p.set('city', city);
      if (serviceType) p.set('service_type', serviceType);
      return apiRequest<{ id: string; name: string; service_type: string; city: string; country: string; base_rate: number; rating: number; is_sandbox: boolean }[]>(`/transport/providers?${p.toString()}`);
    },
  });

  const bookTransfer = useMutation({
    mutationFn: (prov: { id: string; city: string; service_type: string; base_rate: number }) =>
      apiRequest('/transport/transfers', {
        method: 'POST',
        body: JSON.stringify({
          provider_id: prov.id,
          service_type: prov.service_type,
          pickup_location: `${prov.city} Airport`,
          dropoff_location: `${prov.city} City Center`,
          pickup_at: new Date(Date.now() + 3 * 86400000).toISOString(),
          passengers: 2,
          price: prov.base_rate,
          is_sandbox: true,
        }),
      }),
    onSuccess: () => {
      setNotice('Transfer scheduled (sandbox mode).');
      void qc.invalidateQueries({ queryKey: ['admin-transfers'] });
    },
  });

  return (
    <div className="space-y-6">
      <PageHeader title="Ground Transportation & Transfers" subtitle="Browse airport transfers, private chauffeurs, car rentals, and rail partners." />
      {notice && <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-800">{notice}</div>}
      <div className="ts-card p-4 flex flex-col sm:flex-row gap-3">
        <input className="ts-input sm:max-w-xs" placeholder="Filter by city…" value={city} onChange={(e) => setCity(e.target.value)} />
        <select className="ts-input sm:w-48" value={serviceType} onChange={(e) => setServiceType(e.target.value)}>
          <option value="">All Services</option>
          <option value="airport_transfer">Airport Transfer</option>
          <option value="private">Private Chauffeur</option>
          <option value="rental">Car Rental</option>
          <option value="train">Train / Rail</option>
        </select>
      </div>
      {isLoading ? <LoadingState /> : providers.length === 0 ? <EmptyState title="No transport providers" description="Try another filter." /> : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {providers.map((p) => (
            <div key={p.id} className="ts-card p-5 flex flex-col justify-between gap-4">
              <div>
                <div className="flex justify-between items-center">
                  <span className="inline-flex items-center gap-1 text-xs font-semibold uppercase text-tealbrand-700"><Car className="h-3.5 w-3.5" /> {p.service_type.replace('_', ' ')}</span>
                  <SandboxTag show={p.is_sandbox} />
                </div>
                <h3 className="mt-2 text-base font-semibold text-slate-900">{p.name}</h3>
                <p className="text-xs text-slate-500">{p.city}, {p.country} · Rating {p.rating}/5</p>
              </div>
              <div className="flex justify-between items-center pt-3 border-t border-slate-100">
                <span className="text-lg font-semibold text-navy-900 tabular-nums">${p.base_rate}</span>
                {user && (
                  <button className="ts-btn-primary !py-1.5 !px-3 !text-xs" onClick={() => bookTransfer.mutate(p)}>Schedule Transfer</button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
