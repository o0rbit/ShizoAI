'use client';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { AuthProvider, useAuth } from '@/lib/auth';
import { TABS, TabId, tabFromHash } from '@/lib/tabs';
import { Sidebar } from '@/components/Sidebar';
import { Header } from '@/components/Header';
import { LoginScreen } from '@/components/LoginScreen';
import { Page, Loading, Panel, Metric, Columns, DataFrame, Empty, Spinner } from '@/components/Page';

import CrewsPage from '@/app/crews/page';
import AgentsPage from '@/app/agents/page';
import TasksPage from '@/app/tasks/page';
import ToolsPage from '@/app/tools/page';
import KickoffPage from '@/app/kickoff/page';
import ResultsPage from '@/app/results/page';
import LLMPage from '@/app/llm/page';
import EnvPage from '@/app/env/page';
import SchedulerPage from '@/app/scheduler/page';
import KnowledgePage from '@/app/knowledge/page';
import TemplatesPage from '@/app/templates/page';
import KanbanPage from '@/app/kanban/page';
import GraphPage from '@/app/graph/page';
import MonitoringPage from '@/app/monitoring/page';
import UsersPage from '@/app/users/page';
import ImportPage from '@/app/import/page';
import ExportPage from '@/app/export/page';
import ImportExportPage from '@/app/import-export/page';
import CategoriesPage from '@/app/categories/page';
import SettingsPage from '@/app/settings/page';

const TAB_COMPONENTS: Record<TabId, any> = {
  overview: OverviewTab,
  crews: CrewsPage,
  agents: AgentsPage,
  tasks: TasksPage,
  tools: ToolsPage,
  kickoff: KickoffPage,
  results: ResultsPage,
  llm: LLMPage,
  env: EnvPage,
  scheduler: SchedulerPage,
  knowledge: KnowledgePage,
  templates: TemplatesPage,
  graph: GraphPage,
  kanban: KanbanPage,
  monitoring: MonitoringPage,
  users: UsersPage,
  import: ImportPage,
  export: ExportPage,
  'import-export': ImportExportPage,
  categories: CategoriesPage,
  settings: SettingsPage,
};

function OverviewTab() {
  const [crews, setCrews] = useState<any[]>([]);
  const [agents, setAgents] = useState<any[]>([]);
  const [tasks, setTasks] = useState<any[]>([]);
  const [tools, setTools] = useState<any[]>([]);
  const [kickoffs, setKickoffs] = useState<any[]>([]);
  const [schedules, setSchedules] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);

  async function refresh() {
    setBusy(true);
    const hdr = { 'Authorization': `Bearer ${localStorage.getItem('shizoai.bearer') || ''}` };
    try {
      const [c, a, t, tl, k, s] = await Promise.all([
        fetch('/api/crews', { headers: hdr }).then(r => r.json()).catch(() => []),
        fetch('/api/agents', { headers: hdr }).then(r => r.json()).catch(() => []),
        fetch('/api/tasks', { headers: hdr }).then(r => r.json()).catch(() => []),
        fetch('/api/tools', { headers: hdr }).then(r => r.json()).catch(() => []),
        fetch('/api/kickoffs', { headers: hdr }).then(r => r.json()).catch(() => []),
        fetch('/api/schedules', { headers: hdr }).then(r => r.json()).catch(() => []),
      ]);
      setCrews(c || []);
      setAgents(a || []);
      setTasks(t || []);
      setTools(tl || []);
      setKickoffs(k || []);
      setSchedules(s || []);
    } catch {}
    setBusy(false);
  }
  useEffect(() => { refresh(); const i = setInterval(refresh, 5000); return () => clearInterval(i); }, []);

  const running = kickoffs.filter((k: any) => k.status === 'running' || k.status === 'pending').length;
  const completed = kickoffs.filter((k: any) => k.status === 'completed').length;
  const failed = kickoffs.filter((k: any) => k.status === 'failed').length;
  const enabledSchedules = schedules.filter((s: any) => s.enabled).length;
  const activeTools = tools.filter((t: any) => t.is_active).length;

  return (
    <Page title="overview" subtitle="system status" status={busy ? 'busy' : 'ok'} statusText={busy ? 'syncing' : 'live'}
      actions={<button className="hdr-button" onClick={refresh} disabled={busy}>↻ refresh</button>}>
      <Columns sizes={[1, 1, 1, 1]}>
        <div className="panel" style={{ padding: 10 }}>
          <div className="panel-head">// crews</div>
          <div style={{ fontSize: 32, fontWeight: 700, color: 'var(--amber)' }}>{crews.length}</div>
          <div className="hint">/ {agents.length} agents / {tasks.length} tasks</div>
        </div>
        <div className="panel" style={{ padding: 10 }}>
          <div className="panel-head">// tools</div>
          <div style={{ fontSize: 32, fontWeight: 700, color: 'var(--cyan)' }}>{activeTools}</div>
          <div className="hint">/ {tools.length} total / {tools.length - activeTools} disabled</div>
        </div>
        <div className="panel" style={{ padding: 10 }}>
          <div className="panel-head">// kickoffs</div>
          <div style={{ fontSize: 32, fontWeight: 700, color: 'var(--green)' }}>{running}</div>
          <div className="hint">/ {completed} done / {failed} failed</div>
        </div>
        <div className="panel" style={{ padding: 10 }}>
          <div className="panel-head">// schedules</div>
          <div style={{ fontSize: 32, fontWeight: 700, color: 'var(--amber)' }}>{enabledSchedules}</div>
          <div className="hint">/ {schedules.length} total / {schedules.length - enabledSchedules} disabled</div>
        </div>
      </Columns>

      <Panel title="// recent kickoffs (last 10)">
        {kickoffs.length === 0 ? <Empty>// no kickoffs yet</Empty> : (
          <DataFrame
            rows={kickoffs.slice(0, 10).map((k: any) => ({ ID: k.id, Crew: k.crew_id, Status: k.status, Started: k.started_at || '—' }))}
            columns={['ID', 'Crew', 'Status', 'Started']}
          />
        )}
      </Panel>

      <Panel title="// recent schedules (last 5)">
        {schedules.length === 0 ? <Empty>// no schedules</Empty> : (
          <DataFrame
            rows={schedules.slice(0, 5).map((s: any) => ({ ID: s.id, Name: s.name, Crew: s.crew_id, Enabled: s.enabled ? '🟢' : '⏸️' }))}
            columns={['ID', 'Name', 'Crew', 'Enabled']}
          />
        )}
      </Panel>
    </Page>
  );
}

function Shell() {
  const auth = useAuth();
  const router = useRouter();
  const [tab, setTab] = useState<TabId>('overview');
  const [collapsed, setCollapsed] = useState(false);

  // Sync tab from URL hash on mount + listen for hash changes + popstate.
  // BUG FIX (Monk pass 2026-07-25, v2): we now use history.pushState
  // (no hash) so URLs are shareable as /llm, /tools, etc. We still need
  // to react to back/forward button clicks (popstate) and re-derive the
  // tab from the pathname. Hash listener is kept as a defensive fallback
  // for any direct hash links.
  useEffect(() => {
    function tabFromPath() {
      const p = window.location.pathname;
      if (p === '/' || p === '') return 'overview';
      const id = p.replace(/^\//, '').split('/')[0];
      return id || 'overview';
    }
    function onPopState() { setTab(tabFromPath() as TabId); }
    setTab(tabFromPath() as TabId);
    function onHashChange() { setTab(tabFromHash(window.location.hash)); }
    window.addEventListener('popstate', onPopState);
    window.addEventListener('hashchange', onHashChange);
    return () => {
      window.removeEventListener('popstate', onPopState);
      window.removeEventListener('hashchange', onHashChange);
    };
  }, []);

  // BUG FIX (Monk pass 2026-07-25): when auth state flips from null→user
  // (i.e. successful login on /login route), the browser URL still shows
  // /login. router.push('/') races with LoginPage's own useEffect; and
  // history.replaceState() bypasses the Next.js router cache so the URL
  // updates but subsequent navigation breaks. The only reliable fix is
  // a full page reload to / so Next.js re-evaluates route + state from
  // scratch. Use replace (not assign) so the back button doesn't return
  // to /login.
  useEffect(() => {
    if (typeof window === 'undefined') return;
    if (auth.user && window.location.pathname === '/login') {
      window.location.replace('/');
    }
  }, [auth.user]);

  const onSelect = (id: string) => {
    // BUG FIX (Monk pass 2026-07-25, v2): the SPA Shell renders all tabs in
    // a single page (app/page.tsx). Each tab also has a standalone Next.js
    // page at /<id> that does NOT include the shell wrapper, so navigating
    // there via router.push loses the sidebar. The right pattern is to
    // update local tab state (which re-renders the in-shell content) and
    // sync the URL via history.pushState WITHOUT triggering Next.js route
    // navigation. The URL is then shareable, the back button works
    // (each click adds a history entry), and the sidebar stays visible.
    setTab(id as TabId);
    if (typeof window !== 'undefined') {
      const target = id === 'overview' ? '/' : `/${id}`;
      if (window.location.pathname !== target) {
        window.history.pushState({}, '', target);
      }
    }
  };

  const onSignOut = async () => {
    // Delegate to auth context — it calls POST /api/auth/logout to clear
    // the server-side cookie (essential for OIDC sessions) before redirecting.
    await auth.logout();
  };

  // NOTE: early returns below are AFTER all hook calls, so React's rule
  // of hooks is satisfied (no React #310 "Rendered more hooks" risk).
  if (auth.loading) return <Loading>authenticating...</Loading>;
  if (!auth.user) return <LoginScreen />;

  const tabDef = TABS.find(t => t.id === tab);
  const TabComponent = TAB_COMPONENTS[tab] ?? TAB_COMPONENTS.overview;
  const visibleTabs = TABS.filter(t => !t.adminOnly || auth.user?.is_admin);

  return (
    <div className={`app-shell${collapsed ? ' collapsed' : ''}`}>
      <Header user={auth.user} onSignOut={onSignOut} pageName={tabDef?.label} buildLabel="v5.71" />
      <Sidebar
        tabs={visibleTabs}
        activeId={tab}
        onSelect={onSelect}
        collapsed={collapsed}
        onToggleCollapsed={() => setCollapsed(c => !c)}
        buildLabel="v5.71"
      />
      <main className="app-main">
        <TabComponent key={tab} />
      </main>
    </div>
  );
}

export default function HomePage() {
  return (
    <AuthProvider>
      <Shell />
    </AuthProvider>
  );
}
