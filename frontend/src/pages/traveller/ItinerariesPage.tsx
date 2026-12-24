import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, Download, Plus, Route, Share2 } from 'lucide-react';
import { apiRequest, downloadBlob } from '../../api/client';
import type { Itinerary } from '../../types';
import { EmptyState, LoadingState, Modal, PageHeader } from '../../components/ui';

export function ItinerariesPage() {
  const qc = useQueryClient();
  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState('');
  const [destinations, setDestinations] = useState('Kyoto,Tokyo');
  const [startDate, setStartDate] = useState(new Date(Date.now() + 10 * 86400000).toISOString().slice(0, 10));
  const [endDate, setEndDate] = useState(new Date(Date.now() + 12 * 86400000).toISOString().slice(0, 10));
  const [budget, setBudget] = useState(2000);
  const [conflictInfo, setConflictInfo] = useState<Record<string, { has_conflicts: boolean; conflicts: { message: string }[] }>>({});
  const [toast, setToast] = useState('');

  const { data: itineraries = [], isLoading } = useQuery({
    queryKey: ['itineraries'],
    queryFn: () => apiRequest<Itinerary[]>('/itineraries'),
  });

  const createMut = useMutation({
    mutationFn: () =>
      apiRequest('/itineraries', {
        method: 'POST',
        body: JSON.stringify({ title, destinations_csv: destinations, start_date: startDate, end_date: endDate, budget_limit: budget }),
      }),
    onSuccess: () => {
      setCreateOpen(false);
      setTitle('');
      void qc.invalidateQueries({ queryKey: ['itineraries'] });
    },
  });

  const checkConflicts = async (id: string) => {
    const res = await apiRequest<{ has_conflicts: boolean; conflicts: { message: string }[] }>(`/itineraries/${id}/conflicts`);
    setConflictInfo((prev) => ({ ...prev, [id]: res }));
  };

  const optimizeDay = async (itinId: string, dayId: string) => {
    const res = await apiRequest<{ distance_before_km: number; distance_after_km: number }>(`/itineraries/${itinId}/days/${dayId}/optimize`, { method: 'POST' });
    setToast(`Route optimized: ${res.distance_before_km} km → ${res.distance_after_km} km`);
    void qc.invalidateQueries({ queryKey: ['itineraries'] });
  };

  const shareItin = async (id: string) => {
    const res = await apiRequest<{ share_token: string }>(`/itineraries/${id}/share`, { method: 'POST' });
    setToast(`Shareable token created: ${res.share_token}`);
  };

  return (
    <div>
      <PageHeader
        title="Intelligent Itinerary Planner"
        subtitle="Multi-day scheduling with overlap detection, nearest-neighbor route optimization, and PDF export."
        actions={<button className="ts-btn-primary" onClick={() => setCreateOpen(true)}><Plus className="h-4 w-4" /> New Itinerary</button>}
      />
      {toast && <div className="mb-4 rounded-lg border border-sky-200 bg-sky-50 px-4 py-2.5 text-sm text-sky-800">{toast}</div>}
      {isLoading ? (
        <LoadingState />
      ) : itineraries.length === 0 ? (
        <EmptyState title="No itineraries yet" description="Create your first multi-day trip plan." />
      ) : (
        <div className="space-y-5">
          {itineraries.map((it) => (
            <div key={it.id} className="ts-card p-5 space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <h3 className="text-lg font-semibold text-slate-900">{it.title}</h3>
                  <p className="text-xs text-slate-500">{it.start_date} → {it.end_date} · {it.destinations_csv} · Est. ${it.estimated_cost} / ${it.budget_limit} budget</p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button className="ts-btn-secondary !py-1.5 !text-xs" onClick={() => void checkConflicts(it.id)}><AlertTriangle className="h-3.5 w-3.5" /> Check Conflicts</button>
                  <button className="ts-btn-secondary !py-1.5 !text-xs" onClick={() => void shareItin(it.id)}><Share2 className="h-3.5 w-3.5" /> Share</button>
                  <button className="ts-btn-primary !py-1.5 !text-xs" onClick={() => void downloadBlob(`/itineraries/${it.id}/export-pdf`, `itinerary-${it.id.slice(0, 8)}.pdf`)}><Download className="h-3.5 w-3.5" /> Export PDF</button>
                </div>
              </div>
              {conflictInfo[it.id] && (
                <div className={`rounded-lg px-3 py-2 text-xs ${conflictInfo[it.id].has_conflicts ? 'bg-amber-50 border border-amber-200 text-amber-800' : 'bg-emerald-50 border border-emerald-200 text-emerald-800'}`}>
                  {conflictInfo[it.id].has_conflicts
                    ? conflictInfo[it.id].conflicts.map((c, i) => <div key={i}>• {c.message}</div>)
                    : 'No time overlaps or transit warnings detected.'}
                </div>
              )}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {it.days.map((d) => (
                  <div key={d.id} className="rounded-lg border border-slate-200 p-3.5 bg-slate-50/60">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-xs font-semibold text-navy-900">Day {d.day_number} · {d.plan_date} ({d.city || 'Stop'})</span>
                      {d.items.length >= 2 && (
                        <button className="text-[11px] font-medium text-tealbrand-700 hover:underline inline-flex items-center gap-1" onClick={() => void optimizeDay(it.id, d.id)}>
                          <Route className="h-3 w-3" /> Optimize
                        </button>
                      )}
                    </div>
                    {d.items.length === 0 ? (
                      <p className="text-xs text-slate-400">No items scheduled yet.</p>
                    ) : (
                      <ul className="space-y-1.5">
                        {d.items.map((item) => (
                          <li key={item.id} className="text-xs flex justify-between gap-2 bg-white rounded px-2.5 py-1.5 border border-slate-100">
                            <span><strong className="text-slate-700">{item.start_time}</strong> {item.title}</span>
                            <span className="tabular-nums text-slate-500">${item.estimated_cost}</span>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal open={createOpen} title="Create Multi-Day Itinerary" onClose={() => setCreateOpen(false)}>
        <div className="space-y-3">
          <div><label className="ts-label">Trip Title</label><input className="ts-input" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Autumn Europe Loop" /></div>
          <div><label className="ts-label">Destinations (comma-separated)</label><input className="ts-input" value={destinations} onChange={(e) => setDestinations(e.target.value)} /></div>
          <div className="grid grid-cols-2 gap-3">
            <div><label className="ts-label">Start Date</label><input type="date" className="ts-input" value={startDate} onChange={(e) => setStartDate(e.target.value)} /></div>
            <div><label className="ts-label">End Date</label><input type="date" className="ts-input" value={endDate} onChange={(e) => setEndDate(e.target.value)} /></div>
          </div>
          <div><label className="ts-label">Budget Limit ($)</label><input type="number" className="ts-input" value={budget} onChange={(e) => setBudget(Number(e.target.value))} /></div>
          <button className="ts-btn-primary w-full" disabled={!title || createMut.isPending} onClick={() => createMut.mutate()}>Create Itinerary</button>
        </div>
      </Modal>
    </div>
  );
}
