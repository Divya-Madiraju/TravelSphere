import React, { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { Check, Star } from 'lucide-react';
import { apiRequest } from '../../api/client';
import type { TourPackage } from '../../types';
import { useAuth } from '../../context/AuthContext';
import { EmptyState, LoadingState, PageHeader, SandboxTag } from '../../components/ui';

export function ToursPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [category, setCategory] = useState('');
  const [scope, setScope] = useState('');

  const { data: tours = [], isLoading } = useQuery({
    queryKey: ['tours', category, scope],
    queryFn: () => {
      const p = new URLSearchParams();
      if (category) p.set('category', category);
      if (scope) p.set('scope', scope);
      return apiRequest<TourPackage[]>(`/tours?${p.toString()}`);
    },
  });

  const bookTour = useMutation({
    mutationFn: (pkg: TourPackage) =>
      apiRequest('/bookings', {
        method: 'POST',
        body: JSON.stringify({
          booking_type: 'family',
          is_sandbox: true,
          items: [{
            service_type: 'package',
            service_id: pkg.id,
            title: pkg.title,
            quantity: 1,
            unit_price: Math.round(pkg.base_price * (1 - pkg.discount_percent / 100) * 100) / 100,
            is_sandbox: true,
          }],
          passengers: [{ full_name: user?.full_name || 'Guest', email: user?.email }],
        }),
      }),
    onSuccess: () => navigate('/bookings'),
  });

  return (
    <div>
      <PageHeader title="Tours & Holiday Packages" subtitle="Domestic and international guided tours with transparent inclusions and discounts." />
      <div className="ts-card p-4 mb-6 flex flex-wrap gap-3">
        <select className="ts-input sm:w-44" value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">All Categories</option>
          <option value="cultural">Cultural</option>
          <option value="honeymoon">Honeymoon</option>
          <option value="adventure">Adventure</option>
          <option value="family">Family</option>
        </select>
        <select className="ts-input sm:w-44" value={scope} onChange={(e) => setScope(e.target.value)}>
          <option value="">All Scopes</option>
          <option value="international">International</option>
          <option value="domestic">Domestic</option>
        </select>
      </div>
      {isLoading ? (
        <LoadingState />
      ) : tours.length === 0 ? (
        <EmptyState title="No tour packages found" description="Try another category or scope filter." />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {tours.map((t) => {
            const net = Math.round(t.base_price * (1 - t.discount_percent / 100));
            return (
              <div key={t.id} className="ts-card p-5 flex flex-col justify-between gap-4">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold uppercase text-tealbrand-700">{t.category} · {t.duration_days} Days</span>
                    <SandboxTag show={t.is_sandbox} />
                  </div>
                  <h3 className="mt-2 text-lg font-semibold text-slate-900">{t.title}</h3>
                  <p className="text-xs text-slate-500 flex items-center gap-1 mt-0.5 capitalize">{t.scope} · <Star className="h-3 w-3 fill-amber-400 text-amber-400" /> {t.rating}</p>
                  <p className="mt-2 text-sm text-slate-600">{t.description}</p>
                  <ul className="mt-3 space-y-1 text-xs text-slate-600">
                    {t.inclusions.slice(0, 4).map((inc) => (
                      <li key={inc} className="flex items-center gap-1.5"><Check className="h-3.5 w-3.5 text-emerald-600" /> {inc}</li>
                    ))}
                  </ul>
                </div>
                <div className="pt-3 border-t border-slate-100 flex items-center justify-between gap-3">
                  <div>
                    {t.discount_percent > 0 && <span className="text-xs text-slate-400 line-through mr-1.5">${t.base_price}</span>}
                    <span className="text-lg font-semibold text-navy-900 tabular-nums">${net.toLocaleString()}</span>
                  </div>
                  <button
                    className="ts-btn-primary !py-1.5"
                    disabled={bookTour.isPending}
                    onClick={() => {
                      if (!user) { navigate('/login'); return; }
                      bookTour.mutate(t);
                    }}
                  >
                    {user ? 'Book Package' : 'Sign in'}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
