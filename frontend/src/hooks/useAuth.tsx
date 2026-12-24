import React, { createContext, useContext, useEffect, useState } from 'react';
import { apiRequest, clearTokens, getAccessToken, getRefreshToken, setTokens } from '../services/apiClient';

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  organization_id: string | null;
  role: string;
  permissions: string[];
  mfa_enabled: boolean;
}

interface AuthContextValue {
  user: UserProfile | null;
  loading: boolean;
  login: (email: string, password: string, mfaCode?: string) => Promise<void>;
  register: (payload: {
    email: string;
    full_name: string;
    password: string;
    organization_name?: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState<boolean>(Boolean(getAccessToken()));

  useEffect(() => {
    if (!getAccessToken()) {
      setLoading(false);
      return;
    }
    apiRequest<UserProfile>('/auth/me')
      .then(setUser)
      .catch(() => {
        clearTokens();
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (email: string, password: string, mfaCode?: string) => {
    const data = await apiRequest('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password, mfa_code: mfaCode || undefined }),
    });
    setTokens(data.tokens.access_token, data.tokens.refresh_token);
    setUser(data.user);
  };

  const register = async (payload: {
    email: string;
    full_name: string;
    password: string;
    organization_name?: string;
  }) => {
    const data = await apiRequest('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    setTokens(data.tokens.access_token, data.tokens.refresh_token);
    setUser(data.user);
  };

  const logout = async () => {
    const rt = getRefreshToken();
    if (rt) {
      await apiRequest('/auth/logout', {
        method: 'POST',
        body: JSON.stringify({ refresh_token: rt }),
      }).catch(() => undefined);
    }
    clearTokens();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
