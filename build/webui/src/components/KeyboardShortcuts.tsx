'use client';
import { useEffect } from 'react';

// ============================================================================
// Keyboard Shortcuts — g+a → /agents, g+r → /results, etc.
// ============================================================================

const SHORTCUTS: Array<{ key: string; description: string; action: () => void }> = [
  { key: 'g+a', description: 'go to Agents',   action: () => location.href = '/agents' },
  { key: 'g+r', description: 'go to Results',  action: () => location.href = '/results' },
  { key: 'g+c', description: 'go to Crews',    action: () => location.href = '/crews' },
  { key: 'g+t', description: 'go to Tasks',    action: () => location.href = '/tasks' },
  { key: 'g+k', description: 'go to Kanban',   action: () => location.href = '/kanban' },
  { key: 'g+g', description: 'go to Graph',    action: () => location.href = '/graph' },
  { key: 'g+m', description: 'go to Monitoring', action: () => location.href = '/monitoring' },
  { key: 'g+s', description: 'go to Settings', action: () => location.href = '/settings' },
  { key: 'g+e', description: 'go to Env',      action: () => location.href = '/env' },
  { key: 'g+l', description: 'go to LLM',      action: () => location.href = '/llm' },
  { key: 'g+o', description: 'go to Kickoff',  action: () => location.href = '/kickoff' },
  { key: 'g+h', description: 'go to Scheduler', action: () => location.href = '/scheduler' },
  { key: 'g+n', description: 'go to Knowledge', action: () => location.href = '/knowledge' },
  { key: 'g+u', description: 'go to Tools',    action: () => location.href = '/tools' },
  { key: 'g+p', description: 'go to Templates', action: () => location.href = '/templates' },
  { key: 'g+w', description: 'go to Export',    action: () => location.href = '/export' },
  { key: 'g+i', description: 'go to Import',    action: () => location.href = '/import' },
  { key: 'r',   description: 'reload page',     action: () => location.reload() },
  { key: '?',   description: 'show shortcuts',  action: () => {
    const help = SHORTCUTS.map(s => `${s.key.padEnd(8)} ${s.description}`).join('\n');
    alert('Keyboard Shortcuts:\n\n' + help);
  }},
];

export function KeyboardShortcuts() {
  useEffect(() => {
    let lastKey: string | null = null;
    let lastKeyTime = 0;

    const handler = (e: KeyboardEvent) => {
      // Skip if typing in input/textarea
      const target = e.target as HTMLElement;
      if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable) return;
      if (e.metaKey || e.ctrlKey || e.altKey) return;

      const now = Date.now();
      // g+X pattern: within 800ms after 'g'
      if (lastKey === 'g' && now - lastKeyTime < 800) {
        const combo = `g+${e.key.toLowerCase()}`;
        const sc = SHORTCUTS.find(s => s.key === combo);
        if (sc) {
          e.preventDefault();
          sc.action();
          lastKey = null;
          return;
        }
      }
      // Single-key shortcuts
      const single = SHORTCUTS.find(s => s.key === e.key);
      if (single) {
        e.preventDefault();
        single.action();
        lastKey = null;
        return;
      }
      // Track 'g' as prefix
      if (e.key === 'g' || e.key === 'G') {
        lastKey = 'g';
        lastKeyTime = now;
      } else {
        lastKey = null;
      }
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, []);
  return null;
}