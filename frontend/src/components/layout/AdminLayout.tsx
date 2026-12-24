import React, { useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  Bell,
  BrainCircuit,
  Briefcase,
  Building2,
  CalendarCheck,
  Car,
  Compass,
  DollarSign,
  FileText,
  Globe2,
  Handshake,
  Hotel,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  Plane,
  Shield,
  Users,
  Workflow,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

const GROUPS = [
  {
    title: 'Overview',
    items: [
      { to: '/admin', label: 'Executive Dashboard', icon: LayoutDashboard, end: true },
      { to: '/admin/analytics', label: 'BI & Exports', icon: BarChart3 },
      { to: '/admin/ai', label: 'AI / ML Intelligence', icon: BrainCircuit },
    ],
  },
  {
    title: 'Travel Operations',
    items: [
      { to: '/admin/bookings', label: 'Bookings', icon: CalendarCheck },
      { to: '/admin/hotels', label: 'Hotels & Rooms', icon: Hotel },
      { to: '/admin/flights', label: 'Flights', icon: Plane },
      { to: '/admin/transport', label: 'Ground Transport', icon: Car },
      { to: '/admin/tours', label: 'Tours & Packages', icon: Compass },
      { to: '/admin/destinations', label: 'Destinations', icon: MapPin },
    ],
  },
  {
    title: 'Commercial & Finance',
    items: [
      { to: '/admin/crm', label: 'Travel CRM', icon: Users },
      { to: '/admin/suppliers', label: 'Suppliers', icon: Handshake },
      { to: '/admin/finance', label: 'Finance & P&L', icon: DollarSign },
      { to: '/admin/enterprise', label: 'Corporate & Suite', icon: Briefcase },
    ],
  },
  {
    title: 'Governance & Ops',
    items: [
      { to: '/admin/documents', label: 'Documents & Visa', icon: FileText },
      { to: '/admin/employees', label: 'Employees & HR', icon: Building2 },
      { to: '/admin/automation', label: 'Automation & Alerts', icon: Workflow },
      { to: '/admin/audit', label: 'Security & Audit', icon: Shield },
    ],
  },
];

export function AdminLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const navContent = (
    <div className="flex flex-col h-full bg-navy-950 text-slate-200 w-64">
      <div className="h-16 px-5 flex items-center justify-between border-b border-navy-800">
        <Link to="/admin" className="flex items-center gap-2.5 text-white font-semibold">
          <Globe2 className="h-5 w-5 text-tealbrand-600" />
          <span>TravelSphere</span>
          <span className="text-[10px] uppercase tracking-wider px-1.5 py-0.5 rounded bg-navy-800 text-sky-300">Ops</span>
        </Link>
        <button className="lg:hidden text-slate-400" onClick={() => setSidebarOpen(false)}>
          <X className="h-5 w-5" />
        </button>
      </div>
      <div className="flex-1 overflow-y-auto py-4 px-3 space-y-5">
        {GROUPS.map((group) => (
          <div key={group.title}>
            <p className="px-3 mb-1.5 text-[10px] font-semibold uppercase tracking-widest text-slate-400">
              {group.title}
            </p>
            <div className="space-y-0.5">
              {group.items.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.end}
                    onClick={() => setSidebarOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition ${
                        isActive ? 'bg-navy-800 text-white' : 'text-slate-300 hover:bg-navy-900 hover:text-white'
                      }`
                    }
                  >
                    <Icon className="h-4 w-4 shrink-0 opacity-80" />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </div>
          </div>
        ))}
      </div>
      <div className="p-3 border-t border-navy-800">
        <Link to="/" className="block text-center text-xs font-medium text-sky-300 hover:text-white py-2 rounded-lg bg-navy-900">
          Switch to Traveller Portal
        </Link>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-slate-50">
      <aside className="hidden lg:block shrink-0">{navContent}</aside>
      {sidebarOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div className="relative z-50">{navContent}</div>
          <div className="flex-1 bg-slate-900/50" onClick={() => setSidebarOpen(false)} />
        </div>
      )}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 h-16 bg-white border-b border-slate-200 px-4 sm:px-6 flex items-center justify-between gap-4">
          <button className="lg:hidden p-2 rounded-md text-slate-600 hover:bg-slate-100" onClick={() => setSidebarOpen(true)} aria-label="Open sidebar">
            <Menu className="h-5 w-5" />
          </button>
          <div className="hidden sm:flex items-center gap-2 text-xs text-slate-500">
            <span className="inline-block h-2 w-2 rounded-full bg-emerald-500" />
            <span>Enterprise Workspace</span>
            <span className="text-slate-300">|</span>
            <span>Sandbox Adapters Active</span>
          </div>
          <div className="flex items-center gap-3 ml-auto">
            <Link to="/admin/automation" className="p-2 text-slate-500 hover:text-navy-900 rounded-md hover:bg-slate-100" aria-label="Notifications">
              <Bell className="h-4 w-4" />
            </Link>
            <div className="text-right hidden sm:block">
              <p className="text-xs font-semibold text-slate-800">{user?.full_name || 'Guest'}</p>
              <p className="text-[11px] text-slate-500 capitalize">{user?.roles?.[0]?.replace('_', ' ') || 'viewer'}</p>
            </div>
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
        </header>
        <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
