import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Download } from 'lucide-react';
import { apiRequest, downloadBlob } from '../../api/client';
import { EmptyState, LoadingState, PageHeader, SandboxTag, StatusBadge } from '../../components/ui';

export function TravellerPaymentsPage() {
  const { data: payments = [], isLoading } = useQuery({
    queryKey: ['my-payments'],
    queryFn: () => apiRequest<{ id: string; transaction_ref: string; provider: string; amount: number; currency: string; status: string; paid_at?: string; is_sandbox: boolean }[]>('/finance/payments'),
  });
  const { data: invoices = [] } = useQuery({
    queryKey: ['my-invoices'],
    queryFn: () => apiRequest<{ id: string; invoice_number: string; issue_date: string; total_amount: number; status: string }[]>('/finance/invoices'),
  });

  return (
    <div className="space-y-6">
      <PageHeader title="Payment & Invoice History" subtitle="Review tokenized sandbox transactions and download PDF invoices." />
      {isLoading ? <LoadingState /> : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="ts-card p-5 space-y-3">
            <h3 className="text-sm font-semibold text-slate-900">Transactions ({payments.length})</h3>
            {payments.length === 0 ? <EmptyState title="No payments yet" description="Completed payments appear here." /> : payments.map((p) => (
              <div key={p.id} className="border border-slate-200 rounded-lg p-3.5 flex justify-between items-center text-xs">
                <div>
                  <p className="font-mono font-semibold text-navy-900">{p.transaction_ref}</p>
                  <p className="text-slate-500 capitalize">{p.provider} · {p.paid_at ? p.paid_at.slice(0, 10) : '—'}</p>
                  <div className="mt-1"><SandboxTag show={p.is_sandbox} /></div>
                </div>
                <div className="text-right space-y-1">
                  <p className="text-sm font-semibold tabular-nums">${p.amount.toLocaleString()} {p.currency}</p>
                  <StatusBadge status={p.status} />
                </div>
              </div>
            ))}
          </div>
          <div className="ts-card p-5 space-y-3">
            <h3 className="text-sm font-semibold text-slate-900">Invoices ({invoices.length})</h3>
            {invoices.length === 0 ? <EmptyState title="No invoices yet" description="Invoices generate automatically on payment." /> : invoices.map((inv) => (
              <div key={inv.id} className="border border-slate-200 rounded-lg p-3.5 flex justify-between items-center text-xs">
                <div>
                  <p className="font-mono font-semibold text-navy-900">{inv.invoice_number}</p>
                  <p className="text-slate-500">Issued {inv.issue_date} · ${inv.total_amount.toLocaleString()}</p>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={inv.status} />
                  <button className="ts-btn-secondary !py-1 !px-2 !text-[11px]" onClick={() => void downloadBlob(`/invoice-exports/${inv.id}/pdf`, `${inv.invoice_number}.pdf`)}>
                    <Download className="h-3 w-3" /> PDF
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
