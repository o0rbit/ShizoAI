export type TabId =
  | 'overview' | 'crews' | 'agents' | 'tasks' | 'tools'
  | 'kickoff' | 'results' | 'monitoring' | 'scheduler'
  | 'knowledge' | 'templates' | 'graph' | 'kanban' | 'llm'
  | 'env' | 'users' | 'import' | 'export' | 'import-export' | 'categories'
  | 'settings';

export interface Tab {
  id: TabId;
  label: string;
  group: string;
  adminOnly?: boolean;
}

export const TABS: Tab[] = [
  // AGENTS / ENTITIES
  { id: 'overview',   label: 'overview',   group: '// agents' },
  { id: 'crews',      label: 'crews',      group: '// agents' },
  { id: 'agents',     label: 'agents',     group: '// agents' },
  { id: 'tasks',      label: 'tasks',      group: '// agents' },
  { id: 'tools',      label: 'tools',      group: '// agents' },

  // OPERATIONS
  { id: 'kickoff',    label: 'kickoff',    group: '// operations' },
  { id: 'results',    label: 'results',    group: '// operations' },
  { id: 'monitoring', label: 'monitoring', group: '// operations' },
  { id: 'scheduler',  label: 'scheduler',  group: '// operations' },
  { id: 'kanban',     label: 'kanban',     group: '// operations' },
  { id: 'graph',      label: 'graph',      group: '// operations' },

  // AGENTS / ENTITIES (data-bearing views sit here alongside crew/agent/task/tool)
  { id: 'knowledge',  label: 'knowledge',  group: '// agents' },
  { id: 'templates',  label: 'templates',  group: '// agents' },

  // CONFIG
  { id: 'llm',        label: 'llm',        group: '// config' },
  { id: 'env',        label: 'env',        group: '// config' },
  { id: 'settings',   label: 'settings',   group: '// config' },
  { id: 'users',      label: 'users',      group: '// config', adminOnly: true },
  { id: 'categories', label: 'categories', group: '// config', adminOnly: true },
  { id: 'import-export', label: 'import / export', group: '// config', adminOnly: true },
];

export function tabFromHash(hash: string): TabId {
  const id = hash.replace(/^#/, '') as TabId;
  return (TABS.find(t => t.id === id)?.id) || 'overview';
}
