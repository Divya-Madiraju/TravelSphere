import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { apiRequest, clearTokens, getAccessToken, setTokens } from '../api/client';
import type { AuthSession, User } from '../types';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  isAdmin: boolean;
  login: (email: string, password: string, totpCode?: string) => Promise<User>;
  register: (payload: { email: string; full_name: string; password: string; organization_name?: string }) => Promise<User>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const ADMIN_ROLES = new Set([
  'super_admin',
  'org_admin',
  'agency_admin',
  'hotel_manager',
  'tour_operator',
  'transport_manager',
  'finance_manager',
  'agent',
  'corporate_admin',
]);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(Boolean(getAccessToken()));

  const refreshUser = useCallback(async () => {
    const token = getAccessToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await apiRequest<User>('/auth/me');
      setUser(me);
    } catch {
      clearTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshUser();
  }, [refreshUser]);

  const login = async (email: string, password: string, totpCode?: string) => {
    const session = await apiRequest<AuthSession>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password, totp_code: totpCode || undefined }),
    });
    setTokens(session.access_token, session.refresh_token);
    setUser(session.user);
    return session.user;
  };

  const register = async (payload: { email: string; full_name: string; password: string; organization_name?: string }) => {
    const session = await apiRequest<AuthSession>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    setTokens(session.access_token, session.refresh_token);
    setUser(session.user);
    return session.user;
  };

  const logout = () => {
    clearTokens();
    setUser(null);
  };

  const isAdmin = Boolean(user?.roles.some((r) => ADMIN_ROLES.has(r)));

  return (
    <AuthContext.Provider value={{ user, loading, isAdmin, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
