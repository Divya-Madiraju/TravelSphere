import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Globe2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { ErrorBanner } from '../components/ui';

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('admin@travelsphere.demo');
  const [password, setPassword] = useState('DemoAdmin123!');
  const [totpCode, setTotpCode] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const user = await login(email, password, totpCode || undefined);
      const isTravellerOnly = user.roles.length === 1 && user.roles[0] === 'traveller';
      navigate(isTravellerOnly ? '/' : '/admin');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to sign in');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
      <div className="w-full max-w-md ts-card p-7">
        <div className="flex items-center gap-2.5 mb-6">
          <span className="h-9 w-9 rounded-lg bg-navy-900 text-white flex items-center justify-center">
            <Globe2 className="h-5 w-5" />
          </span>
          <div>
            <h1 className="text-lg font-semibold text-slate-900 leading-tight">Sign in to TravelSphere</h1>
            <p className="text-xs text-slate-500">Traveller Portal & Enterprise Admin Console</p>
          </div>
        </div>

        {error && <div className="mb-4"><ErrorBanner message={error} /></div>}

        <form onSubmit={onSubmit} className="space-y-4">
          <div>
            <label className="ts-label" htmlFor="login-email">Work or Personal Email</label>
            <input id="login-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="ts-input" />
          </div>
          <div>
            <label className="ts-label" htmlFor="login-password">Password</label>
            <input id="login-password" type="password" required value={password} onChange={(e) => setPassword(e.target.value)} className="ts-input" />
          </div>
          <div>
            <label className="ts-label" htmlFor="login-totp">MFA Code (optional unless enabled)</label>
            <input id="login-totp" type="text" placeholder="6-digit code" value={totpCode} onChange={(e) => setTotpCode(e.target.value)} className="ts-input" />
          </div>
          <button type="submit" disabled={submitting} className="ts-btn-primary w-full py-2.5">
            {submitting ? 'Signing in…' : 'Sign In'}
          </button>
        </form>

        <div className="mt-5 rounded-lg bg-slate-50 border border-slate-200 p-3 text-xs text-slate-600 space-y-1">
          <p className="font-semibold text-slate-700">Seeded Demo Accounts (Sandbox Data):</p>
          <button type="button" onClick={() => { setEmail('admin@travelsphere.demo'); setPassword('DemoAdmin123!'); }} className="block text-left text-navy-700 hover:underline">
            Admin: admin@travelsphere.demo / DemoAdmin123!
          </button>
          <button type="button" onClick={() => { setEmail('traveller@travelsphere.demo'); setPassword('DemoTrip123!'); }} className="block text-left text-navy-700 hover:underline">
            Traveller: traveller@travelsphere.demo / DemoTrip123!
          </button>
        </div>

        <p className="mt-5 text-center text-xs text-slate-500">
          Need an account? <Link to="/register" className="font-semibold text-navy-700 hover:underline">Create account</Link>
        </p>
      </div>
    </div>
  );
}

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [orgName, setOrgName] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const user = await register({
        full_name: fullName,
        email,
        password,
        organization_name: orgName.trim() || undefined,
      });
      navigate(user.roles.includes('org_admin') ? '/admin' : '/');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
      <div className="w-full max-w-md ts-card p-7">
        <div className="flex items-center gap-2.5 mb-6">
          <span className="h-9 w-9 rounded-lg bg-navy-900 text-white flex items-center justify-center">
            <Globe2 className="h-5 w-5" />
          </span>
          <div>
            <h1 className="text-lg font-semibold text-slate-900 leading-tight">Create TravelSphere Account</h1>
            <p className="text-xs text-slate-500">Start as a traveller or launch an agency workspace</p>
          </div>
        </div>
        {error && <div className="mb-4"><ErrorBanner message={error} /></div>}
        <form onSubmit={onSubmit} className="space-y-4">
          <div>
            <label className="ts-label" htmlFor="reg-name">Full Name</label>
            <input id="reg-name" required value={fullName} onChange={(e) => setFullName(e.target.value)} className="ts-input" />
          </div>
          <div>
            <label className="ts-label" htmlFor="reg-email">Email</label>
            <input id="reg-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="ts-input" />
          </div>
          <div>
            <label className="ts-label" htmlFor="reg-pass">Password</label>
            <input id="reg-pass" type="password" minLength={6} required value={password} onChange={(e) => setPassword(e.target.value)} className="ts-input" />
          </div>
          <div>
            <label className="ts-label" htmlFor="reg-org">Organization Name (optional — creates agency tenant)</label>
            <input id="reg-org" placeholder="e.g. Horizon Travel Group" value={orgName} onChange={(e) => setOrgName(e.target.value)} className="ts-input" />
          </div>
          <button type="submit" disabled={submitting} className="ts-btn-primary w-full py-2.5">
            {submitting ? 'Creating account…' : 'Create Account'}
          </button>
        </form>
        <p className="mt-5 text-center text-xs text-slate-500">
          Already registered? <Link to="/login" className="font-semibold text-navy-700 hover:underline">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
