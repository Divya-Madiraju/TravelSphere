import React, { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { ShieldCheck, UserCircle } from 'lucide-react';
import { apiRequest } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { PageHeader, StatusBadge } from '../../components/ui';

export function TravellerProfilePage() {
  const { user, refreshUser } = useAuth();
  const [mfaSetup, setMfaSetup] = useState<{ secret: string; otpauth_uri: string; recovery_codes: string[] } | null>(null);
  const [code, setCode] = useState('');
  const [msg, setMsg] = useState('');

  const startMfa = useMutation({
    mutationFn: () => apiRequest<{ secret: string; otpauth_uri: string; recovery_codes: string[] }>('/auth/mfa/setup', { method: 'POST' }),
    onSuccess: (res) => setMfaSetup(res),
  });

  const verifyMfa = useMutation({
    mutationFn: () => apiRequest('/auth/mfa/verify', { method: 'POST', body: JSON.stringify({ code }) }),
    onSuccess: () => {
      setMsg('MFA enabled successfully.');
      setMfaSetup(null);
      setCode('');
      void refreshUser();
    },
    onError: (e) => setMsg(e instanceof Error ? e.message : 'Invalid code'),
  });

  return (
    <div className="space-y-6">
      <PageHeader title="My Profile & Security" subtitle="Manage account details, role permissions, and TOTP multi-factor authentication." />
      {msg && <div className="rounded-lg border border-sky-200 bg-sky-50 px-4 py-2.5 text-sm text-sky-800">{msg}</div>}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="ts-card p-6 space-y-3">
          <div className="flex items-center gap-3">
            <UserCircle className="h-10 w-10 text-navy-700" />
            <div>
              <h3 className="text-lg font-semibold text-slate-900">{user?.full_name}</h3>
              <p className="text-sm text-slate-500">{user?.email}</p>
            </div>
          </div>
          <div className="pt-3 border-t border-slate-100 text-sm space-y-1.5">
            <p><span className="text-slate-500">Roles:</span> <strong className="capitalize">{user?.roles.join(', ').replace(/_/g, ' ')}</strong></p>
            <p><span className="text-slate-500">Account Status:</span> <StatusBadge status={user?.is_active ? 'active' : 'disabled'} /></p>
            <p><span className="text-slate-500">MFA Protection:</span> <StatusBadge status={user?.mfa_enabled ? 'enabled' : 'pending'} /></p>
          </div>
        </div>
        <div className="ts-card p-6 space-y-4">
          <h3 className="text-base font-semibold text-slate-900 flex items-center gap-2"><ShieldCheck className="h-5 w-5 text-tealbrand-600" /> Two-Factor Authentication (TOTP)</h3>
          {!mfaSetup ? (
            <button className="ts-btn-primary" onClick={() => startMfa.mutate()} disabled={startMfa.isPending}>
              {user?.mfa_enabled ? 'Reset Authenticator MFA' : 'Enable Authenticator MFA'}
            </button>
          ) : (
            <div className="space-y-3 text-xs">
              <p className="text-slate-600">Add this secret to your authenticator app:</p>
              <code className="block bg-slate-100 p-2.5 rounded font-mono text-slate-900 break-all">{mfaSetup.secret}</code>
              <input className="ts-input" placeholder="Enter 6-digit TOTP code" value={code} onChange={(e) => setCode(e.target.value)} />
              <button className="ts-btn-accent" onClick={() => verifyMfa.mutate()}>Verify & Activate</button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
