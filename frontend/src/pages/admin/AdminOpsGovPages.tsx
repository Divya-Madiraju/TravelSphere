import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Play, RefreshCw } from 'lucide-react';
import { apiRequest } from '../../api/client';
import { PageHeader, StatusBadge } from '../../components/ui';

export function AdminAutomationPage() {
  const qc = useQueryClient();
  const [banner, setBanner] = useState('');

  const { data: workflows = [] } = useQuery({ queryKey: ['auto-wfs'], queryFn: () => apiRequest<{ id: string; name: string; trigger_event: string; action_type: string; requires_approval: boolean; runs_count: number; is_active: boolean }[]>('/automation/workflows') });
  const { data: runs = [] } = useQuery({ queryKey: ['auto-runs'], queryFn: () => apiRequest<{ id: string; status: string; attempts: number; summary: string; executed_at: string }[]>('/automation/runs') });
  const { data: notifs = [] } = useQuery({ queryKey: ['auto-notifs'], queryFn: () => apiRequest<{ id: string; category: string; title: string; message: string; is_read: boolean }[]>('/automation/notifications') });

  const runWf = useMutation({
    mutationFn: ({ id, dry }: { id: string; dry: boolean }) => apiRequest<{ summary: string }>(`/automation/workflows/${id}/run?dry_run=${dry}`, { method: 'POST' }),
    onSuccess: (res) => {
      setBanner(res.summary);
      void qc.invalidateQueries({ queryKey: ['auto-wfs'] });
      void qc.invalidateQueries({ queryKey: ['auto-runs'] });
      void qc.invalidateQueries({ queryKey: ['auto-notifs'] });
    },
  });

  const scanMut = useMutation({
    mutationFn: () => apiRequest<{ alerts_created: number }>('/automation/scan-reminders', { method: 'POST' }),
    onSuccess: (res) => {
      setBanner(`Reminder scan complete: ${res.alerts_created} new alerts created.`);
      void qc.invalidateQueries({ queryKey: ['auto-notifs'] });
    },
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Business Automation & Notifications"
        subtitle="Configure automated booking, payment, and document expiry workflows with dry-run simulation and audit history."
        actions={<button className="ts-btn-primary" onClick={() => scanMut.mutate()}><RefreshCw className="h-4 w-4" /> Scan Reminders</button>}
      />
      {banner && <div className="rounded-lg border border-sky-200 bg-sky-50 px-4 py-2.5 text-sm text-sky-800">{banner}</div>}
      <div className="ts-card overflow-x-auto">
        <table className="w-full min-w-[680px]">
          <thead><tr><th className="ts-table-th">Workflow</th><th className="ts-table-th">Trigger</th><th className="ts-table-th">Action</th><th className="ts-table-th">Runs</th><th className="ts-table-th text-right">Execute</th></tr></thead>
          <tbody>
            {workflows.map((w) => (
              <tr key={w.id}>
                <td className="ts-table-td font-medium text-slate-900">{w.name}{w.requires_approval && <span className="ml-2 text-[10px] rounded bg-amber-50 text-amber-700 border border-amber-200 px-1.5 py-0.5">Approval</span>}</td>
                <td className="ts-table-td font-mono text-xs">{w.trigger_event}</td>
                <td className="ts-table-td text-xs">{w.action_type}</td>
                <td className="ts-table-td tabular-nums">{w.runs_count}</td>
                <td className="ts-table-td text-right space-x-1.5">
                  <button className="ts-btn-secondary !py-1 !px-2.5 !text-xs" onClick={() => runWf.mutate({ id: w.id, dry: true })}>Dry Run</button>
                  <button className="ts-btn-accent !py-1 !px-2.5 !text-xs" onClick={() => runWf.mutate({ id: w.id, dry: false })}><Play className="h-3 w-3" /> Run</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="ts-card p-5 space-y-2.5">
          <h3 className="text-sm font-semibold text-slate-900">Recent Notifications ({notifs.length})</h3>
          {notifs.slice(0, 8).map((n) => (
            <div key={n.id} className="border border-slate-200 rounded-lg p-3 text-xs">
              <div className="flex justify-between font-semibold text-slate-900"><span>{n.title}</span><span className="uppercase text-[10px] text-slate-400">{n.category}</span></div>
              <p className="text-slate-600 mt-0.5">{n.message}</p>
            </div>
          ))}
        </div>
        <div className="ts-card p-5 space-y-2.5">
          <h3 className="text-sm font-semibold text-slate-900">Execution History</h3>
          {runs.slice(0, 8).map((r) => (
            <div key={r.id} className="border border-slate-200 rounded-lg p-3 flex justify-between items-center text-xs gap-2">
              <span className="text-slate-700">{r.summary}</span>
              <StatusBadge status={r.status} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function AdminAuditPage() {
  const { data: logs = [] } = useQuery({ queryKey: ['audit-logs'], queryFn: () => apiRequest<{ id: string; action: string; resource_type: string; resource_id?: string; actor_email?: string; summary?: string; created_at: string }[]>('/system/audit-logs') });
  const { data: agencies = [] } = useQuery({ queryKey: ['org-agencies'], queryFn: () => apiRequest<{ id: string; name: string; code: string; commission_rate: number }[]>('/organizations/agencies') });
  const { data: branches = [] } = useQuery({ queryKey: ['org-branches'], queryFn: () => apiRequest<{ id: string; name: string; code: string; city: string; country: string; is_headquarters: boolean }[]>('/organizations/branches') });

  return (
    <div className="space-y-6">
      <PageHeader title="Security, Agencies & Audit Logs" subtitle="Immutable audit trail, multi-tenant agencies, and branch offices." />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="ts-card p-5 space-y-2">
          <h3 className="text-sm font-semibold text-slate-900">Agencies ({agencies.length})</h3>
          {agencies.map((a) => (
            <div key={a.id} className="border border-slate-200 rounded-lg p-3 flex justify-between text-xs">
              <span><strong>{a.name}</strong> ({a.code})</span><span className="tabular-nums">{a.commission_rate}% comm.</span>
            </div>
          ))}
        </div>
        <div className="ts-card p-5 space-y-2">
          <h3 className="text-sm font-semibold text-slate-900">Branches ({branches.length})</h3>
          {branches.map((b) => (
            <div key={b.id} className="border border-slate-200 rounded-lg p-3 flex justify-between text-xs">
              <span><strong>{b.name}</strong> ({b.code}){b.is_headquarters ? ' · HQ' : ''}</span><span>{b.city}, {b.country}</span>
            </div>
          ))}
        </div>
      </div>
      <div className="ts-card overflow-x-auto">
        <div className="px-4 py-3 border-b border-slate-200 font-semibold text-sm text-slate-900">Security Audit Trail</div>
        <table className="w-full min-w-[700px]">
          <thead><tr><th className="ts-table-th">Action</th><th className="ts-table-th">Resource</th><th className="ts-table-th">Actor</th><th className="ts-table-th">Summary</th><th className="ts-table-th">Timestamp</th></tr></thead>
          <tbody>
            {logs.slice(0, 25).map((l) => (
              <tr key={l.id}>
                <td className="ts-table-td font-mono text-xs font-semibold text-navy-900">{l.action}</td>
                <td className="ts-table-td text-xs">{l.resource_type}</td>
                <td className="ts-table-td text-xs">{l.actor_email || 'system'}</td>
                <td className="ts-table-td text-xs text-slate-600">{l.summary || '—'}</td>
                <td className="ts-table-td text-xs text-slate-500">{l.created_at.slice(0, 19)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
