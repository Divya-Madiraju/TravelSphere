import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { CalendarCheck, DollarSign, Hotel, TrendingUp, Users } from 'lucide-react';
import { apiRequest } from '../../api/client';
import { KpiCard, LoadingState, PageHeader, ErrorBanner } from '../../components/ui';
import { SimpleBarChart, StatusPieChart, TrendAreaChart } from '../../components/charts';

interface ExecData {
  kpis: {
    total_bookings: number;
    confirmed_bookings: number;
    pending_bookings: number;
    cancelled_bookings: number;
    total_revenue: number;
    net_revenue: number;
    total_customers: number;
    active_partners: number;
    hotel_occupancy_pct: number;
    average_booking_value: number;
    booking_conversion_rate: number;
    customer_retention_rate: number;
  };
  bookings_by_status: Record<string, number>;
  monthly_trend: { month: string; bookings: number; revenue: number }[];
  top_destinations: { name: string; country: string; popularity_score: number; rating: number }[];
}

export function ExecutiveDashboardPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['exec-dashboard'],
    queryFn: () => apiRequest<ExecData>('/analytics/executive'),
  });

  if (isLoading) return <LoadingState message="Computing executive KPIs…" />;
  if (error || !data) return <ErrorBanner message={error instanceof Error ? error.message : 'Unable to load dashboard'} />;

  const k = data.kpis;
  const pieData = Object.entries(data.bookings_by_status).map(([name, value]) => ({ name, value }));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Executive BI Dashboard"
        subtitle="Real-time operational metrics, bookings performance, hotel occupancy, and revenue trends."
      />
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KpiCard label="Net Revenue" value={`$${k.net_revenue.toLocaleString()}`} subtext={`Gross: $${k.total_revenue.toLocaleString()}`} icon={<DollarSign className="h-5 w-5" />} />
        <KpiCard label="Total Bookings" value={k.total_bookings} subtext={`${k.confirmed_bookings} confirmed · ${k.pending_bookings} pending`} icon={<CalendarCheck className="h-5 w-5" />} />
        <KpiCard label="Avg Booking Value" value={`$${k.average_booking_value.toLocaleString()}`} subtext={`Conversion: ${k.booking_conversion_rate}%`} icon={<TrendingUp className="h-5 w-5" />} />
        <KpiCard label="Customers & Partners" value={k.total_customers} subtext={`${k.active_partners} active partners · ${k.customer_retention_rate}% retention`} icon={<Users className="h-5 w-5" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="ts-card p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-slate-900 mb-3">Monthly Revenue Trend</h3>
          <TrendAreaChart data={data.monthly_trend} xKey="month" yKey="revenue" label="Revenue ($)" color="#0F2942" />
        </div>
        <div className="ts-card p-5">
          <h3 className="text-sm font-semibold text-slate-900 mb-3">Bookings by Status</h3>
          {pieData.length > 0 ? <StatusPieChart data={pieData} /> : <p className="text-xs text-slate-400">No bookings recorded yet.</p>}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="ts-card p-5">
          <h3 className="text-sm font-semibold text-slate-900 mb-3">Top Destinations by Popularity Score</h3>
          <SimpleBarChart data={data.top_destinations} xKey="name" yKey="popularity_score" label="Popularity" color="#0D9488" />
        </div>
        <div className="ts-card p-5 flex flex-col justify-between">
          <div>
            <h3 className="text-sm font-semibold text-slate-900 mb-3 flex items-center gap-2"><Hotel className="h-4 w-4 text-navy-700" /> Operational Snapshot</h3>
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                <p className="text-xs text-slate-500">Hotel Occupancy</p>
                <p className="text-xl font-semibold text-navy-900 tabular-nums">{k.hotel_occupancy_pct}%</p>
              </div>
              <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                <p className="text-xs text-slate-500">Cancellation Rate</p>
                <p className="text-xl font-semibold text-rose-700 tabular-nums">
                  {k.total_bookings ? ((k.cancelled_bookings / k.total_bookings) * 100).toFixed(1) : '0.0'}%
                </p>
              </div>
              <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                <p className="text-xs text-slate-500">Retention Rate</p>
                <p className="text-xl font-semibold text-emerald-700 tabular-nums">{k.customer_retention_rate}%</p>
              </div>
              <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                <p className="text-xs text-slate-500">Conversion Rate</p>
                <p className="text-xl font-semibold text-navy-900 tabular-nums">{k.booking_conversion_rate}%</p>
              </div>
            </div>
          </div>
          <p className="text-[11px] text-slate-400 mt-4">All metrics aggregated directly from database records. Seeded entries are flagged sandbox.</p>
        </div>
      </div>
    </div>
  );
}
