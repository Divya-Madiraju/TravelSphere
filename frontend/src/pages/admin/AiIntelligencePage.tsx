import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiRequest } from '../../api/client';
import { KpiCard, PageHeader, StatusBadge } from '../../components/ui';
import { ForecastBandChart } from '../../components/charts';

interface ForecastRes {
  target: string;
  selected_model: string;
  used_baseline_history: boolean;
  model_comparison: { model: string; mae: number; rmse: number; mape_pct: number }[];
  history: { period: string; actual: number }[];
  forecast: { period: string; predicted: number; lower_95: number; upper_95: number }[];
}

export function AiIntelligencePage() {
  const [tab, setTab] = useState<'forecast' | 'pricing' | 'churn' | 'fraud' | 'sentiment' | 'dest'>('forecast');

  const { data: demand } = useQuery({ queryKey: ['ml-demand'], queryFn: () => apiRequest<ForecastRes>('/ml/forecast/demand') });
  const { data: revenue } = useQuery({ queryKey: ['ml-rev'], queryFn: () => apiRequest<ForecastRes>('/ml/forecast/revenue') });
  const { data: pricing } = useQuery({ queryKey: ['ml-pricing'], queryFn: () => apiRequest<{ note: string; items: { hotel_id: string; hotel_name: string; current_occupancy_pct: number; current_adr: number; recommended_rate: number; delta_percent: number; approval_status: string }[] }>('/ml/pricing/recommendations') });
  const { data: churn } = useQuery({ queryKey: ['ml-churn'], queryFn: () => apiRequest<{ total_customers: number; high_risk_count: number; customers: { customer_id: string; full_name: string; churn_probability: number; risk_tier: string; rfm_segment: string; predicted_clv: number; key_drivers: string[]; recommended_action: string }[] }>('/ml/churn-and-clv') });
  const { data: fraud } = useQuery({ queryKey: ['ml-fraud'], queryFn: () => apiRequest<{ scanned_bookings: number; alerts_count: number; alerts: { booking_id: string; reference_code: string; total_amount: number; anomaly_score: number; severity: string; reasons: string[] }[] }>('/ml/fraud-alerts') });
  const { data: sentiment } = useQuery({ queryKey: ['ml-sentiment'], queryFn: () => apiRequest<{ total_reviews: number; positive: number; neutral: number; negative: number; avg_sentiment_score: number; top_complaints: { keyword: string; mentions: number }[] }>('/ml/sentiment') });
  const { data: destIntel = [] } = useQuery({ queryKey: ['ml-dest'], queryFn: () => apiRequest<{ id: string; name: string; country: string; growth_index: number; demand_tier: string; rating: number; daily_budget: number }[]>('/ml/destination-intelligence') });

  const demandChartData = demand ? [...demand.history.map((h) => ({ period: h.period, actual: h.actual })), ...demand.forecast] : [];
  const revChartData = revenue ? [...revenue.history.map((h) => ({ period: h.period, actual: h.actual })), ...revenue.forecast] : [];

  const tabs = [
    ['forecast', 'Demand & Revenue'],
    ['pricing', 'Dynamic Pricing'],
    ['churn', 'Churn & CLV'],
    ['fraud', 'Fraud Detection'],
    ['sentiment', 'Sentiment NLP'],
    ['dest', 'Destination Intel'],
  ] as const;

  return (
    <div className="space-y-6">
      <PageHeader title="AI & Machine Learning Intelligence Hub" subtitle="Powered by Scikit-learn, Pandas & NumPy — explainable forecasts, anomaly detection, and advisory pricing." />

      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {tabs.map(([id, label]) => (
          <button
            key={id}
            onClick={() => setTab(id)}
            className={`px-3.5 py-1.5 rounded-lg text-sm font-medium transition ${tab === id ? 'bg-navy-900 text-white' : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'}`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === 'forecast' && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="ts-card p-5">
              <div className="flex justify-between items-center mb-2">
                <h3 className="text-sm font-semibold text-slate-900">Booking Demand Forecast (95% CI)</h3>
                {demand && <span className="text-[11px] font-medium text-tealbrand-700">Best: {demand.selected_model}</span>}
              </div>
              <ForecastBandChart data={demandChartData} />
            </div>
            <div className="ts-card p-5">
              <div className="flex justify-between items-center mb-2">
                <h3 className="text-sm font-semibold text-slate-900">Revenue Forecast (95% CI)</h3>
                {revenue && <span className="text-[11px] font-medium text-tealbrand-700">Best: {revenue.selected_model}</span>}
              </div>
              <ForecastBandChart data={revChartData} />
            </div>
          </div>
          {demand && (
            <div className="ts-card overflow-x-auto">
              <table className="w-full min-w-[500px]">
                <thead><tr><th className="ts-table-th">Model</th><th className="ts-table-th">MAE</th><th className="ts-table-th">RMSE</th><th className="ts-table-th">MAPE %</th></tr></thead>
                <tbody>
                  {demand.model_comparison.map((m) => (
                    <tr key={m.model}>
                      <td className="ts-table-td font-medium text-slate-900">{m.model}</td>
                      <td className="ts-table-td tabular-nums">{m.mae}</td>
                      <td className="ts-table-td tabular-nums font-semibold">{m.rmse}</td>
                      <td className="ts-table-td tabular-nums">{m.mape_pct}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {tab === 'pricing' && pricing && (
        <div className="space-y-4">
          <div className="rounded-lg border border-sky-200 bg-sky-50 px-4 py-2.5 text-xs text-sky-800">{pricing.note}</div>
          <div className="ts-card overflow-x-auto">
            <table className="w-full min-w-[650px]">
              <thead><tr><th className="ts-table-th">Hotel</th><th className="ts-table-th">Occupancy</th><th className="ts-table-th">Current ADR</th><th className="ts-table-th">Suggested Rate</th><th className="ts-table-th">Delta</th><th className="ts-table-th">Approval</th></tr></thead>
              <tbody>
                {pricing.items.map((p) => (
                  <tr key={p.hotel_id}>
                    <td className="ts-table-td font-medium text-slate-900">{p.hotel_name}</td>
                    <td className="ts-table-td tabular-nums">{p.current_occupancy_pct}%</td>
                    <td className="ts-table-td tabular-nums">${p.current_adr}</td>
                    <td className="ts-table-td tabular-nums font-semibold text-navy-900">${p.recommended_rate}</td>
                    <td className="ts-table-td tabular-nums">{p.delta_percent > 0 ? `+${p.delta_percent}%` : `${p.delta_percent}%`}</td>
                    <td className="ts-table-td"><StatusBadge status={p.approval_status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'churn' && churn && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <KpiCard label="Analyzed Customers" value={churn.total_customers} />
            <KpiCard label="High Churn Risk" value={churn.high_risk_count} subtext="RandomForest + KMeans RFM" />
          </div>
          <div className="ts-card overflow-x-auto">
            <table className="w-full min-w-[780px]">
              <thead><tr><th className="ts-table-th">Customer</th><th className="ts-table-th">RFM Segment</th><th className="ts-table-th">Churn Risk</th><th className="ts-table-th">Pred. CLV</th><th className="ts-table-th">Drivers & Action</th></tr></thead>
              <tbody>
                {churn.customers.map((c) => (
                  <tr key={c.customer_id}>
                    <td className="ts-table-td font-medium text-slate-900">{c.full_name}</td>
                    <td className="ts-table-td">{c.rfm_segment}</td>
                    <td className="ts-table-td"><StatusBadge status={c.risk_tier} /> <span className="ml-1 text-xs tabular-nums">{Math.round(c.churn_probability * 100)}%</span></td>
                    <td className="ts-table-td tabular-nums font-semibold">${c.predicted_clv.toLocaleString()}</td>
                    <td className="ts-table-td text-xs text-slate-600"><div>{c.key_drivers.join('; ')}</div><div className="text-tealbrand-700 font-medium mt-0.5">{c.recommended_action}</div></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'fraud' && fraud && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <KpiCard label="Bookings Scanned" value={fraud.scanned_bookings} />
            <KpiCard label="Open Anomaly Alerts" value={fraud.alerts_count} subtext="Rules + IsolationForest" />
          </div>
          <div className="ts-card overflow-x-auto">
            <table className="w-full min-w-[650px]">
              <thead><tr><th className="ts-table-th">Reference</th><th className="ts-table-th">Amount</th><th className="ts-table-th">Score</th><th className="ts-table-th">Severity</th><th className="ts-table-th">Explainable Reasons</th></tr></thead>
              <tbody>
                {fraud.alerts.map((a) => (
                  <tr key={a.booking_id}>
                    <td className="ts-table-td font-mono font-semibold text-navy-900">{a.reference_code}</td>
                    <td className="ts-table-td tabular-nums">${a.total_amount.toLocaleString()}</td>
                    <td className="ts-table-td tabular-nums">{a.anomaly_score}</td>
                    <td className="ts-table-td"><StatusBadge status={a.severity} /></td>
                    <td className="ts-table-td text-xs text-slate-600">{a.reasons.join(' · ')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'sentiment' && sentiment && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <KpiCard label="Total Reviews" value={sentiment.total_reviews} />
            <KpiCard label="Positive" value={sentiment.positive} />
            <KpiCard label="Neutral" value={sentiment.neutral} />
            <KpiCard label="Negative" value={sentiment.negative} />
          </div>
          <div className="ts-card p-5">
            <h3 className="text-sm font-semibold text-slate-900 mb-3">Top Complaint Keywords</h3>
            <div className="flex flex-wrap gap-2">
              {sentiment.top_complaints.length === 0 ? <p className="text-xs text-slate-500">No negative complaint clusters found.</p> : sentiment.top_complaints.map((c) => (
                <span key={c.keyword} className="rounded-full bg-rose-50 border border-rose-200 px-3 py-1 text-xs font-medium text-rose-700">{c.keyword} ({c.mentions})</span>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === 'dest' && (
        <div className="ts-card overflow-x-auto">
          <table className="w-full min-w-[600px]">
            <thead><tr><th className="ts-table-th">Destination</th><th className="ts-table-th">Country</th><th className="ts-table-th">Demand Tier</th><th className="ts-table-th">Growth Index</th><th className="ts-table-th">Rating</th><th className="ts-table-th">Daily Budget</th></tr></thead>
            <tbody>
              {destIntel.map((d) => (
                <tr key={d.id}>
                  <td className="ts-table-td font-medium text-slate-900">{d.name}</td>
                  <td className="ts-table-td">{d.country}</td>
                  <td className="ts-table-td"><span className="rounded-full bg-navy-50 text-navy-900 px-2.5 py-0.5 text-xs font-medium">{d.demand_tier}</span></td>
                  <td className="ts-table-td tabular-nums font-semibold">{d.growth_index}</td>
                  <td className="ts-table-td tabular-nums">{d.rating}</td>
                  <td className="ts-table-td tabular-nums">${d.daily_budget}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
