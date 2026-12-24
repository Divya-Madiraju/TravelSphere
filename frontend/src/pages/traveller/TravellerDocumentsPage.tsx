import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiRequest } from '../../api/client';
import { LoadingState, PageHeader, StatusBadge } from '../../components/ui';

export function TravellerDocumentsPage() {
  const qc = useQueryClient();
  const [docType, setDocType] = useState('passport');
  const [docNum, setDocNum] = useState('');
  const [country, setCountry] = useState('');
  const [expiry, setExpiry] = useState('');

  const { data: docs = [], isLoading } = useQuery({
    queryKey: ['my-docs'],
    queryFn: () => apiRequest<{ id: string; document_type: string; document_number_masked: string; issuing_country?: string; expiry_date?: string; status: string }[]>('/documents'),
  });
  const { data: visas = [] } = useQuery({
    queryKey: ['my-visas'],
    queryFn: () => apiRequest<{ id: string; applicant_name: string; destination_country: string; visa_type: string; status: string }[]>('/documents/visas'),
  });
  const { data: insurance = [] } = useQuery({
    queryKey: ['my-insurance'],
    queryFn: () => apiRequest<{ id: string; provider_name: string; policy_reference: string; coverage_amount: number; valid_until: string; status: string }[]>('/documents/insurance'),
  });

  const addDoc = useMutation({
    mutationFn: () =>
      apiRequest('/documents', {
        method: 'POST',
        body: JSON.stringify({ document_type: docType, document_number: docNum, issuing_country: country, expiry_date: expiry || undefined }),
      }),
    onSuccess: () => {
      setDocNum('');
      setCountry('');
      void qc.invalidateQueries({ queryKey: ['my-docs'] });
    },
  });

  return (
    <div className="space-y-6">
      <PageHeader title="Travel Documents, Visa & Insurance" subtitle="Securely track masked document references, expiry alerts, visa assistance requests, and third-party insurance records." />
      <div className="ts-card p-5">
        <h3 className="text-sm font-semibold text-slate-900 mb-3">Add Travel Document Record</h3>
        <div className="grid grid-cols-1 sm:grid-cols-5 gap-3">
          <select className="ts-input" value={docType} onChange={(e) => setDocType(e.target.value)}>
            <option value="passport">Passport</option>
            <option value="visa">Visa</option>
            <option value="insurance">Insurance</option>
            <option value="voucher">Voucher</option>
            <option value="permit">Permit</option>
          </select>
          <input className="ts-input" placeholder="Document Number (auto-masked)" value={docNum} onChange={(e) => setDocNum(e.target.value)} />
          <input className="ts-input" placeholder="Issuing Country" value={country} onChange={(e) => setCountry(e.target.value)} />
          <input type="date" className="ts-input" value={expiry} onChange={(e) => setExpiry(e.target.value)} />
          <button className="ts-btn-primary" disabled={!docNum || addDoc.isPending} onClick={() => addDoc.mutate()}>Save Record</button>
        </div>
      </div>

      {isLoading ? <LoadingState /> : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          <div className="ts-card p-5">
            <h3 className="text-sm font-semibold text-slate-900 mb-3">Documents ({docs.length})</h3>
            <div className="space-y-2">
              {docs.map((d) => (
                <div key={d.id} className="rounded-lg border border-slate-200 p-3 text-xs flex justify-between items-center">
                  <div>
                    <p className="font-semibold capitalize text-slate-900">{d.document_type} · {d.document_number_masked}</p>
                    <p className="text-slate-500">{d.issuing_country || '—'} · Exp: {d.expiry_date || 'N/A'}</p>
                  </div>
                  <StatusBadge status={d.status} />
                </div>
              ))}
            </div>
          </div>
          <div className="ts-card p-5">
            <h3 className="text-sm font-semibold text-slate-900 mb-3">Visa Assistance ({visas.length})</h3>
            <p className="text-[11px] text-slate-400 mb-2">TravelSphere tracks applications and does not issue official visas.</p>
            <div className="space-y-2">
              {visas.map((v) => (
                <div key={v.id} className="rounded-lg border border-slate-200 p-3 text-xs flex justify-between items-center">
                  <div>
                    <p className="font-semibold text-slate-900">{v.destination_country} ({v.visa_type})</p>
                    <p className="text-slate-500">{v.applicant_name}</p>
                  </div>
                  <StatusBadge status={v.status} />
                </div>
              ))}
            </div>
          </div>
          <div className="ts-card p-5">
            <h3 className="text-sm font-semibold text-slate-900 mb-3">Insurance Records ({insurance.length})</h3>
            <p className="text-[11px] text-slate-400 mb-2">Third-party policy tracking only.</p>
            <div className="space-y-2">
              {insurance.map((ins) => (
                <div key={ins.id} className="rounded-lg border border-slate-200 p-3 text-xs flex justify-between items-center">
                  <div>
                    <p className="font-semibold text-slate-900">{ins.provider_name}</p>
                    <p className="text-slate-500">{ins.policy_reference} · ${ins.coverage_amount.toLocaleString()}</p>
                  </div>
                  <StatusBadge status={ins.status} />
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
