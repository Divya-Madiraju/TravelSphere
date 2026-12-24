import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiRequest } from '../../api/client';
import { KpiCard, PageHeader, SandboxTag } from '../../components/ui';
import type { Hotel } from '../../types';

export function AdminHotelsPage() {
  const { data: portfolio } = useQuery({
    queryKey: ['hotel-portfolio'],
    queryFn: () => apiRequest<{ hotel_count: number; avg_occupancy_rate: number; avg_adr: number; avg_revpar: number; hotels: { hotel_id: string; hotel_name: string; total_rooms: number; occupancy_rate: number; adr: number; revpar: number; suggested_price_adjustment_pct: number }[] }>('/hotel-analytics/portfolio'),
  });
  const { data: hotels = [] } = useQuery({
    queryKey: ['admin-hotels'],
    queryFn: () => apiRequest<Hotel[]>('/hotels'),
  });

  return (
    <div className="space-y-6">
      <PageHeader title="Hotel & Accommodation Management" subtitle="Portfolio occupancy, ADR, RevPAR analytics, and advisory pricing adjustments." />
      {portfolio && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <KpiCard label="Properties" value={portfolio.hotel_count} />
          <KpiCard label="Avg Occupancy" value={`${portfolio.avg_occupancy_rate}%`} />
          <KpiCard label="Portfolio ADR" value={`$${portfolio.avg_adr}`} />
          <KpiCard label="Portfolio RevPAR" value={`$${portfolio.avg_revpar}`} />
        </div>
      )}
      <div className="ts-card overflow-x-auto">
        <table className="w-full min-w-[700px]">
          <thead><tr><th className="ts-table-th">Hotel</th><th className="ts-table-th">Rooms</th><th className="ts-table-th">Occupancy</th><th className="ts-table-th">ADR</th><th className="ts-table-th">RevPAR</th><th className="ts-table-th">Pricing Advisory</th></tr></thead>
          <tbody>
            {(portfolio?.hotels || []).map((h) => (
              <tr key={h.hotel_id}>
                <td className="ts-table-td font-medium text-slate-900">{h.hotel_name}</td>
                <td className="ts-table-td tabular-nums">{h.total_rooms}</td>
                <td className="ts-table-td tabular-nums">{h.occupancy_rate}%</td>
                <td className="ts-table-td tabular-nums">${h.adr}</td>
                <td className="ts-table-td tabular-nums font-semibold text-navy-900">${h.revpar}</td>
                <td className="ts-table-td text-xs font-medium">{h.suggested_price_adjustment_pct > 0 ? `+${h.suggested_price_adjustment_pct}%` : `${h.suggested_price_adjustment_pct}%`} (approval req.)</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {hotels.map((h) => (
          <div key={h.id} className="ts-card p-4">
            <div className="flex justify-between items-start"><h3 className="font-semibold text-sm text-slate-900">{h.name}</h3><SandboxTag show={h.is_sandbox} /></div>
            <p className="text-xs text-slate-500 mt-0.5">{h.city}, {h.country} · {h.star_rating}★</p>
            <p className="text-xs text-slate-600 mt-2">{h.cancellation_policy}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
