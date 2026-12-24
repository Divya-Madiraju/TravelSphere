import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { MapPin, Star } from 'lucide-react';
import { apiRequest } from '../../api/client';
import type { Destination } from '../../types';
import { EmptyState, LoadingState, Modal, PageHeader, SandboxTag } from '../../components/ui';

export function DestinationsPage() {
  const qc = useQueryClient();
  const [q, setQ] = useState('');
  const [category, setCategory] = useState('');
  const [selected, setSelected] = useState<Destination | null>(null);
  const [comment, setComment] = useState('');
  const [rating, setRating] = useState(5);

  const { data: destinations = [], isLoading } = useQuery({
    queryKey: ['destinations', q, category],
    queryFn: () => {
      const p = new URLSearchParams();
      if (q) p.set('q', q);
      if (category) p.set('category', category);
      return apiRequest<Destination[]>(`/destinations?${p.toString()}`);
    },
  });

  const { data: attractions = [] } = useQuery({
    queryKey: ['dest-attractions', selected?.id],
    queryFn: () => apiRequest<{ id: string; name: string; category: string; entry_fee: number; duration_hours: number }[]>(`/destinations/${selected!.id}/attractions`),
    enabled: Boolean(selected),
  });

  const reviewMutation = useMutation({
    mutationFn: () =>
      apiRequest(`/destinations/${selected!.id}/reviews`, {
        method: 'POST',
        body: JSON.stringify({ reviewer_name: 'Traveller Guest', rating, comment }),
      }),
    onSuccess: () => {
      setComment('');
      void qc.invalidateQueries({ queryKey: ['destinations'] });
    },
  });

  return (
    <div>
      <PageHeader title="Destination Discovery" subtitle="Explore global tourism hubs, attractions, and seasonal travel windows." />
      <div className="ts-card p-4 mb-6 flex flex-col sm:flex-row gap-3">
        <input className="ts-input sm:max-w-sm" placeholder="Search city, country, or destination…" value={q} onChange={(e) => setQ(e.target.value)} />
        <select className="ts-input sm:w-48" value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">All Categories</option>
          <option value="cultural">Cultural</option>
          <option value="luxury">Luxury</option>
          <option value="beach">Beach</option>
          <option value="heritage">Heritage</option>
          <option value="city">City</option>
        </select>
      </div>
      {isLoading ? (
        <LoadingState />
      ) : destinations.length === 0 ? (
        <EmptyState title="No destinations match" description="Try clearing your search or category filter." />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {destinations.map((d) => (
            <div key={d.id} className="ts-card p-5 flex flex-col justify-between gap-4">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold uppercase tracking-wide text-tealbrand-700">{d.category} · {d.best_season}</span>
                  <SandboxTag show={d.is_sandbox} />
                </div>
                <h3 className="mt-2 text-lg font-semibold text-slate-900">{d.name}</h3>
                <p className="text-xs text-slate-500 flex items-center gap-1 mt-0.5"><MapPin className="h-3.5 w-3.5" /> {d.city_name}, {d.country_name}</p>
                <p className="mt-2 text-sm text-slate-600">{d.description}</p>
              </div>
              <div className="pt-3 border-t border-slate-100 flex items-center justify-between">
                <div className="text-xs text-slate-600">
                  <span className="font-semibold text-slate-900 tabular-nums">${d.average_daily_budget}/day</span>
                  <span className="mx-1.5">·</span>
                  <span className="inline-flex items-center gap-0.5 text-amber-600 font-semibold"><Star className="h-3 w-3 fill-amber-400" />{d.rating}</span>
                </div>
                <button className="ts-btn-secondary !py-1.5 !px-3 !text-xs" onClick={() => setSelected(d)}>Attractions & Review</button>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal open={Boolean(selected)} title={selected ? `${selected.name} — Attractions` : ''} onClose={() => setSelected(null)}>
        {selected && (
          <div className="space-y-5">
            <div className="space-y-2">
              {attractions.map((a) => (
                <div key={a.id} className="rounded-lg border border-slate-200 p-3 flex items-center justify-between text-sm">
                  <div>
                    <p className="font-medium text-slate-900">{a.name}</p>
                    <p className="text-xs text-slate-500 capitalize">{a.category} · {a.duration_hours} hrs</p>
                  </div>
                  <span className="text-xs font-semibold tabular-nums text-slate-700">${a.entry_fee}</span>
                </div>
              ))}
            </div>
            <div className="border-t border-slate-200 pt-4 space-y-3">
              <h4 className="text-sm font-semibold text-slate-900">Share a review</h4>
              <select className="ts-input w-28" value={rating} onChange={(e) => setRating(Number(e.target.value))}>
                {[5, 4, 3, 2, 1].map((n) => <option key={n} value={n}>{n} Stars</option>)}
              </select>
              <textarea className="ts-input" rows={2} placeholder="What stood out about this destination?" value={comment} onChange={(e) => setComment(e.target.value)} />
              <button className="ts-btn-primary" disabled={comment.length < 3 || reviewMutation.isPending} onClick={() => reviewMutation.mutate()}>
                Submit Review
              </button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
