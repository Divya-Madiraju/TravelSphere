import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Download } from 'lucide-react';
import { apiRequest, downloadBlob } from '../../api/client';
import { KpiCard, PageHeader } from '../../components/ui';
import { SimpleBarChart } from '../../components/charts';

export function AnalyticsBiPage() {
  const { data: agents = [] } = useQuery({
    queryKey: ['bi-agents'],
    queryFn: () => apiRequest<{ id: string; name: string; role_title: string; sales_total: number; estimated_commission: number }[]>('/analytics/agents'),
  });
  const { data: fin } = useQuery({
    queryKey: ['bi-fin'],
    queryFn: () => apiRequest<{ cash_inflow: number; cash_outflow: number; net_cash_flow: number; expenses_by_category: Record<string, number> }>('/analytics/financial'),
  });
  const { data: tours } = useQuery({
    queryKey: ['bi-tours'],
    queryFn: () => apiRequest<{ total_packages: number; avg_price: number; avg_rating: number; by_category: Record<string, number> }>('/analytics/tours'),
  });

  const expData = fin ? Object.entries(fin.expenses_by_category).map(([category, amount]) => ({ category, amount })) : [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Business Intelligence & Report Exports"
        subtitle="Agent performance, cash flow breakdowns, tour analytics, and downloadable CSV, Excel, and PDF reports."
        actions={
          <div className="flex flex-wrap gap-2">
            <button className="ts-btn-secondary !text-xs" onClick={() => void downloadBlob('/reports/export?report_type=bookings&fmt=csv', 'bookings.csv')}><Download className="h-3.5 w-3.5" /> Bookings CSV</button>
            <button className="ts-btn-secondary !text-xs" onClick={() => void downloadBlob('/reports/export?report_type=bookings&fmt=xlsx', 'bookings.xlsx')}><Download className="h-3.5 w-3.5" /> Bookings Excel</button>
            <button className="ts-btn-primary !text-xs" onClick={() => void downloadBlob('/reports/export?report_type=finance&fmt=pdf', 'finance.pdf')}><Download className="h-3.5 w-3.5" /> Finance PDF</button>
          </div>
        }
      />

      {fin && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <KpiCard label="Cash Inflow" value={`$${fin.cash_inflow.toLocaleString()}`} />
          <KpiCard label="Cash Outflow" value={`$${fin.cash_outflow.toLocaleString()}`} />
          <KpiCard label="Net Cash Flow" value={`$${fin.net_cash_flow.toLocaleString()}`} subtext={tours ? `${tours.total_packages} active tour packages` : ''} />
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="ts-card p-5">
          <h3 className="text-sm font-semibold text-slate-900 mb-3">Expenses by Category</h3>
          {expData.length > 0 ? <SimpleBarChart data={expData} xKey="category" yKey="amount" label="Expense ($)" color="#0F2942" /> : <p className="text-xs text-slate-400">No expenses logged.</p>}
        </div>
        <div className="ts-card p-5">
          <h3 className="text-sm font-semibold text-slate-900 mb-3">Agent Sales Performance</h3>
          <SimpleBarChart data={agents} xKey="name" yKey="sales_total" label="Sales ($)" color="#0D9488" />
        </div>
      </div>

      <div className="ts-card overflow-x-auto">
        <table className="w-full min-w-[600px]">
          <thead><tr><th className="ts-table-th">Agent</th><th className="ts-table-th">Role</th><th className="ts-table-th">Sales Total</th><th className="ts-table-th">Est. Commission</th></tr></thead>
          <tbody>
            {agents.map((a) => (
              <tr key={a.id}>
                <td className="ts-table-td font-medium text-slate-900">{a.name}</td>
                <td className="ts-table-td">{a.role_title}</td>
                <td className="ts-table-td tabular-nums">${a.sales_total.toLocaleString()}</td>
                <td className="ts-table-td tabular-nums font-semibold text-emerald-700">${a.estimated_commission.toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
