'use client';
import * as React from 'react';
import {
  LayoutGrid, Users, Bot, ListChecks, Wrench, Play, ScrollText,
  Activity, Clock, KanbanSquare, BookOpen, FileCode, Share2,
  Brain, Settings, UserPlus, Upload, Download, FolderTree,
  ChevronLeft, ChevronRight, Palette, Languages, FolderPlus,
  Trash2, Check, X,
} from 'lucide-react';
import { Tab, TabId } from '@/lib/tabs';

interface SidebarProps {
  tabs: Tab[];
  activeId: TabId | string;
  onSelect: (id: string) => void;
  collapsed: boolean;
  onToggleCollapsed: () => void;
  buildLabel?: string;
}

// Lucide icons per tab id (retro terminal aesthetic — keep stroke 1.75)
// Lucide's LucideProps.size/strokeWidth are `string | number`, so we mirror that here.
const ICON_MAP: Record<string, React.ComponentType<{ size?: number | string; strokeWidth?: number | string }>> = {
  overview: LayoutGrid,
  crews: Users,
  agents: Bot,
  tasks: ListChecks,
  tools: Wrench,
  kickoff: Play,
  results: ScrollText,
  monitoring: Activity,
  scheduler: Clock,
  kanban: KanbanSquare,
  knowledge: BookOpen,
  templates: FileCode,
  graph: Share2,
  llm: Brain,
  env: Settings,
  users: UserPlus,
  import: Upload,
  export: Download,
  categories: FolderTree,
  settings: Settings,
};

// Theme options (matching shizoai-streamlit theme_manager.py themes)
export const THEMES = [
  { id: 'default',  label: 'Default',  css: '' },
  { id: 'solarized',label: 'Solarized',css: ':root{--bg-0:#002b36;--bg-1:#073642;--bg-2:#0a4554;--bg-3:#0d5466;--amber:#b58900;--cyan:#268bd2;--green:#859900;--red:#dc322f;--fg-0:#eee8d5;--fg-1:#93a1a1;--fg-2:#586e75;--border:#0d5466;--border-bright:#268bd2}' },
  { id: 'monokai', label: 'Monokai', css: ':root{--bg-0:#1e1f1c;--bg-1:#272822;--bg-2:#2e2f28;--bg-3:#3e3d32;--amber:#fd971f;--cyan:#66d9ef;--green:#a6e22e;--red:#f92672;--fg-0:#f8f8f2;--fg-1:#cfcfc2;--fg-2:#75715e;--border:#3e3d32;--border-bright:#fd971f}' },
  { id: 'light',   label: 'Light',    css: ':root{--bg-0:#ffffff;--bg-1:#f6f6f6;--bg-2:#ececec;--bg-3:#e0e0e0;--amber:#cc7a00;--cyan:#0088cc;--green:#228b22;--red:#cc2222;--fg-0:#222;--fg-1:#444;--fg-2:#888;--border:#d0d0d0;--border-bright:#888}' },
];

export function applyTheme(themeId: string) {
  const theme = THEMES.find((t) => t.id === themeId) ?? THEMES[0];
  let styleEl = document.getElementById('shizoai-theme-style') as HTMLStyleElement | null;
  if (!styleEl) {
    styleEl = document.createElement('style');
    styleEl.id = 'shizoai-theme-style';
    document.head.appendChild(styleEl);
  }
  styleEl.textContent = theme.css;
  try { localStorage.setItem('shizoai.theme', themeId); } catch {}
}

export function getStoredTheme(): string {
  if (typeof window === 'undefined') return 'default';
  try { return localStorage.getItem('shizoai.theme') ?? 'default'; } catch { return 'default'; }
}

const LANGS = [
  { id: 'en', label: 'EN' },
  { id: 'de', label: 'DE' },
];

export function applyLang(lang: string) {
  try { localStorage.setItem('shizoai.lang', lang); } catch {}
  // Minimal i18n hook: translate the few static labels we own in the sidebar.
  // Pages can read this via localStorage and translate their own strings.
  document.documentElement.lang = lang;
}

export function getStoredLang(): string {
  if (typeof window === 'undefined') return 'en';
  try { return localStorage.getItem('shizoai.lang') ?? 'en'; } catch { return 'en'; }
}

export function Sidebar({
  tabs,
  activeId,
  onSelect,
  collapsed,
  onToggleCollapsed,
  buildLabel,
}: SidebarProps) {
  const [oidcEnabled, setOidcEnabled] = React.useState<boolean | null>(null);
  const [providerName, setProviderName] = React.useState<string>('');
  const [theme, setTheme] = React.useState<string>(getStoredTheme());
  const [lang, setLang] = React.useState<string>(getStoredLang());

  // Load OIDC status from /api/auth/status — cached 5min in localStorage
  // to avoid hitting the network on every Sidebar mount (which happens
  // on every page navigation). Falls invalidate with localStorage flag.
  React.useEffect(() => {
    const CACHE_KEY = 'shizoai.oidc_status';
    const TTL_MS = 5 * 60_000;
    try {
      const raw = localStorage.getItem(CACHE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Date.now() - (parsed.ts || 0) < TTL_MS) {
          setOidcEnabled(Boolean(parsed.oidc_enabled));
          setProviderName(parsed.provider_name || 'Authentik');
          return; // use cache
        }
      }
    } catch { /* fall through to fetch */ }

    fetch('/api/auth/status', { credentials: 'include' })
      .then((r) => r.ok ? r.json() : null)
      .then((s) => {
        if (s) {
          setOidcEnabled(Boolean(s.oidc_enabled));
          setProviderName('Authentik');
          try { localStorage.setItem(CACHE_KEY, JSON.stringify({ ts: Date.now(), oidc_enabled: Boolean(s.oidc_enabled), provider_name: 'Authentik' })); } catch {}
        }
      })
      .catch(() => setOidcEnabled(false));
  }, []);

  // Apply theme on change
  React.useEffect(() => { applyTheme(theme); }, [theme]);
  React.useEffect(() => { applyLang(lang); }, [lang]);

  const grouped = React.useMemo(() => {
    const buckets = new Map<string, Tab[]>();
    for (const tab of tabs) {
      const arr = buckets.get(tab.group) ?? [];
      arr.push(tab);
      buckets.set(tab.group, arr);
    }
    return Array.from(buckets.entries());
  }, [tabs]);

  const cycleLang = () => {
    const idx = LANGS.findIndex((l) => l.id === lang);
    const next = LANGS[(idx + 1) % LANGS.length].id;
    setLang(next);
  };

  const cycleTheme = () => {
    const idx = THEMES.findIndex((t) => t.id === theme);
    const next = THEMES[(idx + 1) % THEMES.length].id;
    setTheme(next);
  };

  return (
    <aside className="app-sidebar">
      {/* Brand header — logo + name + version pill (akel-style) */}
      <div className="sb-brand">
        <div className="sb-brand-logo">
          <img src="/shizoai-logo.png" alt="ShizoAI" />
        </div>
        <div className="sb-brand-text">
          <div className="sb-brand-name">SHIZOAI</div>
          <div className="sb-brand-sub">STUDIO</div>
        </div>
      </div>

      {/* OIDC info badge — mirrors Streamlit's _draw_oidc_info in sidebar */}
      {!collapsed && (
        <div className="sb-oidc">
          <span className={`sb-oidc-dot ${oidcEnabled ? 'on' : 'off'}`} />
          <span className="sb-oidc-text">
            {oidcEnabled === null ? '… checking'
              : oidcEnabled ? `${providerName || 'OIDC'} ready`
              : 'OIDC disabled'}
          </span>
        </div>
      )}

      {/* Nav */}
      <nav className="sb-nav">
        {grouped.map(([group, items]) => (
          <div key={group} className="sb-group">
            <div className="sb-group-label">
              <span className="sb-group-label-text">{group}</span>
            </div>
            {items.map(tab => {
              const Icon = ICON_MAP[tab.id] ?? LayoutGrid;
              const isActive = activeId === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => onSelect(tab.id)}
                  className={`sb-item ${isActive ? 'active' : ''}`}
                  title={collapsed ? tab.label : undefined}
                  aria-current={isActive ? 'page' : undefined}
                >
                  <span className="sb-icon">
                    <Icon size={16} strokeWidth={1.75} />
                  </span>
                  <span className="sb-item-label">{tab.label}</span>
                </button>
              );
            })}
          </div>
        ))}
      </nav>

      {/* Footer — theme/lang toggles + collapse + build label */}
      <div className="sb-footer">
        {!collapsed && (
          <div className="sb-controls">
            <button
              type="button"
              className="sb-control-btn"
              onClick={cycleTheme}
              title={`Theme: ${THEMES.find((t) => t.id === theme)?.label}`}
              data-tip={`Theme: ${THEMES.find((t) => t.id === theme)?.label} (click to cycle)`}
            >
              <Palette size={12} strokeWidth={2} />
              <span>{THEMES.find((t) => t.id === theme)?.label}</span>
            </button>
            <button
              type="button"
              className="sb-control-btn"
              onClick={cycleLang}
              title={`Lang: ${lang.toUpperCase()}`}
              data-tip={`Lang: ${lang.toUpperCase()} (click to cycle)`}
            >
              <Languages size={12} strokeWidth={2} />
              <span>{lang.toUpperCase()}</span>
            </button>
          </div>
        )}
        <button
          type="button"
          onClick={onToggleCollapsed}
          className="sb-collapse-btn"
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          title={collapsed ? 'Expand' : 'Collapse'}
        >
          {collapsed ? (
            <ChevronRight size={14} strokeWidth={2} />
          ) : (
            <ChevronLeft size={14} strokeWidth={2} />
          )}
          <span className="sb-collapse-btn-label">collapse</span>
        </button>
        {buildLabel && (
          <div className="sb-build-label">{buildLabel}</div>
        )}
      </div>
    </aside>
  );
}

// ── Inline Category Management (extracts Streamlit sidebar CategoryManager into React) ──
export function SidebarCategoryManager({
  refreshKey, onChanged,
}: {
  refreshKey?: number;
  onChanged?: () => void;
}) {
  const [categories, setCategories] = React.useState<any[]>([]);
  const [newName, setNewName] = React.useState('');
  const [newDesc, setNewDesc] = React.useState('');
  const [busy, setBusy] = React.useState(false);
  const [err, setErr] = React.useState<string | null>(null);

  async function load() {
    try {
      const res = await fetch('/api/categories', { credentials: 'include' });
      if (res.ok) setCategories(await res.json());
    } catch {}
  }
  React.useEffect(() => { load(); }, [refreshKey]);

  async function create() {
    if (!newName.trim()) { setErr('Name required'); return; }
    setBusy(true);
    try {
      const res = await fetch('/api/categories', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: newName.trim(), description: newDesc.trim() || null }),
      });
      if (!res.ok) throw new Error(await res.text());
      setNewName(''); setNewDesc(''); setErr(null);
      await load(); onChanged?.();
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }

  async function update(id: number | string, name: string, description: string) {
    setBusy(true);
    try {
      const res = await fetch(`/api/categories/${id}`, {
        method: 'PATCH',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, description }),
      });
      if (!res.ok) throw new Error(await res.text());
      await load(); onChanged?.();
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }

  async function remove(id: number | string) {
    if (!confirm('Delete this category?')) return;
    setBusy(true);
    try {
      const res = await fetch(`/api/categories/${id}`, { method: 'DELETE', credentials: 'include' });
      if (!res.ok) throw new Error(await res.text());
      await load(); onChanged?.();
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }

  return (
    <div className="sb-catmgr">
      <div className="sb-catmgr-head">// categories</div>
      <input
        className="sb-catmgr-input"
        placeholder="new category name"
        value={newName}
        onChange={(e) => setNewName(e.target.value)}
      />
      <input
        className="sb-catmgr-input"
        placeholder="description (optional)"
        value={newDesc}
        onChange={(e) => setNewDesc(e.target.value)}
      />
      <button className="btn btn-sm btn-primary sb-catmgr-create" onClick={create} disabled={busy}>
        <FolderPlus size={12} strokeWidth={2} /> create
      </button>
      {err && <div className="hint" style={{ color: 'var(--red)' }}>{err}</div>}
      <div className="sb-catmgr-list">
        {categories.map((c: any) => (
          <CategoryRow key={c.id} cat={c} onSave={update} onDelete={remove} disabled={busy} />
        ))}
      </div>
    </div>
  );
}

function CategoryRow({ cat, onSave, onDelete, disabled }: any) {
  const [editing, setEditing] = React.useState(false);
  const [name, setName] = React.useState(cat.name || '');
  const [desc, setDesc] = React.useState(cat.description || '');
  return (
    <div className="sb-catmgr-row">
      {editing ? (
        <>
          <input className="sb-catmgr-input" value={name} onChange={(e) => setName(e.target.value)} />
          <input className="sb-catmgr-input" value={desc} onChange={(e) => setDesc(e.target.value)} placeholder="description" />
          <div style={{ display: 'flex', gap: 4 }}>
            <button className="btn btn-sm btn-primary" disabled={disabled} onClick={async () => { await onSave(cat.id, name, desc); setEditing(false); }}>
              <Check size={12} />
            </button>
            <button className="btn btn-sm btn-ghost" onClick={() => setEditing(false)}>
              <X size={12} />
            </button>
          </div>
        </>
      ) : (
        <>
          <div className="sb-catmgr-name" title={cat.description || ''}>{cat.name}</div>
          <div style={{ display: 'flex', gap: 4 }}>
            <button className="btn btn-sm btn-ghost" onClick={() => setEditing(true)}>edit</button>
            <button className="btn btn-sm btn-danger" onClick={() => onDelete(cat.id)} disabled={disabled}>
              <Trash2 size={12} />
            </button>
          </div>
        </>
      )}
    </div>
  );
}