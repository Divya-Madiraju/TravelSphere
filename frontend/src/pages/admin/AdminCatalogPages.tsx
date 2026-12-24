import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiRequest } from '../../api/client';
import type { Destination, TourPackage } from '../../types';
import { PageHeader, SandboxTag } from '../../components/ui';

export function AdminToursPage() {
  const { data: tours = [] } = useQuery({ queryKey: ['admin-tours'], queryFn: () => apiRequest<TourPackage[]>('/tours') });
  return (
    <div className="space-y-5">
      <PageHeader title="Tours & Packages Operations" subtitle="Track pricing, discounts, margins, and guest capacity across domestic and international packages." />
      <div className="ts-card overflow-x-auto">
        <table className="w-full min-w-[750px]">
          <thead><tr><th className="ts-table-th">Package</th><th className="ts-table-th">Code</th><th className="ts-table-th">Category</th><th className="ts-table-th">Days</th><th className="ts-table-th">Price</th><th className="ts-table-th">Cost</th><th className="ts-table-th">Margin</th></tr></thead>
          <tbody>
            {tours.map((t) => {
              const eff = t.base_price * (1 - t.discount_percent / 100);
              const margin = eff > 0 ? (((eff - t.cost_per_guest) / eff) * 100).toFixed(1) : '0.0';
              return (
                <tr key={t.id}>
                  <td className="ts-table-td font-medium text-slate-900">{t.title} <div className="mt-0.5"><SandboxTag show={t.is_sandbox} /></div></td>
                  <td className="ts-table-td font-mono text-xs">{t.code}</td>
                  <td className="ts-table-td capitalize">{t.category}</td>
                  <td className="ts-table-td tabular-nums">{t.duration_days}</td>
                  <td className="ts-table-td tabular-nums font-semibold">${eff.toFixed(0)}</td>
                  <td className="ts-table-td tabular-nums">${t.cost_per_guest}</td>
                  <td className="ts-table-td tabular-nums font-semibold text-emerald-700">{margin}%</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function AdminDestinationsPage() {
  const { data: destinations = [] } = useQuery({ queryKey: ['admin-dests'], queryFn: () => apiRequest<Destination[]>('/destinations') });
  return (
    <div className="space-y-5">
      <PageHeader title="Destination CMS" subtitle="Manage featured destinations, seasons, daily budgets, and tourism popularity indices." />
      <div className="ts-card overflow-x-auto">
        <table className="w-full min-w-[680px]">
          <thead><tr><th className="ts-table-th">Destination</th><th className="ts-table-th">Location</th><th className="ts-table-th">Category</th><th className="ts-table-th">Best Season</th><th className="ts-table-th">Daily Budget</th><th className="ts-table-th">Popularity</th><th className="ts-table-th">Rating</th></tr></thead>
          <tbody>
            {destinations.map((d) => (
              <tr key={d.id}>
                <td className="ts-table-td font-medium text-slate-900">{d.name} <div className="mt-0.5"><SandboxTag show={d.is_sandbox} /></div></td>
                <td className="ts-table-td">{d.city_name}, {d.country_name}</td>
                <td className="ts-table-td capitalize">{d.category}</td>
                <td className="ts-table-td capitalize">{d.best_season}</td>
                <td className="ts-table-td tabular-nums">${d.average_daily_budget}</td>
                <td className="ts-table-td tabular-nums font-semibold">{d.popularity_score}</td>
                <td className="ts-table-td tabular-nums">{d.rating}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
