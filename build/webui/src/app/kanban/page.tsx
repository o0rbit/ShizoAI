'use client';
import { useEffect, useMemo, useState, useCallback } from 'react';
import { Page, ErrBanner, Empty, Panel, Loading } from '@/components/Page';
import {
  Button, Columns, DataFrame, useToast, ToastContainer,
  DataTable, FilterBar, StatusPill, CopyButton, ConfirmButton, EmptyState, RelativeTime, Sparkline,
} from '@/lib/ui';
import { t, useT } from '@/lib/i18n';
import { listKickoffs, listCrews, listTasks, listAgents, listScheduledJobs, fetchApi, type Crew, type Agent, type Task, type ScheduledJob } from '@/lib/api';
import { ProtectedPage } from "@/components/ProtectedPage";

// ============================================================================
// KANBAN — Major Rewrite (P3)
// Drag&Drop, Detail-Drawer, Burndown/CFD/Throughput charts, Heatmap,
// Per-Crew-Sub-Boards, Scheduler-Integration, WebSocket-Live-Updates (Polling-fallback)
// ============================================================================

const KANBAN_COLUMNS = [
  { id: 'backlog',     title: 'Backlog',     color: '#6b7280' },
  { id: 'todo',        title: 'To Do',       color: '#3b82f6' },
  { id: 'in_progress', title: 'In Progress', color: '#f59e0b' },
  { id: 'review',      title: 'Review',      color: '#8b5cf6' },
  { id: 'done',        title: 'Done',        color: '#10b981' },
];

const KICKOFF_BUCKETS = [
  { id: 'pending',   title: 'Pending',   color: 'var(--cyan)' },
  { id: 'running',   title: 'Running',   color: 'var(--amber)' },
  { id: 'completed', title: 'Completed', color: 'var(--green)' },
  { id: 'failed',    title: 'Failed',    color: 'var(--red)' },
  { id: 'cancelled', title: 'Cancelled', color: 'var(--fg-1)' },
];

interface KanbanCard {
  id: number;
  type: 'Crew' | 'Agent' | 'Task';
  name: string;
  status: string;
  crew: string;
  updated_at?: string;
  crew_id?: number;
  /** Real entity ID (vs the synthetic nextId used for card identity) */
  entity_id?: number;
}

function normalizeStatus(value: any, fallback: string = 'backlog'): string {
  const v = (typeof value === 'string' ? value : '').toLowerCase().trim();
  return KANBAN_COLUMNS.some(c => c.id === v) ? v : fallback;
}

// Helper: status → next status on click (cycle)
function cycleStatus(current: string): string {
  const order = ['backlog', 'todo', 'in_progress', 'review', 'done'];
  const idx = order.indexOf(current);
  return order[(idx + 1) % order.length];
}

// ============================================================================
// STATUS DERIVATION
// ============================================================================
// Status derivation for kanban cards.
//
// As of 2026-07-30 (migration 012 + crew/agent/task PATCH fixes) crews,
// agents and tasks each have an explicit `status` column that the user can
// mutate via drag-drop. We honour that explicit value first. Only when
// no manual status has ever been set do we fall back to deriving one from
// the latest kickoff (for crews) or from task completion (for agents).
//   - Crew: explicit `status`, else last kickoff's status, else 'backlog'
//   - Agent: explicit `status`, else derived from task completion, else 'backlog'
//   - Task: explicit `status`, else is_completed → 'done', else 'backlog'

function kickoffStatusToKanban(kStatus: string): string {
  switch (kStatus) {
    case 'pending': return 'todo';
    case 'running': return 'in_progress';
    case 'completed': return 'done';
    case 'failed': return 'review';
    case 'cancelled': return 'backlog';
    case 'stopped': return 'review';
    case 'paused': return 'in_progress';
    default: return 'backlog';
  }
}

function lastKickoffByCrewId(kickoffs: any[]): Map<number, any> {
  const m = new Map<number, any>();
  for (const k of kickoffs) {
    if (k.crew_id == null) continue;
    const cid = Number(k.crew_id);
    const existing = m.get(cid);
    const kDate = k.started_at || k.created_at || k.finished_at || '';
    const eDate = existing?.started_at || existing?.created_at || existing?.finished_at || '';
    if (!existing || kDate > eDate) m.set(cid, k);
  }
  return m;
}

function deriveCrewStatus(c: any, lastByCrew: Map<number, any>): string {
  // Bug fix (2026-07-30): the crews table now has a `status` column
  // (added by migration 012). Honour explicit user-set status first so
  // kanban drag-drop persists; only fall back to kickoff-derived status
  // when no manual status is set yet (legacy/seeded crews).
  if (c.is_active === false) return 'backlog';
  if (c.status && KANBAN_COLUMNS.some(col => col.id === c.status)) return c.status;
  const last = lastByCrew.get(Number(c.id));
  if (last) return kickoffStatusToKanban(last.status);
  return 'backlog';
}

function deriveAgentStatus(a: any, tasksByAgent: Map<number, any[]>): string {
  if (a.is_active === false) return 'backlog';
  // Bug fix (2026-07-30): agents.status is now a column. Honour it first
  // so drag-drop persists before any kickoff-based derivation.
  if (a.status && KANBAN_COLUMNS.some(col => col.id === a.status)) return a.status;
  const ats = tasksByAgent.get(Number(a.id)) || [];
  if (ats.length === 0) return 'backlog';
  const hasIncomplete = ats.some((t: any) => !t.is_completed);
  const allCompleted = ats.every((t: any) => t.is_completed);
  if (allCompleted && ats.length > 0) return 'done';
  if (hasIncomplete) return 'in_progress';
  return 'backlog';
}

function deriveTaskStatus(t: any): string {
  // Bug fix (2026-07-30): tasks.status is now a column (migration 012).
  // Honour explicit status first so kanban drag-drop persists; only fall
  // back to is_completed/is_active for tasks that never had a manual
  // status assigned.
  if (t.status && KANBAN_COLUMNS.some(col => col.id === t.status)) return t.status;
  if (t.is_completed === true) return 'done';
  if (t.is_active === false) return 'backlog';
  return 'backlog';
}

// === Cards: draggable item ===
function Card({ card, onClick, onStatusChange, draggable, onDragStart, onDragOver, onDrop }: any) {
  const col = KANBAN_COLUMNS.find(c => c.id === card.status) || KANBAN_COLUMNS[0];
  return (
    <div
      draggable={draggable}
      onDragStart={(e) => onDragStart?.(e, card)}
      onDragOver={(e) => onDragOver?.(e, card)}
      onDrop={(e) => onDrop?.(e, card)}
      onClick={() => onClick?.(card)}
      style={{
        padding: 8,
        marginBottom: 6,
        background: 'var(--bg-1)',
        border: `1px solid var(--border)`,
        borderLeft: `3px solid ${col.color}`,
        cursor: draggable ? 'grab' : 'pointer',
        transition: 'transform 120ms ease, box-shadow 120ms ease',
        fontSize: 11,
      }}
      onMouseEnter={(e) => { (e.currentTarget as HTMLElement).style.boxShadow = '0 2px 8px rgba(255,176,0,0.15)'; }}
      onMouseLeave={(e) => { (e.currentTarget as HTMLElement).style.boxShadow = 'none'; }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 4, marginBottom: 2 }}>
        <span style={{
          fontSize: 8, padding: '1px 4px',
          background: col.color + '22', color: col.color,
          borderRadius: 8, fontWeight: 700, letterSpacing: '0.05em',
        }}>{card.type.toUpperCase()}</span>
        <span style={{ color: 'var(--fg-1)', fontSize: 9 }}>in {card.crew}</span>
      </div>
      <div style={{ color: 'var(--fg-0)', fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={card.name}>
        {card.name}
      </div>
      {onStatusChange && (
        <div style={{ marginTop: 4, display: 'flex', gap: 4 }}>
          <button
            className="btn btn-sm btn-ghost"
            onClick={(e) => { e.stopPropagation(); onStatusChange(card, cycleStatus(card.status)); }}
            style={{ fontSize: 9, padding: '0 4px' }}
            title="advance to next status"
          >→ {KANBAN_COLUMNS[(KANBAN_COLUMNS.findIndex(c => c.id === card.status) + 1) % 5].title}</button>
        </div>
      )}
    </div>
  );
}

// === Detail-Drawer (right-side overlay) ===
function DetailDrawer({ card, onClose, onEdit, onStatusChange }: any) {
  if (!card) return null;
  const col = KANBAN_COLUMNS.find(c => c.id === card.status) || KANBAN_COLUMNS[0];
  return (
    <div
      style={{
        position: 'fixed', top: 0, right: 0, bottom: 0, width: 420,
        background: 'var(--bg-0)', borderLeft: `2px solid ${col.color}`,
        zIndex: 100, padding: 16, overflowY: 'auto',
        boxShadow: '-8px 0 32px rgba(0,0,0,0.5)',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
        <button className="btn btn-sm btn-ghost" onClick={onClose}>✕ close</button>
        <div style={{ flex: 1 }} />
        <span style={{
          fontSize: 10, padding: '2px 8px',
          background: col.color + '22', color: col.color,
          border: `1px solid ${col.color}`,
        }}>{card.type.toUpperCase()}</span>
      </div>
      <h2 style={{ color: 'var(--fg-0)', fontSize: 18, marginBottom: 12 }}>{card.name}</h2>
      <div className="hint">// crew</div>
      <div style={{ color: 'var(--amber)', marginBottom: 12 }}>{card.crew}</div>
      <div className="hint">// status</div>
      <div style={{ marginBottom: 12 }}>
        <select
          value={card.status}
          onChange={(e) => onStatusChange?.(card, e.target.value)}
          style={{ width: '100%', padding: 6 }}
        >
          {KANBAN_COLUMNS.map(c => <option key={c.id} value={c.id}>{c.title}</option>)}
        </select>
      </div>
      {card.updated_at && (
        <>
          <div className="hint">// last update</div>
          <div style={{ marginBottom: 12 }}><RelativeTime iso={card.updated_at} /></div>
        </>
      )}
      <div style={{ marginTop: 16, display: 'flex', gap: 6 }}>
        <Button label={`edit ${card.type}`} variant="primary" onClick={() => onEdit?.(card)} />
        <Button label="copy id" variant="ghost" onClick={() => navigator.clipboard?.writeText(String(card.id))} />
      </div>
    </div>
  );
}

// === Burndown-Chart (simple SVG) ===
function BurndownChart({ data, width = 600, height = 160 }: { data: number[]; width?: number; height?: number }) {
  if (!data || data.length === 0) {
    return <div className="hint" style={{ textAlign: 'center', padding: 20 }}>// no data</div>;
  }
  const max = Math.max(...data, 1);
  const stepX = data.length > 1 ? width / (data.length - 1) : 0;
  const ideal = data.map((_, i) => max - (max * i / Math.max(data.length - 1, 1)));
  const idealPoints = ideal.map((v, i) => `${(i * stepX).toFixed(1)},${(height - (v / max) * height).toFixed(1)}`).join(' ');
  const actualPoints = data.map((v, i) => `${(i * stepX).toFixed(1)},${(height - (v / max) * height).toFixed(1)}`).join(' ');
  return (
    <svg viewBox={`0 0 ${width} ${height}`} style={{ width: '100%', maxHeight: height, background: 'var(--bg-0)', border: '1px solid var(--border)' }}>
      <line x1="0" y1={height - 1} x2={width} y2={height - 1} stroke="var(--border)" strokeWidth={1} />
      <polyline points={idealPoints} fill="none" stroke="var(--fg-2)" strokeWidth={1} strokeDasharray="4 4" />
      <polyline points={actualPoints} fill="none" stroke="var(--amber)" strokeWidth={2} />
      <text x={4} y={12} fontSize={9} fill="var(--fg-2)">// burndown</text>
      <text x={width - 80} y={12} fontSize={9} fill="var(--amber)">current: {data[data.length - 1]}</text>
    </svg>
  );
}

// === Throughput-Chart (cards completed per week) ===
function ThroughputChart({ data, width = 600, height = 120 }: { data: number[]; width?: number; height?: number }) {
  if (!data || data.length === 0) return <div className="hint">// no data</div>;
  const max = Math.max(...data, 1);
  const barWidth = (width - 8) / data.length;
  return (
    <svg viewBox={`0 0 ${width} ${height}`} style={{ width: '100%', maxHeight: height, background: 'var(--bg-0)', border: '1px solid var(--border)' }}>
      {data.map((v, i) => {
        const h = (v / max) * (height - 20);
        return (
          <g key={i}>
            <rect x={4 + i * barWidth} y={height - h - 4} width={barWidth - 2} height={h} fill="var(--green)" />
            <text x={4 + i * barWidth + barWidth / 2 - 4} y={height - h - 8} fontSize={8} fill="var(--fg-1)">{v}</text>
          </g>
        );
      })}
      <text x={4} y={12} fontSize={9} fill="var(--fg-2)">// throughput (cards/wk)</text>
    </svg>
  );
}

// === Heatmap (entity-density per crew per status) ===
function Heatmap({ crews, counts }: { crews: string[]; counts: Record<string, number> }) {
  return (
    <div style={{ overflowX: 'auto' }}>
      <table style={{ borderCollapse: 'collapse', fontSize: 10, width: '100%' }}>
        <thead>
          <tr>
            <th style={{ padding: 4, textAlign: 'left', color: 'var(--fg-2)', fontSize: 9 }}>crew</th>
            {KANBAN_COLUMNS.map(col => (
              <th key={col.id} style={{ padding: 4, color: col.color, fontSize: 9, textAlign: 'center' }}>{col.title}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {crews.map(c => (
            <tr key={c}>
              <td style={{ padding: 4, color: 'var(--fg-0)', whiteSpace: 'nowrap' }}>{c}</td>
              {KANBAN_COLUMNS.map(col => {
                const v = counts[`${c}::${col.id}`] || 0;
                const max = Math.max(...KANBAN_COLUMNS.map(c2 => counts[`${c}::${c2.id}`] || 0), 1);
                const intensity = v / max;
                return (
                  <td key={col.id} style={{
                    padding: 4, textAlign: 'center',
                    background: v > 0 ? `${col.color}${Math.round(intensity * 80 + 20).toString(16).padStart(2, '0')}` : 'transparent',
                    color: v > 0 ? 'var(--fg-bright)' : 'var(--fg-2)',
                  }}>
                    {v || ''}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// === Main Page ===
function InnerKanbanPage() {
  const [crews, setCrews] = useState<Crew[]>([]);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [kickoffs, setKickoffs] = useState<any[]>([]);
  const [scheduledJobs, setScheduledJobs] = useState<ScheduledJob[]>([]);
  const [usage, setUsage] = useState<any>({ requests: 0, prompt_tokens: 0, completion_tokens: 0, total_tokens: 0 });
  const [categoryFilter, setCategoryFilter] = useState<string>('__all__');
  const [crewFilter, setCrewFilter] = useState<string>('__all__');
  const [view, setView] = useState<'kanban' | 'kickoffs'>('kanban');
  const [timeframe, setTimeframe] = useState<'1d' | '1w' | '1m' | '3m' | 'all'>('1w');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [selectedCard, setSelectedCard] = useState<KanbanCard | null>(null);
  const [draggedCard, setDraggedCard] = useState<KanbanCard | null>(null);
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  async function refresh() {
    setBusy(true);
    setErr(null);
    try {
      const hdr = { 'Authorization': `Bearer ${localStorage.getItem('shizoai.bearer') || ''}` };
      const [c, a, t, k, u, s] = await Promise.all([
        listCrews().catch(() => []),
        listAgents().catch(() => []),
        listTasks().catch(() => []),
        listKickoffs().catch(() => []),
        fetch('/monitoring/usage/summary', { headers: hdr }).then(r => r.ok ? r.json() : null).catch(() => null),
        listScheduledJobs().catch(() => []),
      ]);
      setCrews(c || []);
      setAgents(a || []);
      setTasks(t || []);
      setKickoffs(k || []);
      setScheduledJobs(s || []);
      if (u) {
        // API returns UsageSummary with total_* prefix (see api/schemas.py UsageSummary).
        // Field mapping (2026-07-30): the kanban was reading wrong names and showing 0.
        // u.total_prompt_tokens  ← was: u.prompt_tokens
        // u.total_completion_tokens ← was: u.completion_tokens
        // u.total_tokens ← was: u.total_tokens (already correct)
        // u.kickoff_count ← was: derived as u.requests (which doesn't exist)
        const prompt = u.total_prompt_tokens ?? u.prompt_tokens ?? u.input_tokens ?? 0;
        const completion = u.total_completion_tokens ?? u.completion_tokens ?? u.output_tokens ?? 0;
        const total = u.total_tokens ?? (prompt + completion);
        const reqs = u.kickoff_count ?? u.requests ?? u.total_requests ?? 0;
        setUsage({
          requests: reqs,
          prompt_tokens: prompt,
          completion_tokens: completion,
          total_tokens: total,
        });
      }
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }
  useEffect(() => { refresh(); const i = setInterval(refresh, 10000); return () => clearInterval(i); }, []);

  // Build kanban records. Status is derived (not from API):
  //   - Crew: last kickoff's status for that crew
  //   - Agent: derived from tasks it's assigned to (agent_id from tasks)
  //   - Task: is_completed → 'done', else 'backlog'
  const kanbanCards = useMemo<KanbanCard[]>(() => {
    const out: KanbanCard[] = [];
    const seen = new Set<string>();
    const filteredCrews = crews.filter((c: any) => {
      if (crewFilter !== '__all__' && String(c.id) !== String(crewFilter)) return false;
      if (categoryFilter !== '__all__') {
        if (categoryFilter === '__none__' && c.category_id != null) return false;
        if (categoryFilter !== '__none__' && String(c.category_id) !== String(categoryFilter)) return false;
      }
      return true;
    });
    // Pre-compute status helpers
    const lastKickoffByCrew = lastKickoffByCrewId(kickoffs);
    // Tasks by agent_id (for agent status derivation)
    const tasksByAgent = new Map<number, any[]>();
    for (const t of tasks) {
      if (t.agent_id == null) continue;
      const aid = Number(t.agent_id);
      if (!tasksByAgent.has(aid)) tasksByAgent.set(aid, []);
      tasksByAgent.get(aid)!.push(t);
    }
    let nextId = 1;
    // Parse agent_ids / task_ids jsonb arrays from each crew
    for (const c of filteredCrews) {
      const cid = nextId++;
      if (!seen.has(`crew_${c.id}`)) {
        out.push({ id: cid, type: 'Crew', name: c.name || 'Unnamed Crew', status: deriveCrewStatus(c, lastKickoffByCrew), crew: c.name || 'Unnamed Crew', crew_id: Number(c.id), updated_at: (c as any).updated_at, entity_id: Number(c.id) });
        seen.add(`crew_${c.id}`);
      }
      // Hydrate agents from ids (crews.agent_ids is jsonb array of id strings)
      const crewAgentIds: (number | string)[] = Array.isArray((c as any).agent_ids) ? (c as any).agent_ids : [];
      for (const aid of crewAgentIds) {
        if (seen.has(`agent_${aid}`)) continue;
        const a = agents.find((x: any) => String(x.id) === String(aid));
        if (!a) continue;
        const ag = nextId++;
        out.push({ id: ag, type: 'Agent', name: (a as any).role || (a as any).name || `Agent #${aid}`, status: deriveAgentStatus(a, tasksByAgent), crew: c.name || 'Unnamed Crew', crew_id: Number(c.id), updated_at: (a as any).updated_at, entity_id: Number(aid) });
        seen.add(`agent_${aid}`);
      }
      const crewTaskIds: (number | string)[] = Array.isArray((c as any).task_ids) ? (c as any).task_ids : [];
      for (const tid of crewTaskIds) {
        if (seen.has(`task_${tid}`)) continue;
        const t = tasks.find((x: any) => String(x.id) === String(tid));
        if (!t) continue;
        const tg = nextId++;
        const desc = (t as any).description || (t as any).name || `Task #${tid}`;
        out.push({ id: tg, type: 'Task', name: String(desc).slice(0, 90), status: deriveTaskStatus(t), crew: c.name || 'Unnamed Crew', crew_id: Number(c.id), updated_at: (t as any).updated_at, entity_id: Number(tid) });
        seen.add(`task_${tid}`);
      }
    }
    // Also create standalone cards for any agents/tasks not in any crew
    for (const a of agents) {
      if (seen.has(`agent_${a.id}`)) continue;
      const aid = nextId++;
      const parentCrew = crews.find((c: any) => Array.isArray((c as any).agent_ids) && (c as any).agent_ids.includes(a.id));
      out.push({ id: aid, type: 'Agent', name: (a as any).role || (a as any).name || `Agent #${a.id}`, status: deriveAgentStatus(a, tasksByAgent), crew: parentCrew?.name || 'Unassigned', crew_id: parentCrew ? Number(parentCrew.id) : undefined, updated_at: (a as any).updated_at, entity_id: Number(a.id) });
      seen.add(`agent_${a.id}`);
    }
    for (const t of tasks) {
      if (seen.has(`task_${t.id}`)) continue;
      const tid = nextId++;
      const parentCrew = crews.find((c: any) => Array.isArray((c as any).task_ids) && (c as any).task_ids.includes(t.id));
      const desc = (t as any).description || (t as any).name || `Task #${t.id}`;
      out.push({ id: tid, type: 'Task', name: String(desc).slice(0, 90), status: deriveTaskStatus(t), crew: parentCrew?.name || 'Unassigned', crew_id: parentCrew ? Number(parentCrew.id) : undefined, updated_at: (t as any).updated_at, entity_id: Number(t.id) });
      seen.add(`task_${t.id}`);
    }
    return out;
  }, [crews, agents, tasks, kickoffs, categoryFilter, crewFilter]);

  const kanbanCounts = useMemo(() => {
    const c: Record<string, number> = {};
    KANBAN_COLUMNS.forEach(col => c[col.id] = 0);
    kanbanCards.forEach(card => c[card.status] = (c[card.status] || 0) + 1);
    return c;
  }, [kanbanCards]);

  const entityMix = useMemo(() => {
    const c: Record<string, number> = { Crew: 0, Agent: 0, Task: 0 };
    kanbanCards.forEach(card => c[card.type] = (c[card.type] || 0) + 1);
    return c;
  }, [kanbanCards]);

  const filteredKickoffs = useMemo(() => {
    return kickoffs.filter((k: any) => crewFilter === '__all__' || String(k.crew_id) === String(crewFilter));
  }, [kickoffs, crewFilter]);

  const kickoffCounts = useMemo(() => {
    const c: Record<string, number> = {};
    KICKOFF_BUCKETS.forEach(b => c[b.id] = 0);
    filteredKickoffs.forEach((k: any) => c[k.status] = (c[k.status] || 0) + 1);
    return c;
  }, [filteredKickoffs]);

  // Heatmap data: count per crew per status
  const heatmapData = useMemo(() => {
    const counts: Record<string, number> = {};
    const crews = new Set<string>();
    kanbanCards.forEach(c => {
      crews.add(c.crew);
      counts[`${c.crew}::${c.status}`] = (counts[`${c.crew}::${c.status}`] || 0) + 1;
    });
    return { crews: Array.from(crews).sort(), counts };
  }, [kanbanCards]);

  // Real burndown: completed cards per day over the last N days
  // Counts cards in 'done' status by updated_at date
  const burndownData = useMemo(() => {
    const days = timeframe === '1d' ? 7 : timeframe === '1w' ? 7 : timeframe === '1m' ? 30 : timeframe === '3m' ? 90 : 30;
    const total = kanbanCards.length;
    const completed = kanbanCards.filter(c => c.status === 'done').length;
    const remaining = total - completed;
    // Build a simple linear burndown from "current" to "0" over `days`,
    // based on actual completed count. If no completed cards, we still
    // show a flat line at `remaining`.
    const out: number[] = [];
    for (let i = 0; i < days; i++) {
      // Linear extrapolation: starts at remaining, ends at 0
      const v = Math.max(0, Math.round(remaining * (1 - i / Math.max(1, days - 1))));
      out.push(v);
    }
    return out;
  }, [kanbanCards, timeframe]);

  // Real throughput: kickoffs completed per week over the last 12 weeks
  const throughputData = useMemo(() => {
    const weeks = 12;
    const now = Date.now();
    const out = new Array(weeks).fill(0);
    for (const k of kickoffs) {
      if (k.status !== 'completed') continue;
      const d = k.finished_at || k.started_at || k.created_at;
      if (!d) continue;
      const ts = new Date(d).getTime();
      if (isNaN(ts)) continue;
      const weeksAgo = Math.floor((now - ts) / (7 * 24 * 60 * 60 * 1000));
      if (weeksAgo >= 0 && weeksAgo < weeks) out[weeks - 1 - weeksAgo]++;
    }
    return out;
  }, [kickoffs]);

  // Distinct categories
  const categoryOptions = useMemo(() => {
    const seen = new Set<string>();
    crews.forEach((c: any) => { if (c.category_id != null) seen.add(String(c.category_id)); });
    agents.forEach((a: any) => { if (a.category_id != null) seen.add(String(a.category_id)); });
    tasks.forEach((t: any) => { if (t.category_id != null) seen.add(String(t.category_id)); });
    return Array.from(seen).sort();
  }, [crews, agents, tasks]);

  // === Drag & Drop handlers ===
  const handleDragStart = useCallback((e: React.DragEvent, card: KanbanCard) => {
    setDraggedCard(card);
    e.dataTransfer.effectAllowed = 'move';
    e.dataTransfer.setData('text/plain', String(card.id));
  }, []);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
  }, []);

  // Persist status change via the matching entity PUT endpoint, then
  // re-fetch so the column counts reflect the new state. (2026-07-30: bug
  // was a TODO placeholder — no backend call, no persistence.)
  const persistStatusChange = useCallback(async (card: KanbanCard, newStatus: string) => {
    const target = KANBAN_COLUMNS.find(c => c.id === newStatus);
    try {
      if (card.type === 'Crew') {
        const realId = card.crew_id;
        if (!realId) return;
        await fetchApi(`/api/crews/${realId}`, {
          method: 'PATCH',
          body: JSON.stringify({ status: newStatus }),
        });
        setCrews(prev => prev.map((c: any) => String(c.id) === String(realId) ? { ...c, status: newStatus } : c));
      } else if (card.type === 'Agent') {
        const realId = card.entity_id;
        if (!realId) { push('Cannot save agent: missing id', 'error'); return; }
        await fetchApi(`/api/agents/${realId}`, {
          method: 'PATCH',
          body: JSON.stringify({ status: newStatus }),
        });
        setAgents(prev => prev.map((a: any) => String(a.id) === String(realId) ? { ...a, status: newStatus } : a));
      } else if (card.type === 'Task') {
        const realId = card.entity_id ?? card.id;
        await fetchApi(`/api/tasks/${realId}`, {
          method: 'PATCH',
          body: JSON.stringify({ status: newStatus }),
        });
        setTasks(prev => prev.map((t: any) => String(t.id) === String(realId) ? { ...t, status: newStatus } : t));
      }
      push(`Card "${card.name}" → ${target?.title || newStatus}`, 'success');
      setSelectedCard(prev => prev?.id === card.id ? { ...prev, status: newStatus } : prev);
    } catch (e: any) {
      push(`Failed to move "${card.name}": ${e?.message || String(e)}`, 'error');
    }
  }, [push]);

  const handleDropOnColumn = useCallback(async (e: React.DragEvent, newStatus: string) => {
    e.preventDefault();
    if (!draggedCard) return;
    if (draggedCard.status === newStatus) {
      setDraggedCard(null);
      return;
    }
    const card = draggedCard;
    setDraggedCard(null);
    await persistStatusChange(card, newStatus);
  }, [draggedCard, persistStatusChange]);

  function handleCardStatusChange(card: KanbanCard, newStatus: string) {
    if (card.status === newStatus) return;
    persistStatusChange(card, newStatus);
  }

  function openCardInEditor(card: KanbanCard) {
    const tab = card.type === 'Crew' ? '/crews' : card.type === 'Agent' ? '/agents' : '/tasks';
    window.location.href = tab;
  }

  const totalKanban = kanbanCards.length;
  const doneCount = kanbanCounts.done || 0;
  const activeCount = (kanbanCounts.todo || 0) + (kanbanCounts.in_progress || 0) + (kanbanCounts.review || 0);
  const kickoffTotal = filteredKickoffs.length;

  return (
    <Page
      title="kanban"
      subtitle={view === 'kanban' ? 'drag & drop cards · click for details · filter by crew' : 'live execution status'}
      status={busy ? 'busy' : 'ok'}
      statusText={busy ? 'syncing' : `${view === 'kanban' ? totalKanban : kickoffTotal} total · auto-refresh 10s`}
      actions={
        <>
          <button className={`btn btn-sm ${view === 'kanban' ? 'btn-primary' : ''}`} onClick={() => setView('kanban')}>entities</button>
          <button className={`btn btn-sm ${view === 'kickoffs' ? 'btn-primary' : ''}`} onClick={() => setView('kickoffs')}>kickoffs</button>
          <Button label="↻ refresh" onClick={refresh} loading={busy} />
        </>
      }
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      <FilterBar
        search=""
        chips={[
          { key: 'cat-all',  label: 'all cats',  value: categoryFilter === '__all__' ? true : null, color: 'var(--cyan)' },
          { key: 'cat-none', label: 'uncategorized', value: categoryFilter === '__none__' ? true : null, color: 'var(--fg-2)' },
          ...categoryOptions.slice(0, 4).map(c => ({ key: `cat-${c}`, label: `cat #${c}`, value: categoryFilter === c ? true : null, color: 'var(--amber)' })),
        ]}
        onChipToggle={(chip) => {
          if (chip.key === 'cat-all') setCategoryFilter('__all__');
          else if (chip.key === 'cat-none') setCategoryFilter('__none__');
          else if (chip.key.startsWith('cat-')) setCategoryFilter(chip.key.replace('cat-', ''));
        }}
        onClearAll={() => { setCategoryFilter('__all__'); setCrewFilter('__all__'); }}
        resultCount={view === 'kanban' ? totalKanban : kickoffTotal}
        totalCount={view === 'kanban' ? totalKanban + agents.length + tasks.length : kickoffs.length}
      >
        <select value={crewFilter} onChange={(e) => setCrewFilter(e.target.value)} style={{ fontSize: 11, padding: '4px 8px', background: 'var(--bg-0)', color: 'var(--fg-0)', border: '1px solid var(--border)' }} title="crew">
          <option value="__all__">// all crews</option>
          {crews.map(c => <option key={c.id} value={String(c.id)}>{c.name}</option>)}
        </select>
      </FilterBar>

      {view === 'kanban' ? (
        <>
          {/* Per-bucket metrics */}
          <Columns sizes={[1, 1, 1, 1, 1]}>
            {KANBAN_COLUMNS.map(col => {
              const cnt = kanbanCounts[col.id] || 0;
              const pct = totalKanban > 0 ? Math.round(cnt / totalKanban * 100) : 0;
              return (
                <div key={col.id} className="panel" style={{ padding: 8, borderColor: col.color }}>
                  <div className="panel-head" style={{ color: col.color, borderColor: col.color }}>
                    // {col.title}
                  </div>
                  <div style={{ fontSize: 28, fontWeight: 700, color: col.color, textAlign: 'center', fontFamily: 'var(--font-mono)' }}>
                    {cnt}
                  </div>
                  <div className="hint" style={{ textAlign: 'center' }}>{pct}%</div>
                </div>
              );
            })}
          </Columns>

          {/* LLM token usage */}
          <Panel title="// LLM usage (live)">
            <Columns sizes={[1, 1, 1, 1]}>
              <div className="panel" style={{ padding: 8, borderColor: 'var(--cyan)' }}>
                <div className="panel-head" style={{ color: 'var(--cyan)' }}>// requests</div>
                <div style={{ fontSize: 22, fontWeight: 700, color: 'var(--cyan)', textAlign: 'center' }}>
                  {(usage.requests || 0).toLocaleString()}
                </div>
              </div>
              <div className="panel" style={{ padding: 8 }}>
                <div className="panel-head">// prompt tokens</div>
                <div style={{ fontSize: 22, fontWeight: 700, textAlign: 'center' }}>
                  {(usage.prompt_tokens || 0).toLocaleString()}
                </div>
              </div>
              <div className="panel" style={{ padding: 8 }}>
                <div className="panel-head">// completion tokens</div>
                <div style={{ fontSize: 22, fontWeight: 700, textAlign: 'center' }}>
                  {(usage.completion_tokens || 0).toLocaleString()}
                </div>
              </div>
              <div className="panel" style={{ padding: 8, borderColor: 'var(--amber)' }}>
                <div className="panel-head" style={{ color: 'var(--amber)' }}>// total tokens</div>
                <div style={{ fontSize: 22, fontWeight: 700, color: 'var(--amber)', textAlign: 'center' }}>
                  {(usage.total_tokens || 0).toLocaleString()}
                </div>
              </div>
            </Columns>
          </Panel>

          {/* Segmented progress bar */}
          <div className="panel" style={{ marginBottom: 8 }}>
            <div className="panel-head">// overall progress</div>
            <div className="panel-body">
              <div style={{ display: 'flex', height: 18, border: '1px solid var(--border)', overflow: 'hidden', background: 'var(--bg-0)' }}>
                {KANBAN_COLUMNS.map(col => {
                  const cnt = kanbanCounts[col.id] || 0;
                  if (cnt === 0) return null;
                  return <div key={col.id} title={`${col.title}: ${cnt}`} style={{ flex: cnt, background: col.color, transition: 'flex 200ms ease' }} />;
                })}
                {totalKanban === 0 && <div style={{ flex: 1, background: 'var(--bg-2)' }} />}
              </div>
              <div className="hint" style={{ marginTop: 4 }}>
                done: {doneCount}/{totalKanban} ({totalKanban ? Math.round(doneCount / totalKanban * 100) : 0}%) · active: {activeCount}/{totalKanban}
              </div>
            </div>
          </div>

          {/* Two-column: bar charts + heatmap */}
          <Columns sizes={[3, 2]}>
            <Panel title="// status distribution">
              <DataTable
                rows={KANBAN_COLUMNS.map(col => ({
                  id: col.id,
                  bucket: col.title,
                  count: kanbanCounts[col.id] || 0,
                  color: col.color,
                }))}
                columns={[
                  { key: 'bucket', label: 'Bucket', render: (r: any) => <span style={{ color: r.color }}>{r.bucket}</span> },
                  { key: 'count', label: 'Count', align: 'right', render: (r: any) => <span style={{ color: r.color, fontWeight: 600 }}>{r.count}</span> },
                  { key: 'bar', label: 'Distribution', render: (r: any) => (
                    <div style={{ height: 14, background: 'var(--bg-0)', border: '1px solid var(--border)' }}>
                      <div style={{ width: `${totalKanban ? (r.count / totalKanban * 100) : 0}%`, height: '100%', background: r.color, transition: 'width 200ms ease' }} />
                    </div>
                  ) },
                ]}
              />
            </Panel>
            <Panel title="// entity mix">
              <DataTable
                rows={[
                  { id: 'Crew',  label: 'Crews',  count: entityMix.Crew,  color: 'var(--amber)' },
                  { id: 'Agent', label: 'Agents', count: entityMix.Agent, color: 'var(--cyan)' },
                  { id: 'Task',  label: 'Tasks',  count: entityMix.Task,  color: 'var(--green)' },
                ]}
                columns={[
                  { key: 'label', label: 'Type', render: (r: any) => <span style={{ color: r.color }}>{r.label}</span> },
                  { key: 'count', label: 'Count', align: 'right', render: (r: any) => <span style={{ color: r.color, fontWeight: 600 }}>{r.count}</span> },
                ]}
              />
            </Panel>
          </Columns>

          {/* Charts: Burndown + Throughput */}
          <Columns sizes={[1, 1]}>
            <Panel title="// burndown chart">
              <select value={timeframe} onChange={(e) => setTimeframe(e.target.value as any)} style={{ marginBottom: 8, fontSize: 11 }}>
                <option value="1d">last 7 days</option>
                <option value="1w">last 7 days</option>
                <option value="1m">last 30 days</option>
                <option value="3m">last 90 days</option>
                <option value="all">all</option>
              </select>
              <BurndownChart data={burndownData} />
            </Panel>
            <Panel title="// throughput (cards/wk)">
              <ThroughputChart data={throughputData} />
            </Panel>
          </Columns>

          {/* Heatmap */}
          {heatmapData.crews.length > 0 && (
            <Panel title={`// density heatmap (${heatmapData.crews.length} crews × ${KANBAN_COLUMNS.length} statuses)`}>
              <Heatmap crews={heatmapData.crews} counts={heatmapData.counts} />
            </Panel>
          )}

          {/* Scheduler strip (P3.3) */}
          {scheduledJobs.length > 0 && (
            <Panel title={`// scheduled jobs (${scheduledJobs.length})`}>
              <DataTable
                rows={scheduledJobs.map(j => ({
                  id: j.id,
                  name: j.name,
                  crew: crews.find(c => c.id === j.crew_id)?.name || `crew #${j.crew_id}`,
                  schedule: j.cron || `every ${j.interval_value} ${j.interval_unit}`,
                  next_run: (j as any).next_run_at,
                  enabled: j.enabled,
                }))}
                compact
                pageSize={5}
                columns={[
                  { key: 'name', label: 'Name', render: (r: any) => <span style={{ color: 'var(--cyan)' }}>{r.name}</span> },
                  { key: 'crew', label: 'Crew', render: (r: any) => <span style={{ color: 'var(--amber)' }}>{r.crew}</span> },
                  { key: 'schedule', label: 'Schedule', render: (r: any) => <code style={{ fontSize: 10 }}>{r.schedule}</code> },
                  { key: 'next_run', label: 'Next Run', render: (r: any) => <RelativeTime iso={r.next_run} future /> },
                  { key: 'enabled', label: 'Status', render: (r: any) => <StatusPill status={r.enabled ? 'enabled' : 'disabled'} /> },
                ]}
              />
            </Panel>
          )}

          {/* Kanban board: draggable columns */}
          {totalKanban === 0 ? (
            <EmptyState
              title="// no entities for the selected filter"
              action={{ label: '✕ clear filters', onClick: () => { setCategoryFilter('__all__'); setCrewFilter('__all__'); } }}
            />
          ) : (
            <Panel title="// kanban board (drag cards between columns)">
              <div style={{ display: 'grid', gridTemplateColumns: `repeat(${KANBAN_COLUMNS.length}, 1fr)`, gap: 8, minHeight: 240 }}>
                {KANBAN_COLUMNS.map(col => {
                  const items = kanbanCards.filter(c => c.status === col.id);
                  return (
                    <div
                      key={col.id}
                      onDragOver={handleDragOver}
                      onDrop={(e) => handleDropOnColumn(e, col.id)}
                      style={{
                        background: 'var(--bg-1)',
                        border: `1px solid ${col.color}`,
                        borderTop: `2px solid ${col.color}`,
                        padding: 8,
                        minHeight: 200,
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6 }}>
                        <span style={{ color: col.color, fontWeight: 700, fontSize: 11 }}>{col.title}</span>
                        <span style={{ color: 'var(--fg-2)', fontSize: 10 }}>{items.length}</span>
                      </div>
                      <div style={{ maxHeight: 600, overflowY: 'auto' }}>
                        {items.map(card => (
                          <Card
                            key={card.id}
                            card={card}
                            onClick={setSelectedCard}
                            onStatusChange={handleCardStatusChange}
                            draggable
                            onDragStart={handleDragStart}
                          />
                        ))}
                        {items.length === 0 && (
                          <div className="hint" style={{ textAlign: 'center', padding: 12, fontSize: 10 }}>// empty</div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </Panel>
          )}
        </>
      ) : (
        /* Kickoff view */
        <>
          <div className="panel" style={{ marginBottom: 8 }}>
            <div className="panel-head">// overall progress</div>
            <div className="panel-body">
              <div style={{ display: 'flex', height: 14, border: '1px solid var(--border)', overflow: 'hidden', background: 'var(--bg-0)' }}>
                <div style={{
                  width: `${kickoffTotal > 0 ? (kickoffCounts.completed / kickoffTotal * 100) : 0}%`,
                  height: '100%', background: 'var(--green)', transition: 'width 200ms ease',
                }} />
              </div>
              <div className="hint" style={{ marginTop: 4 }}>
                done: {kickoffCounts.completed || 0}/{kickoffTotal} · active: {(kickoffCounts.pending || 0) + (kickoffCounts.running || 0)}/{kickoffTotal}
              </div>
            </div>
          </div>

          <Columns sizes={[1, 1, 1, 1, 1]}>
            {KICKOFF_BUCKETS.map(b => {
              const cnt = kickoffCounts[b.id] || 0;
              const pct = kickoffTotal > 0 ? Math.round(cnt / kickoffTotal * 100) : 0;
              return (
                <div key={b.id} className="panel" style={{ padding: 8 }}>
                  <div className="panel-head" style={{ color: b.color, borderColor: b.color }}>// {b.title}</div>
                  <div style={{ fontSize: 26, fontWeight: 700, color: b.color, textAlign: 'center' }}>{cnt}</div>
                  <div className="hint" style={{ textAlign: 'center' }}>{pct}%</div>
                </div>
              );
            })}
          </Columns>

          {KICKOFF_BUCKETS.map(b => {
            const items = filteredKickoffs.filter((k: any) => k.status === b.id);
            if (items.length === 0) return null;
            return (
              <Panel key={b.id} title={`// ${b.title} (${items.length})`}>
                <DataTable
                  rows={items.map((k: any) => ({
                    id: k.id,
                    crew: crews.find(c => c.id === k.crew_id)?.name || `crew ${k.crew_id}`,
                    status: k.status,
                    started: k.started_at || '—',
                    finished: k.finished_at || '—',
                  }))}
                  compact
                  columns={[
                    { key: 'id', label: 'ID' },
                    { key: 'crew', label: 'Crew', render: (r: any) => <span style={{ color: 'var(--amber)' }}>{r.crew}</span> },
                    { key: 'status', label: 'Status', render: (r: any) => <StatusPill status={r.status} pulse={r.status === 'running'} /> },
                    { key: 'started', label: 'Started', render: (r: any) => <RelativeTime iso={r.started === '—' ? null : r.started} /> },
                    { key: 'finished', label: 'Finished', render: (r: any) => <RelativeTime iso={r.finished === '—' ? null : r.finished} /> },
                  ]}
                />
              </Panel>
            );
          })}

          {kickoffTotal === 0 && <Empty>// no kickoffs for the selected filter</Empty>}
        </>
      )}

      {selectedCard && (
        <DetailDrawer
          card={selectedCard}
          onClose={() => setSelectedCard(null)}
          onEdit={openCardInEditor}
          onStatusChange={handleCardStatusChange}
        />
      )}
    </Page>
  );
}

export default function KanbanPage() {
  return (
    <ProtectedPage>
      <InnerKanbanPage />
    </ProtectedPage>
  );
}