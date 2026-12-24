import React from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiRequest } from '../../api/client';
import { PageHeader, StatusBadge } from '../../components/ui';

export function AdminEnterprisePage() {
  const qc = useQueryClient();
  const { data: corporate = [] } = useQuery({ queryKey: ['ent-corp'], queryFn: () => apiRequest<{ id: string; company_name: string; account_code: string; annual_budget: number; spent_amount: number; policy_max_hotel_nightly: number; policy_max_flight_fare: number }[]>('/enterprise/corporate') });
  const { data: approvals = [] } = useQuery({ queryKey: ['ent-approvals'], queryFn: () => apiRequest<{ id: string; requester_name: string; request_type: string; amount: number; reason: string; status: string }[]>('/enterprise/approvals') });
  const { data: groups = [] } = useQuery({ queryKey: ['ent-groups'], queryFn: () => apiRequest<{ id: string; name: string; destination: string; headcount: number; group_discount_pct: number; estimated_total: number; status: string }[]>('/enterprise/groups') });
  const { data: campaigns = [] } = useQuery({ queryKey: ['ent-camps'], queryFn: () => apiRequest<{ id: string; name: string; channel: string; budget: number; conversions: number; revenue_attributed: number }[]>('/enterprise/campaigns') });
  const { data: vouchers = [] } = useQuery({ queryKey: ['ent-vouch'], queryFn: () => apiRequest<{ id: string; code: string; discount_value: number; is_percent: boolean; times_redeemed: number; max_redemptions: number }[]>('/enterprise/vouchers') });
  const { data: franchises = [] } = useQuery({ queryKey: ['ent-fran'], queryFn: () => apiRequest<{ id: string; name: string; region: string; owner_name: string; royalty_percent: number; revenue_ytd: number }[]>('/enterprise/franchises') });
  const { data: budgets = [] } = useQuery({ queryKey: ['ent-bud'], queryFn: () => apiRequest<{ id: string; name: string; fiscal_year: number; department: string; allocated_amount: number; actual_amount: number; utilization_pct: number }[]>('/enterprise/budgets') });
  const { data: compliance = [] } = useQuery({ queryKey: ['ent-comp'], queryFn: () => apiRequest<{ id: string; title: string; framework: string; owner: string; status: string }[]>('/enterprise/compliance') });

  const decide = useMutation({
    mutationFn: ({ id, decision }: { id: string; decision: 'approved' | 'rejected' }) =>
      apiRequest(`/enterprise/approvals/${id}?decision=${decision}`, { method: 'PATCH' }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ['ent-approvals'] }),
  });

  return (
    <div className="space-y-6">
      <PageHeader title="Corporate & Enterprise Suite" subtitle="Corporate accounts, approval queues, group trips, marketing campaigns, vouchers, franchises, budgets, and compliance." />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="ts-card p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-900">Corporate Accounts & Travel Policies</h3>
          {corporate.map((c) => (
            <div key={c.id} className="border border-slate-200 rounded-lg p-3 text-xs">
              <div className="flex justify-between font-semibold text-slate-900"><span>{c.company_name} ({c.account_code})</span><span className="tabular-nums">${c.spent_amount.toLocaleString()} / ${c.annual_budget.toLocaleString()}</span></div>
              <p className="text-slate-500 mt-1">Max hotel: ${c.policy_max_hotel_nightly}/night · Max flight: ${c.policy_max_flight_fare}</p>
            </div>
          ))}
        </div>
        <div className="ts-card p-5 space-y-3">
          <h3 className="text-sm font-semibold text-slate-900">Approval Queue</h3>
          {approvals.map((a) => (
            <div key={a.id} className="border border-slate-200 rounded-lg p-3 flex justify-between items-center text-xs gap-2">
              <div><p className="font-semibold text-slate-900">{a.requester_name} · ${a.amount.toLocaleString()}</p><p className="text-slate-500">{a.reason}</p></div>
              <div className="flex items-center gap-1.5">
                <StatusBadge status={a.status} />
                {a.status === 'pending' && (
                  <>
                    <button className="ts-btn-accent !py-1 !px-2 !text-[11px]" onClick={() => decide.mutate({ id: a.id, decision: 'approved' })}>Approve</button>
                    <button className="ts-btn-secondary !py-1 !px-2 !text-[11px]" onClick={() => decide.mutate({ id: a.id, decision: 'rejected' })}>Reject</button>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
        <div className="ts-card p-5 space-y-2.5">
          <h3 className="text-sm font-semibold text-slate-900">Group Trips & Marketing Campaigns</h3>
          {groups.map((g) => (
            <div key={g.id} className="border border-slate-200 rounded-lg p-3 text-xs flex justify-between">
              <span><strong>{g.name}</strong> ({g.destination}, {g.headcount} pax)</span>
              <span className="tabular-nums">${g.estimated_total.toLocaleString()}</span>
            </div>
          ))}
          {campaigns.map((m) => (
            <div key={m.id} className="border border-slate-200 rounded-lg p-3 text-xs flex justify-between">
              <span><strong>{m.name}</strong> ({m.channel}, {m.conversions} conv.)</span>
              <span className="tabular-nums text-emerald-700 font-semibold">${m.revenue_attributed.toLocaleString()}</span>
            </div>
          ))}
        </div>
        <div className="ts-card p-5 space-y-2.5">
          <h3 className="text-sm font-semibold text-slate-900">Vouchers, Franchises, Budgets & Compliance</h3>
          {vouchers.map((v) => (
            <div key={v.id} className="border border-slate-200 rounded-lg p-2.5 text-xs flex justify-between">
              <span className="font-mono font-semibold text-navy-900">{v.code}</span>
              <span>{v.discount_value}{v.is_percent ? '%' : '$'} off · {v.times_redeemed}/{v.max_redemptions} used</span>
            </div>
          ))}
          {franchises.map((f) => (
            <div key={f.id} className="border border-slate-200 rounded-lg p-2.5 text-xs flex justify-between">
              <span><strong>{f.name}</strong> ({f.region})</span>
              <span className="tabular-nums">${f.revenue_ytd.toLocaleString()} YTD</span>
            </div>
          ))}
          {budgets.map((b) => (
            <div key={b.id} className="border border-slate-200 rounded-lg p-2.5 text-xs flex justify-between">
              <span><strong>{b.name}</strong> FY{b.fiscal_year}</span>
              <span className="tabular-nums">{b.utilization_pct}% used</span>
            </div>
          ))}
          {compliance.map((c) => (
            <div key={c.id} className="border border-slate-200 rounded-lg p-2.5 text-xs flex justify-between items-center">
              <span><strong>{c.title}</strong> ({c.framework})</span>
              <StatusBadge status={c.status} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
