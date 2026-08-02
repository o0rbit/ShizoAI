'use client';
import { useEffect, useMemo, useRef, useState } from 'react';
import { Search, FileText, Layers, Activity, Clock, Bot, Users, Wrench, BookOpen, KanbanSquare, Share2, Brain, Settings, Upload, Download, FolderTree, UserPlus, ScrollText, Play, Database, Code2 } from 'lucide-react';

// ============================================================================
// Command Palette — global Cmd/Ctrl+K modal with fuzzy search + navigation
// ============================================================================

interface CommandItem {
  id: string;
  label: string;
  hint?: string;
  icon: any;
  group: string;
  action: () => void;
}

const NAV_ITEMS: CommandItem[] = [
  { id: 'overview',    label: 'Overview',     hint: 'main dashboard',         icon: Layers,      group: 'navigation', action: () => location.href = '/' },
  { id: 'crews',       label: 'Crews',        hint: 'manage crews',           icon: Users,       group: 'navigation', action: () => location.href = '/crews' },
  { id: 'agents',      label: 'Agents',       hint: 'manage agents',          icon: Bot,         group: 'navigation', action: () => location.href = '/agents' },
  { id: 'tasks',       label: 'Tasks',        hint: 'manage tasks',           icon: FileText,    group: 'navigation', action: () => location.href = '/tasks' },
  { id: 'tools',       label: 'Tools',        hint: 'native / awesome / mcp', icon: Wrench,      group: 'navigation', action: () => location.href = '/tools' },
  { id: 'kickoff',     label: 'Kickoff',      hint: 'run a crew',             icon: Play,        group: 'navigation', action: () => location.href = '/kickoff' },
  { id: 'results',     label: 'Results',      hint: 'kickoff history',        icon: ScrollText,  group: 'navigation', action: () => location.href = '/results' },
  { id: 'monitoring',  label: 'Monitoring',   hint: 'system metrics',         icon: Activity,    group: 'navigation', action: () => location.href = '/monitoring' },
  { id: 'scheduler',   label: 'Scheduler',    hint: 'cron jobs',              icon: Clock,       group: 'navigation', action: () => location.href = '/scheduler' },
  { id: 'kanban',      label: 'Kanban',       hint: 'entity board',           icon: KanbanSquare,group: 'navigation', action: () => location.href = '/kanban' },
  { id: 'graph',       label: 'Graph',        hint: 'crew/agent/task graph',  icon: Share2,      group: 'navigation', action: () => location.href = '/graph' },
  { id: 'knowledge',   label: 'Knowledge',    hint: 'upload files',           icon: BookOpen,    group: 'navigation', action: () => location.href = '/knowledge' },
  { id: 'templates',   label: 'Templates',    hint: 'crew templates',         icon: Code2,       group: 'navigation', action: () => location.href = '/templates' },
  { id: 'llm',         label: 'LLM',          hint: 'providers',              icon: Brain,       group: 'navigation', action: () => location.href = '/llm' },
  { id: 'env',         label: 'Env',          hint: 'env vars',               icon: Database,    group: 'navigation', action: () => location.href = '/env' },
  { id: 'users',       label: 'Users',        hint: 'manage users',           icon: UserPlus,    group: 'admin',      action: () => location.href = '/users' },
  { id: 'import',      label: 'Import',       hint: 'import yaml/json',       icon: Upload,      group: 'admin',      action: () => location.href = '/import' },
  { id: 'export',      label: 'Export',       hint: 'export yaml/json/zip',   icon: Download,    group: 'admin',      action: () => location.href = '/export' },
  { id: 'categories',  label: 'Categories',   hint: 'manage categories',      icon: FolderTree,  group: 'admin',      action: () => location.href = '/categories' },
  { id: 'settings',    label: 'Settings',     hint: 'preferences',            icon: Settings,    group: 'admin',      action: () => location.href = '/settings' },
];

const ACTION_ITEMS: CommandItem[] = [
  { id: 'reload',         label: 'Reload page',           hint: 'refresh current view',   icon: Activity,    group: 'actions', action: () => location.reload() },
  { id: 'toggle-theme',   label: 'Toggle theme',          hint: 'cycle: default → solarized → monokai → light', icon: Settings, group: 'actions', action: () => {
    const themes = ['default', 'solarized', 'monokai', 'light'];
    const cur = localStorage.getItem('shizoai.theme') || 'default';
    const next = themes[(themes.indexOf(cur) + 1) % themes.length];
    localStorage.setItem('shizoai.theme', next);
    location.reload();
  }},
  { id: 'toggle-lang',    label: 'Toggle language',       hint: 'cycle: en ↔ de',          icon: Settings,    group: 'actions', action: () => {
    const cur = localStorage.getItem('shizoai.lang') || 'en';
    const next = cur === 'en' ? 'de' : 'en';
    localStorage.setItem('shizoai.lang', next);
    document.documentElement.lang = next;
    location.reload();
  }},
  { id: 'clear-prefs',    label: 'Clear localStorage',   hint: 'reset all UI prefs',      icon: Settings,    group: 'actions', action: () => {
    if (confirm('Clear all localStorage? This resets all UI preferences.')) {
      localStorage.clear();
      location.reload();
    }
  }},
  { id: 'logout',         label: 'Logout',                hint: 'sign out',               icon: UserPlus,    group: 'actions', action: () => {
    fetch('/api/auth/logout', { method: 'POST', credentials: 'include' }).then(() => location.href = '/login');
  }},
];

const ALL_ITEMS = [...NAV_ITEMS, ...ACTION_ITEMS];

// Simple fuzzy search: case-insensitive substring + char-order matching
function fuzzyScore(query: string, target: string): number {
  if (!query) return 1;
  query = query.toLowerCase();
  target = target.toLowerCase();
  if (target.includes(query)) return 100 - target.indexOf(query);
  // char-by-char
  let qi = 0;
  for (let i = 0; i < target.length && qi < query.length; i++) {
    if (target[i] === query[qi]) qi++;
  }
  return qi === query.length ? 10 - (target.length - qi) : 0;
}

export function CommandPalette() {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [highlighted, setHighlighted] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  // Cmd/Ctrl+K to open
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        setOpen(o => !o);
      }
      if (e.key === 'Escape' && open) {
        setOpen(false);
      }
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [open]);

  // Reset state when opened
  useEffect(() => {
    if (open) {
      setQuery('');
      setHighlighted(0);
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  }, [open]);

  const results = useMemo(() => {
    if (!query.trim()) return ALL_ITEMS.slice(0, 12);
    return ALL_ITEMS
      .map(item => ({
        item,
        score: Math.max(fuzzyScore(query, item.label), fuzzyScore(query, item.hint || '') / 2),
      }))
      .filter(r => r.score > 0)
      .sort((a, b) => b.score - a.score)
      .slice(0, 12)
      .map(r => r.item);
  }, [query]);

  if (!open) return null;

  return (
    <div
      style={{
        position: 'fixed', inset: 0, zIndex: 500,
        background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(4px)',
        display: 'flex', alignItems: 'flex-start', justifyContent: 'center',
        paddingTop: '15vh',
      }}
      onClick={() => setOpen(false)}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          width: 580, maxWidth: '90vw', maxHeight: '70vh',
          background: 'var(--bg-0)', border: '1px solid var(--amber)',
          boxShadow: '0 8px 32px rgba(0,0,0,0.7), 0 0 0 1px var(--amber-glow)',
          display: 'flex', flexDirection: 'column',
          fontFamily: 'var(--font-mono)',
        }}
      >
        <div style={{
          padding: 10, borderBottom: '1px solid var(--border)',
          display: 'flex', alignItems: 'center', gap: 8,
        }}>
          <Search size={14} style={{ color: 'var(--amber)' }} />
          <input
            ref={inputRef}
            type="text"
            placeholder="// search pages, actions, settings…"
            value={query}
            onChange={(e) => { setQuery(e.target.value); setHighlighted(0); }}
            onKeyDown={(e) => {
              if (e.key === 'ArrowDown') { e.preventDefault(); setHighlighted(h => Math.min(h + 1, results.length - 1)); }
              if (e.key === 'ArrowUp') { e.preventDefault(); setHighlighted(h => Math.max(h - 1, 0)); }
              if (e.key === 'Enter') { e.preventDefault(); results[highlighted]?.action(); setOpen(false); }
            }}
            style={{
              flex: 1, background: 'transparent', border: 'none', outline: 'none',
              color: 'var(--fg-0)', fontSize: 14, fontFamily: 'var(--font-mono)',
            }}
          />
          <kbd style={{
            fontSize: 10, padding: '2px 6px', border: '1px solid var(--border)',
            background: 'var(--bg-1)', color: 'var(--fg-2)',
          }}>ESC</kbd>
        </div>
        <div style={{ flex: 1, overflowY: 'auto', padding: 4 }}>
          {results.length === 0 ? (
            <div style={{ padding: 16, textAlign: 'center', color: 'var(--fg-2)' }}>// no results</div>
          ) : (
            results.map((item, i) => {
              const Icon = item.icon;
              return (
                <div
                  key={item.id}
                  onClick={() => { item.action(); setOpen(false); }}
                  onMouseEnter={() => setHighlighted(i)}
                  style={{
                    padding: '8px 12px',
                    display: 'flex', alignItems: 'center', gap: 10,
                    background: i === highlighted ? 'rgba(255,176,0,0.12)' : 'transparent',
                    borderLeft: i === highlighted ? '2px solid var(--amber)' : '2px solid transparent',
                    cursor: 'pointer',
                    transition: 'background 80ms ease',
                  }}
                >
                  <Icon size={14} style={{ color: i === highlighted ? 'var(--amber)' : 'var(--fg-1)' }} />
                  <div style={{ flex: 1 }}>
                    <div style={{ color: 'var(--fg-0)', fontSize: 12 }}>{item.label}</div>
                    {item.hint && <div style={{ color: 'var(--fg-2)', fontSize: 10 }}>{item.hint}</div>}
                  </div>
                  <span style={{
                    fontSize: 9, padding: '1px 6px',
                    border: '1px solid var(--border)', color: 'var(--fg-2)',
                    textTransform: 'uppercase', letterSpacing: '0.05em',
                  }}>{item.group}</span>
                </div>
              );
            })
          )}
        </div>
        <div style={{
          padding: '6px 12px', borderTop: '1px solid var(--border)',
          fontSize: 10, color: 'var(--fg-2)',
          display: 'flex', justifyContent: 'space-between',
        }}>
          <span>↑↓ navigate · ↵ select</span>
          <span>cmd/ctrl+k toggle</span>
        </div>
      </div>
    </div>
  );
}