'use client';
import { useEffect, useMemo, useRef, useState } from 'react';
import { Page, ErrBanner, Empty, Panel, Loading } from '@/components/Page';
import {
  Button, Selectbox, Columns, useToast, ToastContainer, Expander, Tabs, Checkbox,
  DataTable, FilterBar, StatusPill, CopyButton, ConfirmButton, EmptyState,
} from '@/lib/ui';
import { t, useT } from '@/lib/i18n';
import {
  listCrews, listAgents, listTasks, listCategories, type Crew, type Agent, type Task,
} from '@/lib/api';
import { Share2, Network, Box, Bot, ListChecks, Layers, ZoomIn, ZoomOut, Maximize2, Search } from 'lucide-react';
import { ProtectedPage } from "@/components/ProtectedPage";

// ============================================================================
// GRAPH — Major Rewrite (P4)
// Multi-layout (radial/force/hierarchical/grid/circular), zoom-pan,
// search-highlight, detail-drawer, status-color filter, fullscreen
// ============================================================================

interface GNode {
  id: string;
  label: string;
  type: 'crew' | 'agent' | 'task';
  crew?: string;
  crew_id?: number;
  status?: string;
  tools?: string[];
  description?: string;
  // Crew-specific
  process?: string;
  verbose?: boolean;
  memory?: boolean;
  cache?: boolean;
  // Agent-specific
  role?: string;
  goal?: string;
  backstory?: string;
  llm?: string;
  allow_delegation?: boolean;
  // Task-specific
  expected_output?: string;
  agent_id?: number;
  agent?: string;
  async_execution?: boolean;
  human_input?: boolean;
  output_file?: string;
  callback?: string;
  created_at?: string;
  updated_at?: string;
}

interface GEdge {
  from: string;
  to: string;
  type: 'has_agent' | 'has_task';
}

const GROUP_COLOR = {
  crew: '#3b82f6',
  agent: '#10b981',
  task: '#f59e0b',
};

const STATUS_COLORS: Record<string, string> = {
  backlog: '#6b7280',
  todo: '#3b82f6',
  in_progress: '#f59e0b',
  review: '#8b5cf6',
  done: '#10b981',
};

// === Layout algorithms ===
function layoutRadial(nodes: GNode[], edges: GEdge[], width: number, height: number, compact: boolean) {
  // 3 separate ringe mit relativer radius-skalierung je anzahl.
  // .o0-anforderung (TODO_GRAPH.1 + .4): crews haben eigenen ring (kein center-clump),
  // agents außen um crews, tasks außen um agents.
  const positions = new Map<string, { x: number; y: number }>();
  const crews = nodes.filter(n => n.type === 'crew');
  const agents = nodes.filter(n => n.type === 'agent');
  const tasks = nodes.filter(n => n.type === 'task');
  const cx = width / 2, cy = height / 2;
  const minDim = Math.min(width, height);

  const crewSpacing = compact ? 28 : 40;
  const agentSpacing = compact ? 22 : 32;
  const taskSpacing = compact ? 16 : 22;
  const ringGap = compact ? 60 : 90;

  // baseCrewR=40 statt 20: 1 crew ist sichtbar, NICHT center-clump.
  const baseCrewR = 40;
  const R_crew = Math.max(baseCrewR, crews.length * crewSpacing);
  const R_agent = R_crew + ringGap + Math.max(80, agents.length * agentSpacing);
  const R_task = R_agent + ringGap + Math.max(120, tasks.length * taskSpacing);

  // Viewport-clamp: bei vielen tasks nicht aus dem bild laufen.
  const maxR = (minDim / 2) - 50;
  const scale = Math.min(1, maxR / Math.max(R_task, 1));
  const SC = (r: number) => r * scale;

  const placeOnRing = (items: GNode[], radius: number) => {
    const r = SC(radius);
    items.forEach((n, i) => {
      const angle = (2 * Math.PI * i) / Math.max(items.length, 1);
      // First-node-at-12-o'clock (-π/2 offset). Easier mental model.
      const a = angle - Math.PI / 2;
      positions.set(n.id, { x: cx + Math.cos(a) * r, y: cy + Math.sin(a) * r });
    });
  };

  placeOnRing(crews, R_crew);
  placeOnRing(agents, R_agent);
  placeOnRing(tasks, R_task);

  return positions;
}

function layoutCircular(nodes: GNode[], _edges: GEdge[], width: number, height: number) {
  const positions = new Map<string, { x: number; y: number }>();
  const cx = width / 2, cy = height / 2;
  const R = Math.min(width, height) / 2 - 60;
  nodes.forEach((n, i) => {
    const angle = (2 * Math.PI * i) / Math.max(nodes.length, 1);
    positions.set(n.id, { x: cx + Math.cos(angle) * R, y: cy + Math.sin(angle) * R });
  });
  return positions;
}

function layoutGrid(nodes: GNode[], _edges: GEdge[], width: number, height: number) {
  const positions = new Map<string, { x: number; y: number }>();
  const cols = Math.ceil(Math.sqrt(nodes.length * (width / height)));
  const rows = Math.ceil(nodes.length / cols);
  const cellW = (width - 80) / cols;
  const cellH = (height - 80) / rows;
  nodes.forEach((n, i) => {
    const col = i % cols;
    const row = Math.floor(i / cols);
    positions.set(n.id, { x: 40 + col * cellW + cellW / 2, y: 40 + row * cellH + cellH / 2 });
  });
  return positions;
}

function layoutHierarchical(nodes: GNode[], edges: GEdge[], width: number, height: number) {
  const positions = new Map<string, { x: number; y: number }>();
  const crews = nodes.filter(n => n.type === 'crew');
  const agents = nodes.filter(n => n.type === 'agent');
  const tasks = nodes.filter(n => n.type === 'task');
  // Assign layers based on type
  const layerH = (height - 80) / 3;
  crews.forEach((c, i) => {
    const x = ((i + 1) / (crews.length + 1)) * (width - 80) + 40;
    positions.set(c.id, { x, y: 40 + layerH / 2 });
  });
  agents.forEach((a, i) => {
    const x = ((i + 1) / (agents.length + 1)) * (width - 80) + 40;
    positions.set(a.id, { x, y: 40 + layerH + layerH / 2 });
  });
  tasks.forEach((t, i) => {
    const x = ((i + 1) / (tasks.length + 1)) * (width - 80) + 40;
    positions.set(t.id, { x, y: 40 + 2 * layerH + layerH / 2 });
  });
  return positions;
}

function layoutForce(nodes: GNode[], edges: GEdge[], width: number, height: number) {
  // Simple force-directed: start circular, then iteratively adjust
  const positions = layoutCircular(nodes, edges, width, height);
  const REPULSION = 4000;
  const SPRING = 0.05;
  const IDEAL_DIST = 110;
  const iterations = 80;
  for (let iter = 0; iter < iterations; iter++) {
    const forces = new Map<string, { fx: number; fy: number }>();
    nodes.forEach(n => forces.set(n.id, { fx: 0, fy: 0 }));
    // Repulsion
    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const a = positions.get(nodes[i].id)!;
        const b = positions.get(nodes[j].id)!;
        const dx = a.x - b.x;
        const dy = a.y - b.y;
        const distSq = dx * dx + dy * dy + 0.01;
        const force = REPULSION / distSq;
        const dist = Math.sqrt(distSq);
        const fa = forces.get(nodes[i].id)!;
        const fb = forces.get(nodes[j].id)!;
        fa.fx += (dx / dist) * force;
        fa.fy += (dy / dist) * force;
        fb.fx -= (dx / dist) * force;
        fb.fy -= (dy / dist) * force;
      }
    }
    // Spring (edges)
    edges.forEach(e => {
      const a = positions.get(e.from);
      const b = positions.get(e.to);
      if (!a || !b) return;
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const dist = Math.sqrt(dx * dx + dy * dy + 0.01);
      const force = (dist - IDEAL_DIST) * SPRING;
      const fa = forces.get(e.from);
      const fb = forces.get(e.to);
      if (fa && fb) {
        fa.fx += (dx / dist) * force;
        fa.fy += (dy / dist) * force;
        fb.fx -= (dx / dist) * force;
        fb.fy -= (dy / dist) * force;
      }
    });
    // Apply
    nodes.forEach(n => {
      const p = positions.get(n.id);
      const f = forces.get(n.id);
      if (!p || !f) return;
      p.x += f.fx * 0.01;
      p.y += f.fy * 0.01;
      // Clamp to view
      p.x = Math.max(20, Math.min(width - 20, p.x));
      p.y = Math.max(20, Math.min(height - 20, p.y));
    });
  }
  return positions;
}

// === Detail-Drawer (right-side) ===
function GraphDetailDrawer({ node, nodes, edges, onClose }: any) {
  if (!node) return null;
  const incoming = edges.filter((e: GEdge) => e.to === node.id);
  const outgoing = edges.filter((e: GEdge) => e.from === node.id);
  const neighbors = [
    ...incoming.map((e: GEdge) => nodes.find((n: GNode) => n.id === e.from)),
    ...outgoing.map((e: GEdge) => nodes.find((n: GNode) => n.id === e.to)),
  ].filter(Boolean);

  const relatedCrew = nodes.find((n: GNode) => n.id === `crew-${node.crew_id}`)?.label || node.crew;
  const tab = node.type === 'crew' ? '/crews' : node.type === 'agent' ? '/agents' : '/tasks';

  return (
    <div style={{
      position: 'fixed', top: 0, right: 0, bottom: 0, width: 360,
      background: 'var(--bg-0)', borderLeft: `2px solid ${GROUP_COLOR[node.type as keyof typeof GROUP_COLOR] || "#666"}`,
      zIndex: 100, padding: 16, overflowY: 'auto',
      boxShadow: '-8px 0 32px rgba(0,0,0,0.5)',
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
        <button className="btn btn-sm btn-ghost" onClick={onClose}>✕ close</button>
        <div style={{ flex: 1 }} />
        <span style={{ fontSize: 10, padding: '2px 8px', background: (GROUP_COLOR[node.type as keyof typeof GROUP_COLOR] || "#666") + "22", color: GROUP_COLOR[node.type as keyof typeof GROUP_COLOR] || "#666" }}>{node.type.toUpperCase()}</span>
      </div>
      <h2 style={{ color: 'var(--fg-0)', fontSize: 18, marginBottom: 12 }}>{node.label}</h2>

      {node.crew && (
        <>
          <div className="hint">// crew</div>
          <div style={{ color: 'var(--amber)', marginBottom: 12 }}>{relatedCrew}</div>
        </>
      )}
      {node.status && (
        <>
          <div className="hint">// status</div>
          <div style={{ marginBottom: 12 }}>
            <StatusPill status={node.status} />
          </div>
        </>
      )}
      {node.tools && node.tools.length > 0 && (
        <>
          <div className="hint">// tools ({node.tools.length})</div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4, marginBottom: 12 }}>
            {node.tools.map((t: string) => (
              <span key={t} className="status status-info" style={{ fontSize: 9, padding: '1px 6px' }}>{t}</span>
            ))}
          </div>
        </>
      )}
      {node.description && (
        <>
          <div className="hint">// description</div>
          <div style={{ color: 'var(--fg-1)', fontSize: 11, marginBottom: 12, maxHeight: 200, overflow: 'auto' }}>
            {node.description}
          </div>
        </>
      )}
      <div className="hint">// connections</div>
      <div style={{ fontSize: 11, marginBottom: 12 }}>
        in: {incoming.length} · out: {outgoing.length}
      </div>
      {neighbors.length > 0 && (
        <>
          <div className="hint">// neighbors</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
            {neighbors.slice(0, 10).map((n: GNode) => (
              <button
                key={n.id}
                className="btn btn-sm btn-ghost"
                style={{ justifyContent: 'flex-start', padding: '2px 8px' }}
                onClick={() => {
                  // Emit event to focus
                  const evt = new CustomEvent('graph:focus', { detail: n.id });
                  window.dispatchEvent(evt);
                }}
              >
                <span style={{ color: GROUP_COLOR[n.type as keyof typeof GROUP_COLOR] || "#666" }}>{n.type}</span>
                <span style={{ color: 'var(--fg-0)', marginLeft: 6 }}>{n.label}</span>
              </button>
            ))}
            {neighbors.length > 10 && <div className="hint">… +{neighbors.length - 10} more</div>}
          </div>
        </>
      )}
      <div style={{ marginTop: 16, display: 'flex', gap: 6 }}>
        <Button label={`go to ${node.type}`} variant="primary" onClick={() => window.location.href = tab} />
        <CopyButton value={node.label} label="copy name" showToast={(m: string) => console.log(m)} />
      </div>
    </div>
  );
}

// Effective-position helper: drag-override hat priorität über layout-berechnung.
function getPos(id: string, fallback: { x: number; y: number }, overrideMap: Map<string, { x: number; y: number }>) {
  return overrideMap.get(id) || fallback;
}

function GraphNode({ n, p, r, fill, statusColor, isSel, isHighlighted, zoom, onSelect, onDrag }: {
  n: any; p: { x: number; y: number }; r: number; fill: string; statusColor: string | null;
  isSel: boolean; isHighlighted: boolean; zoom: number;
  onSelect: (n: any) => void;
  onDrag: (id: string, x: number, y: number) => void;
}) {
  // Track mouse-down position to distinguish drag from click.
  const downRef = useRef<{ x: number; y: number }>({ x: 0, y: 0 });
  return (
    <g
      style={{ cursor: 'grab' }}
      onMouseDown={(e) => {
        e.stopPropagation();
        downRef.current.x = e.clientX;
        downRef.current.y = e.clientY;
        const startMx = e.clientX, startMy = e.clientY;
        const startPos = { x: p.x, y: p.y };
        const moveHandler = (ev: MouseEvent) => {
          const dx = (ev.clientX - startMx) / zoom;
          const dy = (ev.clientY - startMy) / zoom;
          onDrag(n.id, startPos.x + dx, startPos.y + dy);
        };
        const upHandler = () => {
          window.removeEventListener('mousemove', moveHandler);
          window.removeEventListener('mouseup', upHandler);
        };
        window.addEventListener('mousemove', moveHandler);
        window.addEventListener('mouseup', upHandler);
      }}
      onClick={(e) => {
        if (Math.abs(e.clientX - downRef.current.x) < 3 && Math.abs(e.clientY - downRef.current.y) < 3) {
          onSelect(n);
        }
      }}
    >
      <circle cx={p.x} cy={p.y} r={r + 4} fill="transparent" />
      <circle cx={p.x} cy={p.y} r={r} fill={fill} stroke={isSel ? 'var(--amber)' : statusColor || 'transparent'} strokeWidth={isSel ? 3 : isHighlighted ? 2 : 0} />
      {statusColor && (
        <circle cx={p.x + r * 0.7} cy={p.y - r * 0.7} r={3} fill={statusColor} />
      )}
      {(isSel || isHighlighted || zoom > 0.8) && (
        <text
          x={p.x} y={p.y + r + 12}
          textAnchor="middle" fontSize={10}
          fill="var(--fg-0)"
          style={{ pointerEvents: 'none', paintOrder: 'stroke', stroke: 'var(--bg-0)', strokeWidth: 3 }}
        >
          {(n.label ?? '').length > 22 ? (n.label ?? '').slice(0, 20) + '…' : (n.label ?? '')}
        </text>
      )}
    </g>
  );
}

function InnerGraphPage() {
  const [crews, setCrews] = useState<Crew[]>([]);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [categories, setCategories] = useState<any[]>([]);
  const [catFilter, setCatFilter] = useState<string>('__all__');
  const [crewFilter, setCrewFilter] = useState<string>('__all__');
  const [showCrews, setShowCrews] = useState(true);
  const [showAgents, setShowAgents] = useState(true);
  const [showTasks, setShowTasks] = useState(true);
  const [compact, setCompact] = useState(true);
  const [statusColorFilter, setStatusColorFilter] = useState<string>('');
  const [layoutMode, setLayoutMode] = useState<'radial' | 'force' | 'hierarchical' | 'grid' | 'circular'>('radial');
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  // Drag-override für nodes (TODO_GRAPH.3). Map: node-id → {x,y} position überschreibt layout.
  const [nodeOverride, setNodeOverride] = useState<Map<string, { x: number; y: number }>>(new Map());
  const [search, setSearch] = useState('');
  const [highlighted, setHighlighted] = useState<string | null>(null);
  const [selected, setSelected] = useState<GNode | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [fullscreen, setFullscreen] = useState(false);
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  async function refresh() {
    setBusy(true); setErr(null);
    try {
      const [c, a, t, cats] = await Promise.all([
        listCrews().catch(() => []),
        listAgents().catch(() => []),
        listTasks().catch(() => []),
        listCategories().catch(() => []),
      ]);
      setCrews(c || []);
      setAgents(a || []);
      setTasks(t || []);
      setCategories(cats || []);
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }
  useEffect(() => { refresh(); }, []);

  // Listen for focus events from drawer
  useEffect(() => {
    const handler = (e: any) => setHighlighted(e.detail);
    window.addEventListener('graph:focus', handler);
    return () => window.removeEventListener('graph:focus', handler);
  }, []);

  // Build graph — iterates over separate `crews`, `agents`, `tasks` state lists.
  // Previous version read nested `c.agents` / `c.tasks` which the backend never returns,
  // so agents and tasks never showed up. Backend exposes them as flat lists.
  const graph = useMemo(() => {
    const nodes: GNode[] = [];
    const edges: GEdge[] = [];
    const seen = new Set<string>();

    let visibleCrews = crews;
    if (catFilter === '__none__') visibleCrews = crews.filter((c: any) => c.category_id == null);
    else if (catFilter !== '__all__') visibleCrews = crews.filter((c: any) => String(c.category_id) === String(catFilter));
    if (crewFilter !== '__all__') visibleCrews = visibleCrews.filter((c: any) => String(c.id) === String(crewFilter));

    const visibleCrewIds = new Set(visibleCrews.map((c: any) => Number(c.id)));

    // Crew nodes
    for (const c of visibleCrews) {
      if (showCrews) {
        const id = `crew-${c.id}`;
        if (!seen.has(id)) {
          nodes.push({
          id, label: c.name || `crew ${c.id}`, type: 'crew',
          status: (c as any).status,
          description: c.description,
          process: c.process,
          verbose: c.verbose,
          memory: c.memory,
          cache: c.cache,
          created_at: c.created_at,
          crew_id: Number(c.id), crew: c.name,
        });
          seen.add(id);
        }
      }
    }

    // Agent nodes — from flat `agents` state, filtered to visible crews.
    for (const a of agents) {
      const aCrewIds: number[] = Array.isArray((a as any).crew_ids) && (a as any).crew_ids.length
        ? (a as any).crew_ids
        : (a as any).crew_id != null ? [Number((a as any).crew_id)] : [];
      if (crewFilter !== '__all__' && !aCrewIds.some(cid => String(cid) === String(crewFilter))) continue;
      if (catFilter !== '__all__' && catFilter !== '__none__' && !aCrewIds.some(cid => visibleCrewIds.has(cid))) continue;
      const aid = `agent-${a.id}`;
      if (showAgents && !seen.has(aid)) {
        const crewName = aCrewIds.length
          ? (crews.find((c: any) => c.id === aCrewIds[0])?.name || `crew ${aCrewIds[0]}`)
          : '';
        nodes.push({
          id: aid, label: a.role || a.name || `agent ${a.id}`, type: 'agent',
          status: (a as any).status,
          role: a.role,
          goal: a.goal,
          backstory: a.backstory,
          llm: a.llm,
          tools: (a as any).tools || [],
          allow_delegation: a.allow_delegation,
          created_at: a.created_at,
          crew: crewName, crew_id: aCrewIds[0],
        });
        seen.add(aid);
      }
      if (showAgents && showCrews) {
        for (const cid of aCrewIds) {
          if (visibleCrewIds.has(cid)) edges.push({ from: `crew-${cid}`, to: aid, type: 'has_agent' });
        }
      }
    }

    // Task nodes — from flat `tasks` state.
    for (const t of tasks) {
      const tCrewId = (t as any).crew_id != null ? Number((t as any).crew_id) : null;
      const tAgentId = (t as any).agent_id != null ? Number((t as any).agent_id) : null;
      if (crewFilter !== '__all__' && tCrewId !== Number(crewFilter) && tAgentId !== Number(crewFilter)) continue;
      if (catFilter !== '__all__' && catFilter !== '__none__' && tCrewId !== null && !visibleCrewIds.has(tCrewId)) continue;
      const tid = `task-${t.id}`;
      if (showTasks && !seen.has(tid)) {
        const crewName = tCrewId != null ? (crews.find((c: any) => c.id === tCrewId)?.name || '') : '';
        nodes.push({
          id: tid, label: ((t as any).description || `task ${t.id}`).slice(0, 40), type: 'task',
          status: (t as any).status,
          description: (t as any).description,
          expected_output: (t as any).expected_output,
          tools: (t as any).tools || [],
          agent_id: tAgentId ?? undefined,
          async_execution: (t as any).async_execution,
          human_input: (t as any).human_input,
          output_file: (t as any).output_file,
          created_at: (t as any).created_at,
          crew: crewName, crew_id: tCrewId ?? undefined,
        });
        seen.add(tid);
      }
      if (showTasks) {
        if (tAgentId != null && showAgents) {
          edges.push({ from: `agent-${tAgentId}`, to: tid, type: 'has_task' });
        } else if (tCrewId != null && showCrews && visibleCrewIds.has(tCrewId)) {
          edges.push({ from: `crew-${tCrewId}`, to: tid, type: 'has_task' });
        }
      }
    }
    return { nodes, edges };
  }, [crews, agents, tasks, catFilter, crewFilter, showCrews, showAgents, showTasks]);

  // Apply status-color filter
  const filteredNodes = useMemo(() => {
    if (!statusColorFilter) return graph.nodes;
    return graph.nodes.filter(n => !n.status || n.status === statusColorFilter);
  }, [graph.nodes, statusColorFilter]);

  // Search filter
  const searchMatches = useMemo(() => {
    const safeSearch = search ?? '';
    if (!safeSearch.trim()) return null;
    const s = safeSearch.toLowerCase();
    return new Set(graph.nodes.filter(n => (n.label ?? '').toLowerCase().includes(s)).map(n => n.id));
  }, [search, graph.nodes]);

  // Compute layout
  const W = 900, H = 600;
  const layout = useMemo(() => {
    const nodes = filteredNodes;
    const edges = graph.edges;
    switch (layoutMode) {
      case 'force': return layoutForce(nodes, edges, W, H);
      case 'circular': return layoutCircular(nodes, edges, W, H);
      case 'grid': return layoutGrid(nodes, edges, W, H);
      case 'hierarchical': return layoutHierarchical(nodes, edges, W, H);
      case 'radial':
      default: return layoutRadial(nodes, edges, W, H, compact);
    }
  }, [filteredNodes, graph.edges, layoutMode, compact]);

  const catOptions = useMemo(() => [
    { value: '__all__',  label: '// all categories' },
    { value: '__none__', label: '// uncategorized' },
    ...categories.map((c: any) => ({ value: String(c.id), label: c.name })),
  ], [categories]);

  const crewOptions = useMemo(() => [
    { value: '__all__', label: '// all crews' },
    ...crews.map(c => ({ value: String(c.id), label: c.name })),
  ], [crews]);

  const statusOptions = useMemo(() => [
    { value: '', label: '// all statuses' },
    { value: 'backlog', label: 'backlog' },
    { value: 'todo', label: 'to do' },
    { value: 'in_progress', label: 'in progress' },
    { value: 'review', label: 'review' },
    { value: 'done', label: 'done' },
  ], []);

  const layoutOptions = [
    { value: 'radial',       label: 'radial' },
    { value: 'force',        label: 'force-directed' },
    { value: 'hierarchical', label: 'hierarchical' },
    { value: 'grid',         label: 'grid' },
    { value: 'circular',     label: 'circular' },
  ];

  function resetView() {
    setZoom(1);
    setPan({ x: 0, y: 0 });
  }

  function exportSVG() {
    const svg = document.getElementById('graph-svg');
    if (!svg) return;
    const serializer = new XMLSerializer();
    const source = serializer.serializeToString(svg);
    const blob = new Blob([source], { type: 'image/svg+xml' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'graph.svg';
    a.click();
    URL.revokeObjectURL(url);
    push('Graph exported as SVG', 'success');
  }

  return (
    <Page
      title="graph"
      subtitle={`${layoutMode} layout · ${filteredNodes.length} nodes / ${graph.edges.length} edges · click for details`}
      status={busy ? 'busy' : 'ok'}
      statusText={busy ? 'syncing' : `${layoutMode}`}
      actions={
        <>
          <Button label="↻ refresh" variant="ghost" onClick={refresh} />
          <Button label="⤢ fullscreen" variant="ghost" onClick={() => setFullscreen(true)} />
          <Button label="⬇ export" variant="ghost" onClick={exportSVG} />
        </>
      }
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      <FilterBar
        search={search}
        onSearchChange={setSearch}
        searchPlaceholder="search nodes…"
        chips={[
          { key: 'cat-all',  label: 'all cats',  value: catFilter === '__all__' ? true : null, color: 'var(--cyan)' },
          { key: 'cat-none', label: 'uncategorized', value: catFilter === '__none__' ? true : null, color: 'var(--fg-2)' },
          ...categories.slice(0, 4).map((c: any) => ({ key: `cat-${c.id}`, label: c.name, value: catFilter === String(c.id) ? true : null, color: 'var(--amber)' })),
          { key: 'show-crews',  label: 'crews',  value: showCrews ? true : null,  color: GROUP_COLOR.crew },
          { key: 'show-agents', label: 'agents', value: showAgents ? true : null, color: GROUP_COLOR.agent },
          { key: 'show-tasks',  label: 'tasks',  value: showTasks ? true : null,  color: GROUP_COLOR.task },
          { key: 'compact',     label: 'compact', value: compact ? true : null, color: 'var(--cyan)' },
        ]}
        onChipToggle={(chip) => {
          if (chip.key === 'cat-all') setCatFilter('__all__');
          else if (chip.key === 'cat-none') setCatFilter('__none__');
          else if (chip.key.startsWith('cat-')) setCatFilter(chip.key.replace('cat-', ''));
          else if (chip.key === 'show-crews') setShowCrews(v => !v);
          else if (chip.key === 'show-agents') setShowAgents(v => !v);
          else if (chip.key === 'show-tasks') setShowTasks(v => !v);
          else if (chip.key === 'compact') setCompact(v => !v);
        }}
        onClearAll={() => { setSearch(''); setCatFilter('__all__'); setCrewFilter('__all__'); setShowCrews(true); setShowAgents(true); setShowTasks(true); setCompact(true); setStatusColorFilter(''); }}
        resultCount={filteredNodes.length}
        totalCount={graph.nodes.length}
      >
        <select value={crewFilter} onChange={(e) => setCrewFilter(e.target.value)} style={{ fontSize: 10, padding: '2px 6px', background: 'var(--bg-0)', color: 'var(--fg-0)', border: '1px solid var(--border)' }} title="crew">
          <option value="__all__">any crew</option>
          {crews.map(c => <option key={c.id} value={String(c.id)}>{c.name}</option>)}
        </select>
        <select value={statusColorFilter} onChange={(e) => setStatusColorFilter(e.target.value)} style={{ fontSize: 10, padding: '2px 6px', background: 'var(--bg-0)', color: 'var(--fg-0)', border: '1px solid var(--border)' }} title="status">
          {statusOptions.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>
        <select value={layoutMode} onChange={(e) => setLayoutMode(e.target.value as any)} style={{ fontSize: 10, padding: '2px 6px', background: 'var(--bg-0)', color: 'var(--fg-0)', border: '1px solid var(--border)' }} title="layout">
          {layoutOptions.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>
        <Button label="↺ reset layout" variant="ghost" onClick={() => setNodeOverride(new Map())} title="clear drag-overrides" />
      </FilterBar>

      <Columns sizes={[2, 1]}>
        <Panel title={`// graph (${layoutMode} layout · zoom ${Math.round(zoom * 100)}%)`}>
          <div style={{ display: 'flex', gap: 4, marginBottom: 6 }}>
            <button className="btn btn-sm btn-ghost" onClick={() => setZoom(z => Math.min(3, z + 0.2))} title="zoom in"><ZoomIn size={11} /></button>
            <button className="btn btn-sm btn-ghost" onClick={() => setZoom(z => Math.max(0.3, z - 0.2))} title="zoom out"><ZoomOut size={11} /></button>
            <button className="btn btn-sm btn-ghost" onClick={resetView} title="reset view"><Maximize2 size={11} /> reset</button>
          </div>
          <div style={{ overflow: 'hidden', border: '1px solid var(--border)', background: 'var(--bg-0)' }}>
            <svg
              id="graph-svg"
              viewBox={`0 0 ${W} ${H}`}
              style={{ width: '100%', height: 540, cursor: 'grab' }}
              onMouseDown={(e) => {
                const startX = e.clientX, startY = e.clientY;
                const startPan = { ...pan };
                const moveHandler = (ev: MouseEvent) => setPan({ x: startPan.x + (ev.clientX - startX), y: startPan.y + (ev.clientY - startY) });
                const upHandler = () => {
                  window.removeEventListener('mousemove', moveHandler);
                  window.removeEventListener('mouseup', upHandler);
                };
                window.addEventListener('mousemove', moveHandler);
                window.addEventListener('mouseup', upHandler);
              }}
              onWheel={(e) => {
                e.preventDefault();
                setZoom(z => Math.max(0.3, Math.min(3, z + (e.deltaY > 0 ? -0.1 : 0.1))));
              }}
            >
              <g transform={`translate(${pan.x}, ${pan.y}) scale(${zoom})`}>
                {/* Edges */}
                {graph.edges.map((e, i) => {
                  const a = getPos(e.from, layout.get(e.from)!, nodeOverride);
                  const b = getPos(e.to, layout.get(e.to)!, nodeOverride);
                  if (!a || !b) return null;
                  const isHighlighted = highlighted && (e.from === highlighted || e.to === highlighted);
                  return (
                    <line
                      key={i}
                      x1={a.x} y1={a.y} x2={b.x} y2={b.y}
                      stroke={e.type === 'has_agent' ? GROUP_COLOR.agent : GROUP_COLOR.task}
                      strokeWidth={isHighlighted ? 2.5 : 1}
                      strokeOpacity={isHighlighted ? 1 : 0.45}
                    />
                  );
                })}
                {/* Nodes */}
                {filteredNodes.map(n => {
                  const p = getPos(n.id, layout.get(n.id)!, nodeOverride);
                  if (!p) return null;
                  const isSel = selected?.id === n.id;
                  const isHighlighted = !!(highlighted === n.id || searchMatches?.has(n.id));
                  const statusColor = n.status ? STATUS_COLORS[n.status] : null;
                  const fill = n.type === 'crew' ? GROUP_COLOR.crew : n.type === 'agent' ? GROUP_COLOR.agent : GROUP_COLOR.task;
                  const r = n.type === 'crew' ? 14 : n.type === 'agent' ? 10 : 7;
                  return (
                    <GraphNode
                      key={n.id}
                      n={n}
                      p={p}
                      r={r}
                      fill={fill}
                      statusColor={statusColor}
                      isSel={isSel}
                      isHighlighted={isHighlighted}
                      zoom={zoom}
                      onSelect={setSelected}
                      onDrag={(id, x, y) => {
                        setNodeOverride(prev => {
                          const next = new Map(prev);
                          next.set(id, { x, y });
                          return next;
                        });
                      }}
                    />
                  );
                })}
              </g>
            </svg>
          </div>
          <div className="hint" style={{ marginTop: 6, textAlign: 'center', fontSize: 10 }}>
            drag = pan · wheel = zoom · click node = details
          </div>
        </Panel>

        <Panel title="// details">
          {selected ? (
            <div style={{ fontSize: 11 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
                <span style={{ fontSize: 10, padding: '2px 8px', background: (GROUP_COLOR[selected.type as keyof typeof GROUP_COLOR] || "#666") + "22", color: GROUP_COLOR[selected.type as keyof typeof GROUP_COLOR] || "#666" }}>{selected.type.toUpperCase()}</span>
                <div style={{ flex: 1 }} />
                <button className="btn btn-sm btn-ghost" onClick={() => setSelected(null)} title="close">✕ close</button>
              </div>
              <h2 style={{ color: 'var(--fg-0)', fontSize: 16, marginBottom: 10 }}>{selected.label}</h2>

              {selected.crew && (
                <>
                  <div className="hint">// crew</div>
                  <div style={{ color: 'var(--amber)', marginBottom: 10 }}>
                    {graph.nodes.find((n: GNode) => n.id === `crew-${selected.crew_id}`)?.label || selected.crew}
                  </div>
                </>
              )}
              {selected.status && (
                <>
                  <div className="hint">// status</div>
                  <div style={{ marginBottom: 10 }}><StatusPill status={selected.status} /></div>
                </>
              )}
              {selected.tools && selected.tools.length > 0 && (
                <>
                  <div className="hint">// tools ({selected.tools.length})</div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4, marginBottom: 10 }}>
                    {selected.tools.map((t: string) => (
                      <span key={t} className="status status-info" style={{ fontSize: 9, padding: '1px 6px' }}>{t}</span>
                    ))}
                  </div>
                </>
              )}
              {selected.description && (
                <>
                  <div className="hint">// description</div>
                  <div style={{ color: 'var(--fg-1)', fontSize: 11, marginBottom: 10, maxHeight: 200, overflow: 'auto', whiteSpace: 'pre-wrap' }}>
                    {selected.description}
                  </div>
                </>
              )}

              {/* Crew-specific fields */}
              {selected.type === 'crew' && (
                <>
                  {selected.process && (
                    <>
                      <div className="hint">// process</div>
                      <div style={{ color: 'var(--fg-1)', fontSize: 11, marginBottom: 8 }}>
                        <span style={{ color: 'var(--cyan)', fontFamily: 'var(--font-mono)' }}>{selected.process}</span>
                      </div>
                    </>
                  )}
                  {(selected.verbose || selected.memory || selected.cache) && (
                    <>
                      <div className="hint">// flags</div>
                      <div style={{ display: 'flex', gap: 4, marginBottom: 8, flexWrap: 'wrap' }}>
                        {selected.verbose && <span className="status status-info" style={{ fontSize: 9, padding: '1px 6px' }}>verbose</span>}
                        {selected.memory && <span className="status status-info" style={{ fontSize: 9, padding: '1px 6px' }}>memory</span>}
                        {selected.cache && <span className="status status-info" style={{ fontSize: 9, padding: '1px 6px' }}>cache</span>}
                      </div>
                    </>
                  )}
                </>
              )}

              {/* Agent-specific fields */}
              {selected.type === 'agent' && (
                <>
                  {selected.role && (
                    <>
                      <div className="hint">// role</div>
                      <div style={{ color: 'var(--fg-0)', fontSize: 11, marginBottom: 8, fontWeight: 600 }}>
                        {selected.role}
                      </div>
                    </>
                  )}
                  {selected.goal && (
                    <>
                      <div className="hint">// goal</div>
                      <div style={{ color: 'var(--fg-1)', fontSize: 11, marginBottom: 8, whiteSpace: 'pre-wrap' }}>
                        {selected.goal}
                      </div>
                    </>
                  )}
                  {selected.backstory && (
                    <>
                      <div className="hint">// backstory</div>
                      <div style={{ color: 'var(--fg-1)', fontSize: 11, marginBottom: 8, maxHeight: 160, overflow: 'auto', whiteSpace: 'pre-wrap' }}>
                        {selected.backstory}
                      </div>
                    </>
                  )}
                  {selected.llm && (
                    <>
                      <div className="hint">// llm</div>
                      <div style={{ color: 'var(--cyan)', fontSize: 11, marginBottom: 8, fontFamily: 'var(--font-mono)' }}>
                        {selected.llm}
                      </div>
                    </>
                  )}
                  {selected.allow_delegation && (
                    <div style={{ marginBottom: 8 }}>
                      <span className="status status-info" style={{ fontSize: 9, padding: '1px 6px' }}>allow_delegation</span>
                    </div>
                  )}
                </>
              )}

              {/* Task-specific fields */}
              {selected.type === 'task' && (
                <>
                  {selected.expected_output && (
                    <>
                      <div className="hint">// expected output</div>
                      <div style={{ color: 'var(--fg-1)', fontSize: 11, marginBottom: 8, whiteSpace: 'pre-wrap' }}>
                        {selected.expected_output}
                      </div>
                    </>
                  )}
                  {selected.agent_id != null && (
                    <>
                      <div className="hint">// agent</div>
                      <div style={{ color: 'var(--cyan)', fontSize: 11, marginBottom: 8, fontFamily: 'var(--font-mono)' }}>
                        agent-{selected.agent_id}
                      </div>
                    </>
                  )}
                  {(selected.async_execution || selected.human_input) && (
                    <>
                      <div className="hint">// flags</div>
                      <div style={{ display: 'flex', gap: 4, marginBottom: 8, flexWrap: 'wrap' }}>
                        {selected.async_execution && <span className="status status-info" style={{ fontSize: 9, padding: '1px 6px' }}>async</span>}
                        {selected.human_input && <span className="status status-info" style={{ fontSize: 9, padding: '1px 6px' }}>human_input</span>}
                      </div>
                    </>
                  )}
                  {selected.output_file && (
                    <>
                      <div className="hint">// output file</div>
                      <div style={{ color: 'var(--fg-1)', fontSize: 11, marginBottom: 8, fontFamily: 'var(--font-mono)' }}>
                        {selected.output_file}
                      </div>
                    </>
                  )}
                </>
              )}

              <div className="hint">// connections</div>
              <div style={{ fontSize: 11, marginBottom: 10 }}>
                in: {graph.edges.filter((e: GEdge) => e.to === selected.id).length} · out: {graph.edges.filter((e: GEdge) => e.from === selected.id).length}
              </div>
              {(() => {
                const incoming = graph.edges.filter((e: GEdge) => e.to === selected.id);
                const outgoing = graph.edges.filter((e: GEdge) => e.from === selected.id);
                const neighbors = [
                  ...incoming.map((e: GEdge) => graph.nodes.find((n: GNode) => n.id === e.from)),
                  ...outgoing.map((e: GEdge) => graph.nodes.find((n: GNode) => n.id === e.to)),
                ].filter(Boolean);
                if (neighbors.length === 0) return null;
                return (
                  <>
                    <div className="hint">// neighbors</div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 2, marginBottom: 10 }}>
                      {neighbors.slice(0, 10).filter((n): n is GNode => !!n).map((n) => (
                        <button
                          key={n.id}
                          className="btn btn-sm btn-ghost"
                          style={{ justifyContent: 'flex-start', padding: '2px 8px' }}
                          onClick={() => {
                            const evt = new CustomEvent('graph:focus', { detail: n.id });
                            window.dispatchEvent(evt);
                            setSelected(n);
                          }}
                        >
                          <span style={{ color: GROUP_COLOR[n.type as keyof typeof GROUP_COLOR] || "#666" }}>{n.type}</span>
                          <span style={{ color: 'var(--fg-0)', marginLeft: 6 }}>{n.label}</span>
                        </button>
                      ))}
                      {neighbors.length > 10 && <div className="hint">… +{neighbors.length - 10} more</div>}
                    </div>
                  </>
                );
              })()}
              <div style={{ marginTop: 12, display: 'flex', gap: 6 }}>
                <Button label={`go to ${selected.type}`} variant="primary" onClick={() => window.location.href = selected.type === 'crew' ? '/crews' : selected.type === 'agent' ? '/agents' : '/tasks'} />
                <CopyButton value={selected.label} label="copy name" showToast={(m: string) => console.log(m)} />
              </div>
            </div>
          ) : (
            <Empty>// click a node to view details</Empty>
          )}
        </Panel>
      </Columns>

      <Panel title="// entities in scope">
        <DataTable<any>
          rows={graph.nodes.map(n => ({
            id: n.id,
            type: n.type,
            label: n.label,
            crew: n.crew || '—',
            status: n.status || '—',
          }))}
          compact
          pageSize={10}
          columns={[
            { key: 'type', label: 'Type', width: '10%', render: (r: any) => <span style={{ color: GROUP_COLOR[r.type as keyof typeof GROUP_COLOR] }}>{r.type}</span> },
            { key: 'label', label: 'Label', render: (r: any) => <span style={{ color: 'var(--fg-0)' }}>{r.label}</span> },
            { key: 'crew', label: 'Crew', render: (r: any) => <span style={{ color: 'var(--amber)' }}>{r.crew}</span> },
            { key: 'status', label: 'Status', width: '15%', render: (r: any) => r.status !== '—' ? <StatusPill status={r.status} /> : <span style={{ color: 'var(--fg-2)' }}>—</span> },
          ]}
          onRowClick={(row) => setSelected(graph.nodes.find(n => n.id === row.id) || null)}
        />
      </Panel>

      {/* Detail-Drawer deprecated: content merged into inline // details panel above.
          Kept here as a no-op for backward compatibility, in case any external code
          dispatches "graph:open-drawer" expecting the overlay.
          See git blame 2026-07-30 — UX feedback: drawer overlapped details panel. */}
      {false && selected && <GraphDetailDrawer node={selected} nodes={graph.nodes} edges={graph.edges} onClose={() => setSelected(null)} />}

      {/* Fullscreen modal */}
      {fullscreen && (
        <div style={{
          position: 'fixed', inset: 0, background: 'var(--bg-0)', zIndex: 200,
          padding: 16, overflow: 'hidden',
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
            <h2 style={{ color: 'var(--amber)' }}>// graph (fullscreen)</h2>
            <Button label="✕ exit" onClick={() => setFullscreen(false)} />
          </div>
          <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', height: 'calc(100vh - 60px)', background: 'var(--bg-0)' }}>
            <g transform={`translate(${pan.x}, ${pan.y}) scale(${zoom})`}>
              {graph.edges.map((e, i) => {
                const a = getPos(e.from, layout.get(e.from)!, nodeOverride);
                const b = getPos(e.to, layout.get(e.to)!, nodeOverride);
                if (!a || !b) return null;
                return <line key={i} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke={e.type === 'has_agent' ? GROUP_COLOR.agent : GROUP_COLOR.task} strokeWidth={1} strokeOpacity={0.4} />;
              })}
              {filteredNodes.map(n => {
                const p = getPos(n.id, layout.get(n.id)!, nodeOverride);
                if (!p) return null;
                const fill = n.type === 'crew' ? GROUP_COLOR.crew : n.type === 'agent' ? GROUP_COLOR.agent : GROUP_COLOR.task;
                const r = n.type === 'crew' ? 14 : n.type === 'agent' ? 10 : 7;
                return (
                  <g key={n.id}>
                    <circle cx={p.x} cy={p.y} r={r} fill={fill} onClick={() => setSelected(n)} style={{ cursor: 'pointer' }} />
                    <text x={p.x} y={p.y + r + 12} textAnchor="middle" fontSize={10} fill="var(--fg-0)" style={{ pointerEvents: 'none' }}>{n.label.length > 22 ? n.label.slice(0, 20) + '…' : n.label}</text>
                  </g>
                );
              })}
            </g>
          </svg>
        </div>
      )}
    </Page>
  );
}

export default function GraphPage() {
  return (
    <ProtectedPage>
      <InnerGraphPage />
    </ProtectedPage>
  );
}