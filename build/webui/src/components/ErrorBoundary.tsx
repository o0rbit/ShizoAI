'use client';
import * as React from 'react';
import { Component, ErrorInfo, ReactNode } from 'react';
import { t } from '@/lib/i18n';

interface State {
  hasError: boolean;
  error: Error | null;
  componentStack: string | null;
}

interface Props {
  children: ReactNode;
  fallback?: (error: Error, reset: () => void) => ReactNode;
}

/**
 * Catches uncaught React render errors and shows a clean fallback UI.
 * Prevents the whole page from going blank.
 *
 * Error reports are also sent to /api/client-errors (best-effort, won't
 * block the UI on failure).
 */
export class ErrorBoundary extends React.Component<Props, State> {
  state: State = { hasError: false, error: null, componentStack: null };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error, componentStack: null };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // Capture component stack for debugging
    (this as any).setState({ componentStack: info.componentStack ?? null });

    // Best-effort report to backend (non-blocking)
    if (typeof window !== 'undefined') {
      try {
        const payload = {
          message: error.message || String(error),
          stack: error.stack,
          componentStack: info.componentStack,
          path: window.location.pathname,
          ts: new Date().toISOString(),
        };
        // Use keepalive: true so the report survives page unload
        navigator.sendBeacon?.(
          '/api/client-errors',
          new Blob([JSON.stringify(payload)], { type: 'application/json' }),
        ) ?? fetch('/api/client-errors', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
          keepalive: true,
        }).catch(() => { /* best-effort */ });
      } catch { /* ignore */ }
    }
  }

  reset = (): void => {
    (this as any).setState({ hasError: false, error: null, componentStack: null });
  };

  render() {
    if (!(this as any).state.hasError || !(this as any).state.error) {
      return (this as any).props.children;
    }
    if ((this as any).props.fallback) {
      return (this as any).props.fallback((this as any).state.error, this.reset);
    }
    const { error, componentStack } = (this as any).state;
    return (
      <div
        style={{
          padding: 32,
          border: '1px solid var(--red)',
          background: 'var(--bg-1)',
          color: 'var(--fg-0)',
          fontFamily: 'var(--font-mono)',
          fontSize: 12,
          margin: 16,
        }}
        role="alert"
        aria-live="assertive"
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
          <span style={{ color: 'var(--red)', fontSize: 18 }}>⚠</span>
          <strong style={{ color: 'var(--red)' }}>{t('msg.error_toast', undefined, 'error')}</strong>
        </div>
        <div style={{ marginBottom: 8, fontWeight: 600 }}>{error.name}: {error.message}</div>
        {error.stack && (
          <pre
            style={{
              background: 'var(--bg-0)',
              padding: 12,
              border: '1px solid var(--border)',
              overflow: 'auto',
              maxHeight: 200,
              fontSize: 10,
              color: 'var(--fg-1)',
              whiteSpace: 'pre-wrap',
            }}
          >
            {error.stack.split('\n').slice(0, 8).join('\n')}
          </pre>
        )}
        {componentStack && (
          <details style={{ marginTop: 8 }}>
            <summary style={{ cursor: 'pointer', color: 'var(--cyan)' }}>component stack</summary>
            <pre
              style={{
                background: 'var(--bg-0)',
                padding: 8,
                border: '1px solid var(--border)',
                overflow: 'auto',
                maxHeight: 120,
                fontSize: 9,
                color: 'var(--fg-2)',
                whiteSpace: 'pre-wrap',
                marginTop: 4,
              }}
            >
              {componentStack}
            </pre>
          </details>
        )}
        <div style={{ marginTop: 12, display: 'flex', gap: 8 }}>
          <button
            type="button"
            className="btn btn-primary"
            onClick={this.reset}
          >
            {t('action.retry')}
          </button>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => {
              if (typeof window !== 'undefined') {
                window.location.href = '/';
              }
            }}
          >
            ↩ home
          </button>
        </div>
      </div>
    );
  }
}