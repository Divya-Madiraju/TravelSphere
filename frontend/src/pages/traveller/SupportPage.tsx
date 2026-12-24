import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiRequest } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { PageHeader, StatusBadge } from '../../components/ui';

export function SupportPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [kbQuery, setKbQuery] = useState('');
  const [subject, setSubject] = useState('');
  const [description, setDescription] = useState('');
  const [ticketType, setTicketType] = useState('inquiry');

  const { data: articles = [] } = useQuery({
    queryKey: ['kb', kbQuery],
    queryFn: () => apiRequest<{ id: string; title: string; category: string; content: string }[]>(`/enterprise/knowledge${kbQuery ? `?q=${encodeURIComponent(kbQuery)}` : ''}`),
  });
  const { data: tickets = [] } = useQuery({
    queryKey: ['my-tickets'],
    queryFn: () => apiRequest<{ id: string; ticket_type: string; subject: string; status: string; priority: string }[]>('/crm/tickets'),
    enabled: Boolean(user),
  });

  const submitTicket = useMutation({
    mutationFn: () => apiRequest('/crm/tickets', { method: 'POST', body: JSON.stringify({ ticket_type: ticketType, subject, description }) }),
    onSuccess: () => {
      setSubject('');
      setDescription('');
      void qc.invalidateQueries({ queryKey: ['my-tickets'] });
    },
  });

  return (
    <div className="space-y-6">
      <PageHeader title="Support Center & Knowledge Base" subtitle="Find quick answers or submit a booking inquiry or complaint ticket." />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="ts-card p-5 space-y-4">
          <h3 className="text-base font-semibold text-slate-900">Knowledge Base</h3>
          <input className="ts-input" placeholder="Search policies, baggage, visa tips…" value={kbQuery} onChange={(e) => setKbQuery(e.target.value)} />
          <div className="space-y-3">
            {articles.map((a) => (
              <div key={a.id} className="rounded-lg border border-slate-200 p-3.5">
                <span className="text-[11px] font-semibold uppercase text-tealbrand-700">{a.category}</span>
                <h4 className="text-sm font-semibold text-slate-900 mt-0.5">{a.title}</h4>
                <p className="text-xs text-slate-600 mt-1">{a.content}</p>
              </div>
            ))}
          </div>
        </div>
        <div className="ts-card p-5 space-y-4">
          <h3 className="text-base font-semibold text-slate-900">Submit Support Ticket</h3>
          {!user ? (
            <p className="text-sm text-slate-500">Sign in to open or track support tickets.</p>
          ) : (
            <>
              <div className="space-y-3">
                <select className="ts-input" value={ticketType} onChange={(e) => setTicketType(e.target.value)}>
                  <option value="inquiry">General Inquiry</option>
                  <option value="complaint">Complaint</option>
                  <option value="refund">Refund Assistance</option>
                  <option value="technical">Technical Issue</option>
                </select>
                <input className="ts-input" placeholder="Subject" value={subject} onChange={(e) => setSubject(e.target.value)} />
                <textarea className="ts-input" rows={3} placeholder="Describe how we can help…" value={description} onChange={(e) => setDescription(e.target.value)} />
                <button className="ts-btn-primary" disabled={!subject || !description || submitTicket.isPending} onClick={() => submitTicket.mutate()}>
                  Submit Ticket
                </button>
              </div>
              <div className="border-t border-slate-200 pt-4 space-y-2">
                <h4 className="text-xs font-semibold uppercase text-slate-500">Your Tickets</h4>
                {tickets.map((t) => (
                  <div key={t.id} className="flex items-center justify-between text-xs border border-slate-200 rounded-lg px-3 py-2">
                    <div>
                      <p className="font-semibold text-slate-800">{t.subject}</p>
                      <p className="text-slate-500 capitalize">{t.ticket_type} · {t.priority}</p>
                    </div>
                    <StatusBadge status={t.status} />
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
