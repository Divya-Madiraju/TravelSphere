import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiRequest } from '../../api/client';
import type { Booking } from '../../types';
import { EmptyState, ErrorBanner, LoadingState, PageHeader, SandboxTag, StatusBadge } from '../../components/ui';

export function MyBookingsPage() {
  const qc = useQueryClient();
  const [feedback, setFeedback] = useState('');
  const [error, setError] = useState('');

  const { data, isLoading } = useQuery({
    queryKey: ['my-bookings'],
    queryFn: () => apiRequest<{ items: Booking[]; total: number }>('/bookings?page_size=50'),
  });

  const payMut = useMutation({
    mutationFn: (b: Booking) =>
      apiRequest('/finance/payments/charge', {
        method: 'POST',
        body: JSON.stringify({
          booking_id: b.id,
          amount: Math.max(0.01, b.total_amount - b.paid_amount),
          payment_token: 'tok_sandbox_ok',
        }),
      }),
    onSuccess: () => {
      setError('');
      setFeedback('Sandbox payment succeeded — booking confirmed and invoice generated.');
      void qc.invalidateQueries({ queryKey: ['my-bookings'] });
    },
    onError: (e) => setError(e instanceof Error ? e.message : 'Payment failed'),
  });

  const cancelMut = useMutation({
    mutationFn: (id: string) => apiRequest(`/bookings/${id}/cancel`, { method: 'POST', body: JSON.stringify({ reason: 'Cancelled by traveller' }) }),
    onSuccess: () => {
      setError('');
      setFeedback('Booking cancelled and inventory released.');
      void qc.invalidateQueries({ queryKey: ['my-bookings'] });
    },
    onError: (e) => setError(e instanceof Error ? e.message : 'Cancellation failed'),
  });

  const bookings = data?.items || [];

  return (
    <div>
      <PageHeader title="My Bookings" subtitle="Track reservation statuses, complete sandbox payments, or cancel with instant policy calculation." />
      {feedback && <div className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{feedback}</div>}
      {error && <div className="mb-4"><ErrorBanner message={error} /></div>}
      {isLoading ? (
        <LoadingState />
      ) : bookings.length === 0 ? (
        <EmptyState title="No bookings yet" description="Book a hotel, flight, or tour package to see it here." />
      ) : (
        <div className="space-y-4">
          {bookings.map((b) => (
            <div key={b.id} className="ts-card p-5">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-slate-100">
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-mono text-sm font-semibold text-navy-900">{b.reference_code}</span>
                    <StatusBadge status={b.status} />
                    <SandboxTag show={b.is_sandbox} />
                  </div>
                  <p className="text-xs text-slate-500 mt-1 capitalize">{b.booking_type} booking · Created {new Date(b.created_at).toLocaleDateString()}</p>
                </div>
                <div className="text-left sm:text-right">
                  <p className="text-lg font-semibold text-slate-900 tabular-nums">${b.total_amount.toLocaleString()}</p>
                  <p className="text-xs text-slate-500 tabular-nums">Paid: ${b.paid_amount.toLocaleString()} {b.refunded_amount > 0 ? `· Refunded: $${b.refunded_amount}` : ''}</p>
                </div>
              </div>
              <div className="py-3 space-y-1">
                {b.items.map((item) => (
                  <div key={item.id} className="flex items-center justify-between text-sm text-slate-700">
                    <span>{item.quantity}× {item.title} <span className="text-xs text-slate-400 uppercase">({item.service_type})</span></span>
                    <span className="tabular-nums font-medium">${item.total_price.toLocaleString()}</span>
                  </div>
                ))}
              </div>
              <div className="flex flex-wrap gap-2 pt-2">
                {['pending', 'payment_pending'].includes(b.status) && b.total_amount > b.paid_amount && (
                  <button className="ts-btn-accent !py-1.5 !text-xs" disabled={payMut.isPending} onClick={() => payMut.mutate(b)}>
                    Pay ${(b.total_amount - b.paid_amount).toFixed(2)} (Sandbox)
                  </button>
                )}
                {['pending', 'payment_pending', 'confirmed'].includes(b.status) && (
                  <button className="ts-btn-secondary !py-1.5 !text-xs !text-rose-700" disabled={cancelMut.isPending} onClick={() => cancelMut.mutate(b.id)}>
                    Cancel Booking
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
