import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiRequest } from '../../api/client';
import { KpiCard, PageHeader, SandboxTag, StatusBadge } from '../../components/ui';

export function AdminFinancePage() {
  const { data: summary } = useQuery({
    queryKey: ['fin-summary'],
    queryFn: () => apiRequest<{ gross_revenue: number; total_refunds: number; net_revenue: number; total_expenses: number; total_commissions: number; outstanding_receivables: number; net_profit: number; profit_margin_pct: number }>('/finance/summary'),
  });
  const { data: payments = [] } = useQuery({
    queryKey: ['fin-payments'],
    queryFn: () => apiRequest<{ id: string; transaction_ref: string; amount: number; currency: string; provider: string; status: string; is_sandbox: boolean }[]>('/finance/payments'),
  });
  const { data: expenses = [] } = useQuery({
    queryKey: ['fin-expenses'],
    queryFn: () => apiRequest<{ id: string; category: string; vendor: string; amount: number; expense_date: string; status: string }[]>('/finance/expenses'),
  });
  const { data: invoices = [] } = useQuery({
    queryKey: ['fin-invoices'],
    queryFn: () => apiRequest<{ id: string; invoice_number: string; total_amount: number; issue_date: string; status: string }[]>('/finance/invoices'),
  });

  return (
    <div className="space-y-6">
      <PageHeader title="Payment & Financial Management" subtitle="P&L summary, tokenized payment history (zero raw cards), invoices, and operating expenses." />
      {summary && (
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
          <KpiCard label="Net Revenue" value={`$${summary.net_revenue.toLocaleString()}`} subtext={`Refunds: $${summary.total_refunds.toLocaleString()}`} />
          <KpiCard label="Operating Expenses" value={`$${summary.total_expenses.toLocaleString()}`} subtext={`Commissions: $${summary.total_commissions.toLocaleString()}`} />
          <KpiCard label="Net Profit" value={`$${summary.net_profit.toLocaleString()}`} subtext={`Margin: ${summary.profit_margin_pct}%`} />
          <KpiCard label="Receivables Due" value={`$${summary.outstanding_receivables.toLocaleString()}`} />
        </div>
      )}
      <div className="ts-card overflow-x-auto">
        <div className="px-4 py-3 border-b border-slate-200 font-semibold text-sm text-slate-900">Recent Payments</div>
        <table className="w-full min-w-[680px]">
          <thead><tr><th className="ts-table-th">Transaction Ref</th><th className="ts-table-th">Provider</th><th className="ts-table-th">Amount</th><th className="ts-table-th">Status</th><th className="ts-table-th">Mode</th></tr></thead>
          <tbody>
            {payments.slice(0, 12).map((p) => (
              <tr key={p.id}>
                <td className="ts-table-td font-mono text-xs font-semibold text-navy-900">{p.transaction_ref}</td>
                <td className="ts-table-td capitalize">{p.provider}</td>
                <td className="ts-table-td tabular-nums font-semibold">${p.amount.toLocaleString()} {p.currency}</td>
                <td className="ts-table-td"><StatusBadge status={p.status} /></td>
                <td className="ts-table-td"><SandboxTag show={p.is_sandbox} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="ts-card p-5 space-y-2">
          <h3 className="text-sm font-semibold text-slate-900">Expenses</h3>
          {expenses.map((e) => (
            <div key={e.id} className="flex justify-between text-xs border border-slate-200 rounded-lg px-3 py-2">
              <div><span className="font-semibold capitalize">{e.category}</span> · {e.vendor} ({e.expense_date})</div>
              <span className="tabular-nums font-semibold text-rose-700">-${e.amount.toLocaleString()}</span>
            </div>
          ))}
        </div>
        <div className="ts-card p-5 space-y-2">
          <h3 className="text-sm font-semibold text-slate-900">Invoices</h3>
          {invoices.slice(0, 8).map((inv) => (
            <div key={inv.id} className="flex justify-between items-center text-xs border border-slate-200 rounded-lg px-3 py-2">
              <div><span className="font-mono font-semibold">{inv.invoice_number}</span> · {inv.issue_date}</div>
              <div className="flex items-center gap-2"><span className="tabular-nums font-semibold">${inv.total_amount.toLocaleString()}</span><StatusBadge status={inv.status} /></div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
