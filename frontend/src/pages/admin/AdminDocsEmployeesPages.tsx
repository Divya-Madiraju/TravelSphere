import React from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiRequest } from '../../api/client';
import { PageHeader, StatusBadge } from '../../components/ui';

export function AdminDocumentsPage() {
  const qc = useQueryClient();
  const { data: docs = [] } = useQuery({ queryKey: ['adm-docs'], queryFn: () => apiRequest<{ id: string; document_type: string; document_number_masked: string; issuing_country?: string; expiry_date?: string; status: string }[]>('/documents') });
  const { data: visas = [] } = useQuery({ queryKey: ['adm-visas'], queryFn: () => apiRequest<{ id: string; applicant_name: string; destination_country: string; visa_type: string; status: string; service_fee: number }[]>('/documents/visas') });

  const updVisa = useMutation({
    mutationFn: ({ id, st }: { id: string; st: string }) => apiRequest(`/documents/visas/${id}/status?new_status=${st}`, { method: 'PATCH' }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ['adm-visas'] }),
  });

  return (
    <div className="space-y-6">
      <PageHeader title="Travel Documents & Visa Assistance Desk" subtitle="Authorized masked document review, expiry tracking, and visa assistance statuses." />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="ts-card p-5 space-y-2.5">
          <h3 className="text-sm font-semibold text-slate-900">Document Records (Masked)</h3>
          {docs.map((d) => (
            <div key={d.id} className="border border-slate-200 rounded-lg p-3 flex justify-between items-center text-xs">
              <div><p className="font-semibold capitalize">{d.document_type} · {d.document_number_masked}</p><p className="text-slate-500">{d.issuing_country || '—'} · Exp: {d.expiry_date || 'N/A'}</p></div>
              <StatusBadge status={d.status} />
            </div>
          ))}
        </div>
        <div className="ts-card p-5 space-y-2.5">
          <h3 className="text-sm font-semibold text-slate-900">Visa Assistance Queue</h3>
          {visas.map((v) => (
            <div key={v.id} className="border border-slate-200 rounded-lg p-3 flex justify-between items-center text-xs gap-2">
              <div><p className="font-semibold">{v.applicant_name} → {v.destination_country}</p><p className="text-slate-500 capitalize">{v.visa_type} · Fee: ${v.service_fee}</p></div>
              <div className="flex items-center gap-1.5">
                <StatusBadge status={v.status} />
                {v.status !== 'approved' && <button className="ts-btn-secondary !py-1 !px-2 !text-[11px]" onClick={() => updVisa.mutate({ id: v.id, st: 'approved' })}>Mark Approved</button>}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function AdminEmployeesPage() {
  const qc = useQueryClient();
  const { data: emps = [] } = useQuery({ queryKey: ['adm-emps'], queryFn: () => apiRequest<{ id: string; full_name: string; email: string; role_title: string; department: string; salary: number; commission_rate: number; sales_total: number }[]>('/employees') });
  const { data: leaves = [] } = useQuery({ queryKey: ['adm-leaves'], queryFn: () => apiRequest<{ id: string; leave_type: string; start_date: string; end_date: string; status: string }[]>('/employees/leaves') });
  const { data: tasks = [] } = useQuery({ queryKey: ['adm-tasks'], queryFn: () => apiRequest<{ id: string; title: string; priority: string; status: string }[]>('/employees/tasks') });

  const decideLeave = useMutation({
    mutationFn: ({ id, st }: { id: string; st: string }) => apiRequest(`/employees/leaves/${id}?new_status=${st}`, { method: 'PATCH' }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ['adm-leaves'] }),
  });

  return (
    <div className="space-y-6">
      <PageHeader title="Employee & HR Management" subtitle="Staff directory, sales totals, commission rates, leave requests, and assigned operational tasks." />
      <div className="ts-card overflow-x-auto">
        <table className="w-full min-w-[680px]">
          <thead><tr><th className="ts-table-th">Employee</th><th className="ts-table-th">Role</th><th className="ts-table-th">Department</th><th className="ts-table-th">Sales YTD</th><th className="ts-table-th">Commission</th></tr></thead>
          <tbody>
            {emps.map((e) => (
              <tr key={e.id}>
                <td className="ts-table-td"><div className="font-medium text-slate-900">{e.full_name}</div><div className="text-xs text-slate-500">{e.email}</div></td>
                <td className="ts-table-td">{e.role_title}</td>
                <td className="ts-table-td">{e.department}</td>
                <td className="ts-table-td tabular-nums font-semibold">${e.sales_total.toLocaleString()}</td>
                <td className="ts-table-td tabular-nums">{e.commission_rate}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="ts-card p-5 space-y-2.5">
          <h3 className="text-sm font-semibold text-slate-900">Leave Requests</h3>
          {leaves.map((l) => (
            <div key={l.id} className="border border-slate-200 rounded-lg p-3 flex justify-between items-center text-xs gap-2">
              <div><p className="font-semibold capitalize">{l.leave_type} Leave</p><p className="text-slate-500">{l.start_date} → {l.end_date}</p></div>
              <div className="flex items-center gap-1.5">
                <StatusBadge status={l.status} />
                {l.status === 'pending' && <button className="ts-btn-accent !py-1 !px-2 !text-[11px]" onClick={() => decideLeave.mutate({ id: l.id, st: 'approved' })}>Approve</button>}
              </div>
            </div>
          ))}
        </div>
        <div className="ts-card p-5 space-y-2.5">
          <h3 className="text-sm font-semibold text-slate-900">Assigned Tasks</h3>
          {tasks.map((t) => (
            <div key={t.id} className="border border-slate-200 rounded-lg p-3 flex justify-between items-center text-xs">
              <div><p className="font-semibold text-slate-900">{t.title}</p><p className="text-slate-500 capitalize">{t.priority} priority</p></div>
              <StatusBadge status={t.status} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
