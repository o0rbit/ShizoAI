'use client';
import { useState, useEffect, type FormEvent } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/lib/auth';

export function LoginScreen() {
  const router = useRouter();
  const auth = useAuth();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);

  // Use auth.oidcAvailable from context (set by AuthProvider useEffect probe)
  const oidcAvailable = auth.oidcAvailable;

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    try {
      await auth.login(username, password);
      // BUG FIX (Monk pass 2026-07-25): router.push('/') from a /login
      // route races with LoginPage's own useEffect redirect, and
      // history.replaceState() bypasses Next.js router state — the URL
      // updates but the router still thinks we're on /login, so any
      // subsequent navigation (sidebar click, refresh) re-renders the
      // login screen. The only reliable fix is a full page navigation.
      // Use window.location.replace('/') so the back button doesn't
      // return to /login (replace, not assign).
      if (typeof window !== 'undefined') {
        window.location.replace('/');
      }
    } catch (e) {
      setBusy(false);
    }
  }

  function onOidc() {
    window.location.href = '/api/auth/oidc/start';
  }

  return (
    <div className="login-shell">
      <div className="login-box">
        <div style={{ textAlign: 'center', marginBottom: 16 }}>
          <img src="/shizoai-logo.png" alt="ShizoAI" style={{ maxWidth: 600, maxHeight: 180, width: 'auto', height: 'auto' }} />
        </div>
        <div className="login-title">SHIZOAI STUDIO</div>
        <div className="login-sub">// shield crew orchestration system</div>
        <form onSubmit={onSubmit}>
          <div className="form-row">
            <label>// username</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoFocus
              autoComplete="username"
              required
              disabled={busy}
            />
          </div>
          <div className="form-row">
            <label>// password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
              disabled={busy}
            />
          </div>
          {auth.error && (
            <div className="err-banner" style={{ marginTop: 8 }}>{auth.error}</div>
          )}
          <button
            className="btn btn-primary"
            type="submit"
            disabled={busy}
            style={{ width: '100%', justifyContent: 'center', marginTop: 12 }}
          >
            {busy ? '... auth' : '>> sign in'}
          </button>
        </form>
        <>
          <div className="login-sep">// or</div>
          <button
            className="login-oidc"
            onClick={onOidc}
            type="button"
            disabled={busy}
          >
            &gt;&gt; continue with authentik (oidc)
          </button>
        </>
      </div>
    </div>
  );
}

export default LoginScreen;
