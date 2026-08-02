'use client';
import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';

const TOKEN_KEY = 'shizoai.bearer';

function getStoredToken(): string | null {
  if (typeof window === 'undefined') return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

function setStoredToken(t: string | null): void {
  if (typeof window === 'undefined') return;
  if (t === null) window.localStorage.removeItem(TOKEN_KEY);
  else window.localStorage.setItem(TOKEN_KEY, t);
}

export interface AuthUser {
  id: number | string;
  username: string;
  email?: string | null;
  is_admin: boolean;
}

export interface AuthState {
  user: AuthUser | null;
  loading: boolean;
  error: string | null;
  oidcAvailable: boolean;
  devMode: boolean;
}

interface AuthContextValue extends AuthState {
  login: (username: string, password: string) => Promise<void>;
  loginWithOidc: () => void;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
  clearError: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

async function fetchApi(path: string, opts?: any): Promise<any> {
  const token = getStoredToken();
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (token) headers['Authorization'] = `Bearer ${token}`;
  if (opts?.headers) Object.assign(headers, opts.headers);
  const res = await fetch(`${path}`, {
    credentials: "include", ...opts, headers });
  if (!res.ok) {
    const body = await res.text().catch(() => 'Unknown error');
    throw new Error(`${res.status}: ${body}`);
  }
  if (res.status === 204) return undefined;
  return res.json();
}

export function AuthProvider({ children }: { children?: ReactNode }) {
  const [state, setState] = useState<AuthState>({
    user: null,
    loading: true,
    error: null,
    oidcAvailable: false,
    devMode: false,
  });
  // BUG FIX (Monk pass 2026-07-25): ref tracks whether a login() is
  // currently in flight, so the auth-expired listener can ignore 401s
  // that race with a successful login.
  const loginInFlightRef = useRef(false);

  const refresh = useCallback(async () => {
    try {
      // OIDC browser flow stores the session in an httpOnly cookie, not localStorage.
      // Always ask /me with credentials: include; Authorization is added only when a
      // native-login bearer token exists.
      const me = await fetchApi('/api/auth/me');
      setState(s => ({ ...s, user: me, loading: false, error: null }));
    } catch (e) {
      setStoredToken(null);
      setState(s => ({ ...s, user: null, loading: false }));
    }
  }, []);

  useEffect(() => {
    (async () => {
      try {
        const status = await fetchApi('/api/auth/status');
        setState(s => ({ ...s, oidcAvailable: status?.oidc_enabled, devMode: status?.dev_mode }));
      } catch {
        // ignore
      }
    })();
  }, []);

  useEffect(() => {
    if (typeof window === 'undefined') return;
    const m = window.location.hash.match(/[#&]oidc_token=([^&]+)/);
    if (m) {
      const token = decodeURIComponent(m[1]);
      setStoredToken(token);
      window.history.replaceState(null, '', window.location.pathname + window.location.search);
      refresh();
    } else {
      refresh();
    }
  }, [refresh]);

  // Cross-tab auth-expired listener: fetchApi dispatches this when a 401
  // comes back. We clear the bearer token + user state, which causes the
  // LoginScreen to show. We deliberately do NOT hard-reload — that would
  // wipe unsaved in-progress state (forms, modals, draft inputs).
  //
  // BUG FIX (Monk pass 2026-07-25): skip the auto-clear if a login() is
  // in flight. Without this guard, a 401 from a stale request that races
  // with a successful login would clear the just-set user, leaving the
  // dashboard half-rendered with the LoginScreen overlay.
  //
  // BUG FIX (2026-07-30, fresh-window race): only set the "Session expired"
  // error if the user was previously authenticated. When the app loads in a
  // fresh incognito window, many parallel fetchApi calls fire (e.g.
  // /api/llm_providers/sync) before /api/auth/me has resolved. Those 401s
  // were previously dispatched as "session expired" and the LoginScreen
  // showed the misleading error "Session expired — please log in again
  // (/api/llm_providers/sync)" even though the user simply had no session
  // yet. We now ignore the event while state.user is null (i.e. we never
  // confirmed a session was alive). This also makes the cold-start race
  // condition harmless — the user just sees the LoginScreen without an
  // error message.
  useEffect(() => {
    if (typeof window === 'undefined') return;
    const handler = (e: Event) => {
      const ce = e as CustomEvent<{ path: string; status: number }>;
      // Already on /login? Nothing to do.
      if (window.location.pathname.startsWith('/login')) return;
      // Only auto-clear for actual 401s (status === 401 is in detail).
      if (ce.detail?.status !== 401) return;
      // Skip if a login() is currently in flight.
      if (loginInFlightRef.current) return;
      // Skip if we never established a session — this is cold-start, not
      // session expiry. The user sees the LoginScreen without an error.
      setState(s => {
        if (s.user == null) return s; // no session yet → leave error alone
        // Real session expiry: clear user + show actionable error
        setStoredToken(null);
        return { ...s, user: null, error: `Session expired — please log in again (${ce.detail?.path || ''})` };
      });
    };
    window.addEventListener('shizoai:auth-expired', handler);
    return () => window.removeEventListener('shizoai:auth-expired', handler);
  }, []);

  const login = useCallback(async (username: string, password: string) => {
    setState(s => ({ ...s, loading: true, error: null }));
    loginInFlightRef.current = true;
    try {
      const r = await fetchApi('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
      });
      setStoredToken(r.access_token);
      await refresh();
    } catch (e: any) {
      const msg = e?.message || String(e);
      setState(s => ({ ...s, loading: false, error: msg }));
      throw e;
    } finally {
      loginInFlightRef.current = false;
    }
  }, [refresh]);

  const loginWithOidc = useCallback(() => {
    window.location.href = '/api/auth/oidc/start';
  }, []);

  const logout = useCallback(async () => {
    // 1) Best-effort server-side logout: clears the httpOnly session cookie
    //    so an OIDC-authed user is fully signed out (not just localStorage).
    //    Ignore network errors — we always clear local state below.
    try {
      await fetchApi('/api/auth/logout', { method: 'POST' });
    } catch {
      /* ignore */
    }
    // 2) Clear local bearer token + OIDC hash fragment if any
    setStoredToken(null);
    if (typeof window !== 'undefined') {
      try {
        if (window.history && window.history.replaceState) {
          const clean = window.location.pathname + window.location.search;
          window.history.replaceState(null, '', clean);
        }
      } catch { /* ignore */ }
    }
    // 3) Drop in-memory auth state
    setState(s => ({ ...s, user: null, error: null }));
    // 4) Force a hard reload so AuthProvider re-runs its /api/auth/me probe
    //    against the now-empty cookie jar (otherwise OIDC session re-asserts).
    if (typeof window !== 'undefined') {
      window.location.replace('/');
    }
  }, []);

  const clearError = useCallback(() => {
    setState(s => ({ ...s, error: null }));
  }, []);

  return (
    <AuthContext.Provider value={{ ...state, login, loginWithOidc, logout, refresh, clearError }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
