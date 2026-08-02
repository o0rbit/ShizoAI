'use client';
import { useEffect, useMemo, useState } from 'react';
import { Page, ErrBanner, Panel } from '@/components/Page';
import {
  Button, TextInput, Columns, useToast, ToastContainer,
  DataTable, FilterBar, StatusPill, CopyButton, ConfirmButton, EmptyState,
  useLocalStorage, useTheme,
} from '@/lib/ui';
import { getAuthStatus, getMe, getOIDCDiscovery, getUserPrefs, setUserPref, clearAllUserPrefs, UserPrefs } from '@/lib/api';
import { Save, Download, Upload, Trash2, RefreshCw, Database } from 'lucide-react';
import { ProtectedPage } from "@/components/ProtectedPage";

const ALL_LOCALSTORAGE_KEYS = [
  'shizoai.theme',
  'shizoai.lang',
  'shizoai.bearer',
  'shizoai.collapsed',
  'shizoai.favorites',
  'shizoai.defaultCrewFilter',
  'shizoai.lastVisited',
  'shizoai.layoutMode',
  'shizoai.zoomLevel',
  'shizoai.kanbanView',
];

const PREFS_DESCRIPTION: Record<string, string> = {
  'shizoai.theme': 'UI color theme (default/solarized/monokai/light)',
  'shizoai.lang': 'UI language (en/de)',
  'shizoai.bearer': 'Auth bearer token (auto-managed — clearing forces re-login)',
  'shizoai.collapsed': 'Sidebar collapsed state (true/false)',
  'shizoai.favorites': 'Starred entity names (comma-separated)',
  'shizoai.defaultCrewFilter': 'Default crew-filter applied on lists',
  'shizoai.lastVisited': 'Last visited tab/route for resume-on-reload',
  'shizoai.layoutMode': 'Graph view layout (radial/force/hierarchical/grid/circular)',
  'shizoai.zoomLevel': 'Graph zoom level (0.5-3.0)',
  'shizoai.kanbanView': 'Kanban view mode (kanban/kickoffs)',
};

function InnerSettingsPage() {
  const [oidcEnabled, setOidcEnabled] = useState(false);
  const [oidcInfo, setOidcInfo] = useState<any>(null);
  const [me, setMe] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const { toasts, push, pause, resume, dismiss } = useToast();

  // Use the new useLocalStorage hook for reactive prefs
  const [theme, setTheme] = useLocalStorage<string>('shizoai.theme', 'default');
  const [lang, setLang] = useLocalStorage<string>('shizoai.lang', 'en');
  const { theme: themeHook, setTheme: setThemeHook } = useTheme();
  const [favoritesInput, setFavoritesInput] = useState<string>('');
  const [defaultCrewFilter, setDefaultCrewFilter] = useState<string>('');
  // LocalStorage snapshot for the "all keys" table (re-renders on storage events)
  const [snapshot, setSnapshot] = useState<Record<string, string>>(() => {
    if (typeof window === 'undefined') return {};
    const out: Record<string, string> = {};
    for (const k of ALL_LOCALSTORAGE_KEYS) {
      const v = localStorage.getItem(k);
      if (v !== null) out[k] = v;
    }
    return out;
  });

  // Re-snapshot localStorage on storage events (cross-tab + same-tab via api.ts)
  useEffect(() => {
    if (typeof window === 'undefined') return;
    const updateSnapshot = () => {
      const out: Record<string, string> = {};
      for (const k of ALL_LOCALSTORAGE_KEYS) {
        const v = localStorage.getItem(k);
        if (v !== null) out[k] = v;
      }
      setSnapshot(out);
    };
    window.addEventListener('storage', updateSnapshot);
    return () => window.removeEventListener('storage', updateSnapshot);
  }, []);

  async function refresh() {
    setBusy(true); setErr(null);
    try {
      const [s, d, m] = await Promise.all([
        getAuthStatus().catch(() => null),
        getOIDCDiscovery().catch(() => null),
        getMe().catch(() => null),
      ]);
      if (s) setOidcEnabled(Boolean(s.oidc_enabled));
      setOidcInfo(d);
      setMe(m);
      setFavoritesInput(localStorage.getItem('shizoai.favorites') || '');
      setDefaultCrewFilter(localStorage.getItem('shizoai.defaultCrewFilter') || '');
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }
  useEffect(() => { refresh(); }, []);

  function clearPref(key: string) {
    try {
      setUserPref(key.replace('shizoai.', '') as any, '' as any); // sets empty -> not removed
      // For pure clear: use localStorage directly + manual event dispatch
      localStorage.removeItem(key);
      window.dispatchEvent(new StorageEvent('storage', { key, newValue: null }));
      push(`Cleared ${key}`, 'success');
    } catch (e: any) {
      push(`Clear failed: ${String(e?.message || e)}`, 'error');
    }
  }

  function exportAllPrefs() {
    const out: Record<string, string> = {};
    for (const k of ALL_LOCALSTORAGE_KEYS) {
      const v = localStorage.getItem(k);
      if (v !== null) out[k] = v;
    }
    const blob = new Blob([JSON.stringify(out, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `shizoai-prefs-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
    push(`Exported ${Object.keys(out).length} preferences`, 'success');
  }

  function importAllPrefs() {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.json';
    input.onchange = async (e: any) => {
      const file = e.target.files?.[0];
      if (!file) return;
      try {
        const text = await file.text();
        const data = JSON.parse(text);
        let count = 0;
        let rejected = 0;
        for (const [k, v] of Object.entries(data)) {
          if (ALL_LOCALSTORAGE_KEYS.includes(k)) {
            // Security: don't allow bearer token to be imported from arbitrary file
            if (k === 'shizoai.bearer') {
              rejected++;
              continue;
            }
            try {
              localStorage.setItem(k, String(v));
              window.dispatchEvent(new StorageEvent('storage', { key: k, newValue: String(v) }));
              count++;
            } catch { rejected++; }
          } else {
            rejected++;
          }
        }
        if (rejected > 0) {
          push(`Imported ${count} (rejected ${rejected}: bearer tokens + unknown keys not imported)`, 'warning');
        } else {
          push(`Imported ${count} preferences`, 'success');
        }
      } catch (err: any) {
        push(`Import failed: ${String(err?.message || err)}`, 'error');
      }
    };
    input.click();
  }

  function clearAllPrefs() {
    try {
      clearAllUserPrefs();
      // clearAllUserPrefs dispatches events; force-refresh snapshot
      setSnapshot({});
      push('Cleared all preferences', 'success');
    } catch (e: any) {
      push(`Clear failed: ${String(e?.message || e)}`, 'error');
    }
  }

  const tabs = ['profile', 'auth', 'preferences', 'themes', 'about'];
  const [activeTab, setActiveTab] = useState(0);

  return (
    <Page
      title="settings"
      subtitle="user profile · auth · preferences · theme"
      status={busy ? 'busy' : 'ok'}
      statusText={busy ? 'syncing' : 'ready'}
      actions={
        <>
          <Button label="↻ refresh" variant="ghost" onClick={refresh} />
          <Button label="⬇ export" variant="ghost" onClick={exportAllPrefs} />
        </>
      }
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      <FilterBar
        chips={tabs.map((t, i) => ({ key: `tab-${t}`, label: t, value: activeTab === i ? true : null, color: 'var(--amber)' }))}
        onChipToggle={(chip) => {
          const idx = tabs.indexOf(chip.key.replace('tab-', ''));
          if (idx >= 0) setActiveTab(idx);
        }}
      />

      {activeTab === 0 && (
        <Panel title="// user profile">
          {me ? (
            <DataTable
              rows={[
                { id: 'username', label: 'Username', value: me.username, color: 'var(--amber)' },
                { id: 'role',     label: 'Role',     value: me.is_admin ? 'ADMIN' : 'USER', color: me.is_admin ? 'var(--green)' : 'var(--cyan)' },
                { id: 'email',    label: 'Email',    value: me.email || '—', color: 'var(--fg-0)' },
                { id: 'display',  label: 'Display Name', value: me.display_name || me.username, color: 'var(--fg-0)' },
              ]}
              columns={[
                { key: 'label', label: 'Field', width: '30%' },
                { key: 'value', label: 'Value', render: (r: any) => (
                  <span style={{ color: r.color, fontWeight: 600 }}>
                    {r.value}
                    <CopyButton value={String(r.value)} label="" showToast={push} />
                  </span>
                ) },
              ]}
            />
          ) : (
            <EmptyState
              variant="default"
              title="// loading profile…"
              message="Fetching /api/auth/me"
            />
          )}
        </Panel>
      )}

      {activeTab === 1 && (
        <Panel title="// authentication">
          <DataTable
            rows={[
              { id: 'native', label: 'Native Login', value: 'enabled', color: 'var(--green)' },
              { id: 'oidc',   label: 'OIDC (Authentik)', value: oidcEnabled ? 'enabled' : 'disabled', color: oidcEnabled ? 'var(--green)' : 'var(--red-dim)' },
              { id: 'issuer', label: 'OIDC Issuer', value: oidcInfo?.issuer || '—', color: 'var(--cyan)', mono: true },
              { id: 'auth',   label: 'Authorization Endpoint', value: oidcInfo?.authorization_endpoint || '—', color: 'var(--fg-1)', mono: true },
              { id: 'token',  label: 'Token Endpoint', value: oidcInfo?.token_endpoint || '—', color: 'var(--fg-1)', mono: true },
            ]}
            columns={[
              { key: 'label', label: 'Setting', width: '30%' },
              { key: 'value', label: 'Status', render: (r: any) => (
                <span style={{ color: r.color, fontFamily: r.mono ? 'var(--font-mono)' : undefined, fontSize: r.mono ? 10 : 12 }}>
                  {r.value}
                </span>
              ) },
            ]}
          />
        </Panel>
      )}

      {activeTab === 2 && (
        <>
          <Panel title="// preferences (localStorage)">
            <div style={{ display: 'flex', gap: 8, marginBottom: 8 }}>
              <Button label="⬇ export all" onClick={exportAllPrefs} />
              <Button label="⬆ import" variant="ghost" onClick={importAllPrefs} />
              <ConfirmButton label="clear all" confirmLabel="clear all prefs" danger="warning" onConfirm={clearAllPrefs} />
            </div>
            <DataTable
              rows={ALL_LOCALSTORAGE_KEYS.map(k => ({
                key: k,
                description: PREFS_DESCRIPTION[k] || '',
                value: snapshot[k] || '—',
                isSet: k in snapshot,
              }))}
              compact
              pageSize={20}
              columns={[
                { key: 'key', label: 'Key', width: '22%', render: (r: any) => <code style={{ color: 'var(--cyan)', fontSize: 11 }}>{r.key}</code> },
                { key: 'description', label: 'Description', render: (r: any) => <span style={{ color: 'var(--fg-2)', fontSize: 10, fontStyle: 'italic' }}>{r.description}</span> },
                { key: 'value', label: 'Value', render: (r: any) => (
                  <span style={{ color: r.value === '—' ? 'var(--fg-2)' : 'var(--fg-0)', fontSize: 10, fontFamily: 'var(--font-mono)' }}>
                    {r.value.length > 60 ? r.value.slice(0, 58) + '…' : r.value}
                  </span>
                ) },
                { key: 'isSet', label: 'Status', width: '12%', render: (r: any) => <StatusPill status={r.isSet ? 'enabled' : 'disabled'} label={r.isSet ? 'set' : 'unset'} /> },
                { key: 'actions', label: 'Actions', width: '20%', align: 'right', render: (r: any) => (
                  <div className="dt-actions">
                    {r.isSet && r.key !== 'shizoai.bearer' && <CopyButton value={r.value} label="copy" showToast={push} />}
                    {r.key === 'shizoai.bearer' && <span className="hint" style={{ fontSize: 9 }}>(auth-managed)</span>}
                    {r.isSet && <ConfirmButton label="clear" confirmLabel="clear?" danger="warning" onConfirm={() => clearPref(r.key)} />}
                  </div>
                ) },
              ]}
            />
          </Panel>

          <Panel title="// editable preferences">
            <Columns sizes={[1, 1]}>
              <div>
                <div className="hint">// favorites (comma-separated entity names)</div>
                <TextInput value={favoritesInput} onChange={setFavoritesInput} placeholder="crew-foo, agent-bar, task-baz" />
                <div style={{ marginTop: 6 }}>
                  <Button label="save favorites" variant="primary" onClick={() => {
                    setUserPref('favorites' as any, favoritesInput as any);
                    push('Favorites saved', 'success');
                  }} />
                </div>
              </div>
              <div>
                <div className="hint">// default crew filter (across pages)</div>
                <TextInput value={defaultCrewFilter} onChange={setDefaultCrewFilter} placeholder="my-favorite-crew" />
                <div style={{ marginTop: 6 }}>
                  <Button label="save default" variant="primary" onClick={() => {
                    setUserPref('defaultCrewFilter' as any, defaultCrewFilter as any);
                    push('Default crew filter saved', 'success');
                  }} />
                </div>
              </div>
            </Columns>
          </Panel>
        </>
      )}

      {activeTab === 3 && (
        <Panel title="// theme & language">
          <p className="hint" style={{ marginBottom: 8 }}>
            // theme + language are switched in the sidebar (palette + globe icons).
            <br />// current: theme = <span style={{ color: 'var(--amber)' }}>{theme}</span>, lang = <span style={{ color: 'var(--cyan)' }}>{lang}</span>
          </p>
          <Columns sizes={[1, 1]}>
            <div>
              <Button label={`switch to ${theme === 'default' ? 'solarized' : 'default'}`} variant="ghost" onClick={() => {
                const next = theme === 'default' ? 'solarized' : 'default';
                setTheme(next);
                push(`Theme → ${next}`, 'success');
              }} />
            </div>
            <div>
              <Button label={`switch to ${lang === 'en' ? 'de' : 'en'}`} variant="ghost" onClick={() => {
                const next = lang === 'en' ? 'de' : 'en';
                setLang(next);
                document.documentElement.lang = next;
                push(`Language → ${next === 'de' ? 'Deutsch' : 'English'}`, 'success');
              }} />
            </div>
          </Columns>
        </Panel>
      )}

      {activeTab === 4 && (
        <Panel title="// about">
          <DataTable
            rows={[
              { id: 'build', label: 'Build', value: 'v5.71', color: 'var(--amber)' },
              { id: 'env',   label: 'Environment', value: 'shizoai-react', color: 'var(--fg-0)' },
              { id: 'fw',    label: 'Framework', value: 'Next.js 14.2.3 + React 18.3.1', color: 'var(--cyan)' },
              { id: 'theme', label: 'Theme Color', value: 'orange (--amber #ffb000)', color: 'var(--amber)' },
              { id: 'phase', label: 'UI Tuning Phase', value: '4.4 (DataTable + Kanban + Graph rewrites)', color: 'var(--green)' },
              { id: 'checkup', label: 'Check-up Pass', value: 'Round 2 (rate-limit, idempotency, hardening)', color: 'var(--cyan)' },
            ]}
            columns={[
              { key: 'label', label: 'Field', width: '30%' },
              { key: 'value', label: 'Value', render: (r: any) => <span style={{ color: r.color }}>{r.value}</span> },
            ]}
          />
        </Panel>
      )}
    </Page>
  );
}

export default function SettingsPage() {
  return (
    <ProtectedPage>
      <InnerSettingsPage />
    </ProtectedPage>
  );
}