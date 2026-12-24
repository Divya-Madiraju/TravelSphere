import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { apiRequest } from '../../api/client';
import { PageHeader, StatusBadge } from '../../components/ui';

export function AdminSuppliersPage() {
  const { data: comparison = [] } = useQuery({
    queryKey: ['supplier-comp'],
    queryFn: () => apiRequest<{ id: string; name: string; supplier_type: string; rating: number; reliability_score: number; commission_rate: number; composite_score: number }[]>('/suppliers/comparison'),
  });
  const { data: contracts = [] } = useQuery({
    queryKey: ['supplier-contracts'],
    queryFn: () => apiRequest<{ id: string; contract_code: string; start_date: string; end_date: string; commission_percent: number; payment_terms: string; status: string }[]>('/suppliers/contracts'),
  });

  return (
    <div className="space-y-6">
      <PageHeader title="Suppliers & Partner Management" subtitle="Ranked supplier comparison by reliability, rating, and commission terms alongside active contracts." />
      <div className="ts-card overflow-x-auto">
        <table className="w-full min-w-[680px]">
          <thead><tr><th className="ts-table-th">Supplier</th><th className="ts-table-th">Type</th><th className="ts-table-th">Rating</th><th className="ts-table-th">Reliability</th><th className="ts-table-th">Commission</th><th className="ts-table-th">Composite Score</th></tr></thead>
          <tbody>
            {comparison.map((s) => (
              <tr key={s.id}>
                <td className="ts-table-td font-medium text-slate-900">{s.name}</td>
                <td className="ts-table-td capitalize">{s.supplier_type.replace('_', ' ')}</td>
                <td className="ts-table-td tabular-nums">{s.rating}</td>
                <td className="ts-table-td tabular-nums">{s.reliability_score}%</td>
                <td className="ts-table-td tabular-nums">{s.commission_rate}%</td>
                <td className="ts-table-td tabular-nums font-semibold text-navy-900">{s.composite_score}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="ts-card p-5">
        <h3 className="text-sm font-semibold text-slate-900 mb-3">Partner Contracts</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {contracts.map((c) => (
            <div key={c.id} className="border border-slate-200 rounded-lg p-3.5 flex justify-between items-center text-xs">
              <div><p className="font-mono font-semibold text-navy-900">{c.contract_code}</p><p className="text-slate-500">{c.start_date} → {c.end_date} · {c.commission_percent}% · {c.payment_terms}</p></div>
              <StatusBadge status={c.status} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
