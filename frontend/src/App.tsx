import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider, useAuth } from './context/AuthContext';
import { TravellerLayout } from './components/layout/TravellerLayout';
import { AdminLayout } from './components/layout/AdminLayout';
import { LoginPage, RegisterPage } from './pages/AuthPages';
import { TravellerHomePage } from './pages/traveller/TravellerHomePage';
import { DestinationsPage } from './pages/traveller/DestinationsPage';
import { HotelsPage } from './pages/traveller/HotelsPage';
import { FlightsPage } from './pages/traveller/FlightsPage';
import { TravellerTransportPage } from './pages/traveller/TravellerTransportPage';
import { ToursPage } from './pages/traveller/ToursPage';
import { MyBookingsPage } from './pages/traveller/MyBookingsPage';
import { TravellerPaymentsPage } from './pages/traveller/TravellerPaymentsPage';
import { ItinerariesPage } from './pages/traveller/ItinerariesPage';
import { TravellerDocumentsPage } from './pages/traveller/TravellerDocumentsPage';
import { TravellerProfilePage } from './pages/traveller/TravellerProfilePage';
import { SupportPage } from './pages/traveller/SupportPage';
import { ExecutiveDashboardPage } from './pages/admin/ExecutiveDashboardPage';
import { AnalyticsBiPage } from './pages/admin/AnalyticsBiPage';
import { AiIntelligencePage } from './pages/admin/AiIntelligencePage';
import { AdminBookingsPage } from './pages/admin/AdminBookingsPage';
import { AdminHotelsPage } from './pages/admin/AdminHotelsPage';
import { AdminFlightsTransportPage } from './pages/admin/AdminFlightsTransportPage';
import { AdminDestinationsPage, AdminToursPage } from './pages/admin/AdminCatalogPages';
import { AdminCrmPage } from './pages/admin/AdminCrmPage';
import { AdminSuppliersPage } from './pages/admin/AdminSuppliersPage';
import { AdminFinancePage } from './pages/admin/AdminFinancePage';
import { AdminEnterprisePage } from './pages/admin/AdminEnterprisePage';
import { AdminDocumentsPage, AdminEmployeesPage } from './pages/admin/AdminDocsEmployeesPages';
import { AdminAuditPage, AdminAutomationPage } from './pages/admin/AdminOpsGovPages';
import { LoadingState } from './components/ui';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, refetchOnWindowFocus: false, staleTime: 15_000 },
  },
});

function RequireAuth({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-10"><LoadingState /></div>;
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function RequireAdmin({ children }: { children: React.ReactNode }) {
  const { user, isAdmin, loading } = useAuth();
  if (loading) return <div className="p-10"><LoadingState /></div>;
  if (!user) return <Navigate to="/login" replace />;
  if (!isAdmin) return <Navigate to="/" replace />;
  return <>{children}</>;
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      <Route element={<TravellerLayout />}>
        <Route path="/" element={<TravellerHomePage />} />
        <Route path="/destinations" element={<DestinationsPage />} />
        <Route path="/hotels" element={<HotelsPage />} />
        <Route path="/flights" element={<FlightsPage />} />
        <Route path="/transport" element={<TravellerTransportPage />} />
        <Route path="/tours" element={<ToursPage />} />
        <Route path="/bookings" element={<RequireAuth><MyBookingsPage /></RequireAuth>} />
        <Route path="/payments" element={<RequireAuth><TravellerPaymentsPage /></RequireAuth>} />
        <Route path="/itineraries" element={<RequireAuth><ItinerariesPage /></RequireAuth>} />
        <Route path="/documents" element={<RequireAuth><TravellerDocumentsPage /></RequireAuth>} />
        <Route path="/profile" element={<RequireAuth><TravellerProfilePage /></RequireAuth>} />
        <Route path="/support" element={<SupportPage />} />
      </Route>

      <Route path="/admin" element={<RequireAdmin><AdminLayout /></RequireAdmin>}>
        <Route index element={<ExecutiveDashboardPage />} />
        <Route path="analytics" element={<AnalyticsBiPage />} />
        <Route path="ai" element={<AiIntelligencePage />} />
        <Route path="bookings" element={<AdminBookingsPage />} />
        <Route path="hotels" element={<AdminHotelsPage />} />
        <Route path="flights" element={<AdminFlightsTransportPage />} />
        <Route path="transport" element={<AdminFlightsTransportPage />} />
        <Route path="tours" element={<AdminToursPage />} />
        <Route path="destinations" element={<AdminDestinationsPage />} />
        <Route path="crm" element={<AdminCrmPage />} />
        <Route path="suppliers" element={<AdminSuppliersPage />} />
        <Route path="finance" element={<AdminFinancePage />} />
        <Route path="enterprise" element={<AdminEnterprisePage />} />
        <Route path="documents" element={<AdminDocumentsPage />} />
        <Route path="employees" element={<AdminEmployeesPage />} />
        <Route path="automation" element={<AdminAutomationPage />} />
        <Route path="audit" element={<AdminAuditPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}
