import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiRequest } from '../../api/client';
import type { Booking } from '../../types';
import { LoadingState, PageHeader, SandboxTag, StatusBadge } from '../../components/ui';

export function AdminBookingsPage() {
  const qc = useQueryClient();
  const [statusFilter, setStatusFilter] = useState('');
  const [q, setQ] = useState('');

  const { data, isLoading } = useQuery({
    queryKey: ['admin-bookings', statusFilter, q],
    queryFn: () => {
      const p = new URLSearchParams({ page_size: '50' });
      if (statusFilter) p.set('status', statusFilter);
      if (q) p.set('q', q);
      return apiRequest<{ items: Booking[]; total: number }>(`/bookings?${p.toString()}`);
    },
  });

  const actionMut = useMutation({
    mutationFn: ({ id, act }: { id: string; act: 'confirm' | 'cancel' | 'complete' }) =>
      apiRequest(`/bookings/${id}/${act}`, { method: 'POST', body: JSON.stringify({ reason: `Admin ${act}` }) }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ['admin-bookings'] }),
  });

  return (
    <div className="space-y-5">
      <PageHeader title="Booking Operations" subtitle="Centralized multi-service booking ledger with confirm, cancel, and complete workflows." />
      <div className="ts-card p-4 flex flex-col sm:flex-row gap-3">
        <input className="ts-input sm:max-w-xs" placeholder="Search booking reference…" value={q} onChange={(e) => setQ(e.target.value)} />
        <select className="ts-input sm:w-48" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All Statuses</option>
          <option value="pending">Pending</option>
          <option value="confirmed">Confirmed</option>
          <option value="completed">Completed</option>
          <option value="cancelled">Cancelled</option>
          <option value="refunded">Refunded</option>
        </select>
      </div>
      {isLoading ? <LoadingState /> : (
        <div className="ts-card overflow-x-auto">
          <table className="w-full min-w-[780px]">
            <thead><tr><th className="ts-table-th">Reference</th><th className="ts-table-th">Type</th><th className="ts-table-th">Total</th><th className="ts-table-th">Paid</th><th className="ts-table-th">Status</th><th className="ts-table-th">Start</th><th className="ts-table-th text-right">Actions</th></tr></thead>
            <tbody>
              {(data?.items || []).map((b) => (
                <tr key={b.id}>
                  <td className="ts-table-td font-mono font-semibold text-navy-900">{b.reference_code} <div className="mt-0.5"><SandboxTag show={b.is_sandbox} /></div></td>
                  <td className="ts-table-td capitalize">{b.booking_type}</td>
                  <td className="ts-table-td tabular-nums font-semibold">${b.total_amount.toLocaleString()}</td>
                  <td className="ts-table-td tabular-nums">${b.paid_amount.toLocaleString()}</td>
                  <td className="ts-table-td"><StatusBadge status={b.status} /></td>
                  <td className="ts-table-td text-xs">{b.travel_start_date || '—'}</td>
                  <td className="ts-table-td text-right space-x-1.5">
                    {b.status === 'pending' && <button className="ts-btn-accent !py-1 !px-2.5 !text-xs" onClick={() => actionMut.mutate({ id: b.id, act: 'confirm' })}>Confirm</button>}
                    {b.status === 'confirmed' && <button className="ts-btn-secondary !py-1 !px-2.5 !text-xs" onClick={() => actionMut.mutate({ id: b.id, act: 'complete' })}>Complete</button>}
                    {['pending', 'confirmed'].includes(b.status) && <button className="ts-btn-secondary !py-1 !px-2.5 !text-xs !text-rose-700" onClick={() => actionMut.mutate({ id: b.id, act: 'cancel' })}>Cancel</button>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
