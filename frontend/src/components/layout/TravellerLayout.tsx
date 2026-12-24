import React, { useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import { Compass, Globe2, LogOut, Menu, ShieldCheck, X } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

const NAV = [
  { to: '/', label: 'Discover' },
  { to: '/destinations', label: 'Destinations' },
  { to: '/hotels', label: 'Hotels' },
  { to: '/flights', label: 'Flights' },
  { to: '/transport', label: 'Transport' },
  { to: '/tours', label: 'Tours' },
  { to: '/itineraries', label: 'Itineraries' },
  { to: '/bookings', label: 'Bookings' },
  { to: '/payments', label: 'Payments' },
  { to: '/documents', label: 'Docs' },
  { to: '/support', label: 'Support' },
];

export function TravellerLayout() {
  const { user, isAdmin, logout } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <header className="sticky top-0 z-30 bg-white border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-2 font-semibold text-navy-900 shrink-0">
            <span className="h-8 w-8 rounded-lg bg-navy-900 text-white flex items-center justify-center">
              <Globe2 className="h-4 w-4" />
            </span>
            <span className="text-lg tracking-tight">TravelSphere</span>
          </Link>

          <nav className="hidden xl:flex items-center gap-0.5">
            {NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) =>
                  `px-2.5 py-1.5 rounded-md text-xs font-medium transition ${
                    isActive ? 'bg-navy-50 text-navy-900' : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-2 shrink-0">
            {isAdmin && (
              <Link to="/admin" className="hidden sm:inline-flex items-center gap-1.5 rounded-lg border border-navy-200 bg-navy-50 px-3 py-1.5 text-xs font-semibold text-navy-900 hover:bg-navy-100">
                <ShieldCheck className="h-3.5 w-3.5" /> Admin
              </Link>
            )}
            {user ? (
              <div className="flex items-center gap-2">
                <Link to="/profile" className="hidden md:inline text-xs text-slate-700 font-medium hover:text-navy-900 hover:underline">
                  {user.full_name}
                </Link>
                <button
                  onClick={() => {
                    logout();
                    navigate('/login');
                  }}
                  className="ts-btn-secondary !px-2.5 !py-1.5"
                  title="Sign out"
                >
                  <LogOut className="h-4 w-4" />
                </button>
              </div>
            ) : (
              <Link to="/login" className="ts-btn-primary !py-1.5">
                Sign In
              </Link>
            )}
            <button onClick={() => setOpen(!open)} className="xl:hidden p-2 rounded-md text-slate-600 hover:bg-slate-100" aria-label="Toggle menu">
              {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>
        {open && (
          <div className="xl:hidden border-t border-slate-200 bg-white px-4 py-3 grid grid-cols-2 sm:grid-cols-3 gap-1">
            {NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setOpen(false)}
                className={({ isActive }) =>
                  `px-3 py-2 rounded-md text-sm font-medium ${isActive ? 'bg-navy-50 text-navy-900' : 'text-slate-600'}`
                }
              >
                {item.label}
              </NavLink>
            ))}
            {user && (
              <Link to="/profile" onClick={() => setOpen(false)} className="px-3 py-2 rounded-md text-sm font-medium text-slate-600">
                Profile & MFA
              </Link>
            )}
          </div>
        )}
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-8">
        <Outlet />
      </main>

      <footer className="border-t border-slate-200 bg-white py-6 text-center text-xs text-slate-500">
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-2">
          <div className="flex items-center gap-1.5 font-medium text-slate-700">
            <Compass className="h-4 w-4 text-tealbrand-600" />
            TravelSphere Enterprise Platform
          </div>
          <p>Demo inventory & sandbox payments are synthetic and marked Sandbox Data — no live charges occur.</p>
        </div>
      </footer>
    </div>
  );
}
