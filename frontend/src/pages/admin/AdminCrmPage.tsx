import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiRequest } from '../../api/client';
import type { Customer } from '../../types';
import { PageHeader, StatusBadge } from '../../components/ui';

export function AdminCrmPage() {
  const qc = useQueryClient();
  const [segment, setSegment] = useState('');
  const { data: customers = [] } = useQuery({
    queryKey: ['crm-customers', segment],
    queryFn: () => apiRequest<Customer[]>(`/crm/customers${segment ? `?segment=${segment}` : ''}`),
  });
  const { data: inquiries = [] } = useQuery({
    queryKey: ['crm-inquiries'],
    queryFn: () => apiRequest<{ id: string; name: string; destination: string; budget_estimate: number; status: string; follow_up_date?: string }[]>('/crm/inquiries'),
  });
  const { data: tickets = [] } = useQuery({
    queryKey: ['crm-tickets'],
    queryFn: () => apiRequest<{ id: string; subject: string; ticket_type: string; priority: string; status: string }[]>('/crm/tickets'),
  });

  const resolveTicket = useMutation({
    mutationFn: (id: string) => apiRequest(`/crm/tickets/${id}`, { method: 'PATCH', body: JSON.stringify({ status: 'resolved', resolution_notes: 'Resolved by ops team' }) }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ['crm-tickets'] }),
  });

  return (
    <div className="space-y-6">
      <PageHeader title="Travel CRM & Customer Intelligence" subtitle="Manage traveller profiles, segmentation, inquiries, follow-ups, and support tickets." />
      <div className="flex gap-2 flex-wrap">
        {['', 'vip', 'corporate', 'family', 'leisure', 'at_risk'].map((seg) => (
          <button key={seg || 'all'} onClick={() => setSegment(seg)} className={`px-3 py-1.5 rounded-lg text-xs font-medium capitalize ${segment === seg ? 'bg-navy-900 text-white' : 'bg-white border border-slate-200 text-slate-700'}`}>
            {seg ? seg.replace('_', ' ') : 'All Segments'}
          </button>
        ))}
      </div>
      <div className="ts-card overflow-x-auto">
        <table className="w-full min-w-[700px]">
          <thead><tr><th className="ts-table-th">Customer</th><th className="ts-table-th">Segment</th><th className="ts-table-th">Bookings</th><th className="ts-table-th">Total Spend</th><th className="ts-table-th">Cancels</th><th className="ts-table-th">Satisfaction</th></tr></thead>
          <tbody>
            {customers.map((c) => (
              <tr key={c.id}>
                <td className="ts-table-td"><div className="font-medium text-slate-900">{c.full_name}</div><div className="text-xs text-slate-500">{c.email}</div></td>
                <td className="ts-table-td"><StatusBadge status={c.segment} /></td>
                <td className="ts-table-td tabular-nums">{c.total_bookings}</td>
                <td className="ts-table-td tabular-nums font-semibold">${c.total_spend.toLocaleString()}</td>
                <td className="ts-table-td tabular-nums">{c.cancellation_count}</td>
                <td className="ts-table-td tabular-nums">{c.satisfaction_score} / 5</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="ts-card p-5 space-y-2.5">
          <h3 className="text-sm font-semibold text-slate-900">Travel Inquiries</h3>
          {inquiries.map((inq) => (
            <div key={inq.id} className="border border-slate-200 rounded-lg p-3 flex justify-between items-center text-xs">
              <div><p className="font-semibold text-slate-900">{inq.name} — {inq.destination}</p><p className="text-slate-500">Est. ${inq.budget_estimate.toLocaleString()} · Follow up: {inq.follow_up_date || 'Unscheduled'}</p></div>
              <StatusBadge status={inq.status} />
            </div>
          ))}
        </div>
        <div className="ts-card p-5 space-y-2.5">
          <h3 className="text-sm font-semibold text-slate-900">Support Tickets</h3>
          {tickets.map((t) => (
            <div key={t.id} className="border border-slate-200 rounded-lg p-3 flex justify-between items-center text-xs gap-2">
              <div><p className="font-semibold text-slate-900">{t.subject}</p><p className="text-slate-500 capitalize">{t.ticket_type} · {t.priority}</p></div>
              <div className="flex items-center gap-2">
                <StatusBadge status={t.status} />
                {t.status !== 'resolved' && <button className="ts-btn-secondary !py-1 !px-2 !text-[11px]" onClick={() => resolveTicket.mutate(t.id)}>Resolve</button>}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
