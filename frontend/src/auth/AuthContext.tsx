import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { clearSession, getStoredToken, getStoredUser, onUnauthorized, apiRequest, storeSession } from '../lib/api';
import type { TokenResponse, User } from '../types';

interface AuthContextValue {
  user: User | null;
  token: string | null;
  initializing: boolean;
  login: (email: string, password: string) => Promise<User>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => getStoredToken());
  const [user, setUser] = useState<User | null>(() => getStoredUser<User>());
  const [initializing, setInitializing] = useState<boolean>(() => Boolean(getStoredToken()));

  const logout = useCallback(() => {
    const currentToken = getStoredToken();
    if (currentToken) {
      void apiRequest('/auth/logout', { method: 'POST' }).catch(() => undefined);
    }
    clearSession();
    setToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    onUnauthorized(() => {
      setToken(null);
      setUser(null);
    });
    return () => onUnauthorized(null);
  }, []);

  useEffect(() => {
    if (!token) {
      setInitializing(false);
      return;
    }
    let cancelled = false;
    apiRequest<User>('/auth/me')
      .then((me) => {
        if (cancelled) return;
        setUser(me);
        // apiRequest pudo renovar el token con /auth/refresh: conservar el token vigente.
        const currentToken = getStoredToken() ?? token;
        storeSession(currentToken, me);
        if (currentToken !== token) setToken(currentToken);
      })
      .catch(() => {
        if (cancelled) return;
        clearSession();
        setToken(null);
        setUser(null);
      })
      .finally(() => {
        if (!cancelled) setInitializing(false);
      });
    return () => {
      cancelled = true;
    };
  }, [token]);

  const login = useCallback(async (email: string, password: string) => {
    const response = await apiRequest<TokenResponse>('/auth/login', {
      method: 'POST',
      body: { email, password },
      authenticated: false,
    });
    storeSession(response.access_token, response.user);
    setToken(response.access_token);
    setUser(response.user);
    return response.user;
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({ user, token, initializing, login, logout }),
    [user, token, initializing, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth debe usarse dentro de AuthProvider');
  return context;
}
