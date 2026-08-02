'use client';
import { useEffect, useMemo, useState } from 'react';
import { Page, ErrBanner, Empty, Panel, Loading } from '@/components/Page';
import {
  Button, TextInput, TextArea, Selectbox, Columns,
  Modal, ConfirmDialog, useToast, ToastContainer, Expander, Slider, Multiselect, NumberInput, Checkbox,
  DataTable, FilterBar, StatusPill, CopyButton, ConfirmButton, EmptyState,
} from '@/lib/ui';
import { t, useT } from '@/lib/i18n';
import {
  getAuthStatus, listAgents, createAgent, updateAgent, removeAgent, listCategories, listCrews, listTools, type Agent, type Crew, type Tool,
} from '@/lib/api';
import { Plus, Trash2, Save, Bot, Tag, Copy, Edit3, ExternalLink, Filter } from 'lucide-react';
import { ProtectedPage } from "@/components/ProtectedPage";

function InnerAgentsPage() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [authed, setAuthed] = useState<boolean | null>(null);
  const [crews, setCrews] = useState<Crew[]>([]);
  const [tools, setTools] = useState<Tool[]>([]);
  const [categories, setCategories] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [catFilter, setCatFilter] = useState<string>('__all__');
  const [crewFilter, setCrewFilter] = useState<string>('');
  const [toolsFilter, setToolsFilter] = useState<string>('');
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [sortBy, setSortBy] = useState<string>('role');
  const [editTarget, setEditTarget] = useState<Agent | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState<Agent | null>(null);
  const [selectedKeys, setSelectedKeys] = useState<(string | number)[]>([]);
  const [bulkCategoryOpen, setBulkCategoryOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [form, setForm] = useState<any>(defaultForm());
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  function defaultForm() {
    return {
      role: 'new-agent',
      goal: 'Do something useful',
      backstory: '',
      model: 'gpt-4o',
      temperature: 0.7,
      tools: [] as string[],
      allow_delegation: false,
      allow_code_execution: false,
      max_iter: 25,
      max_rpm: 0,
      category_id: null as number | null,
    };
  }

  async function refresh() {
    setBusy(true); setErr(null);
    try {
      const [a, c, t, cats] = await Promise.all([
        listAgents(),
        listCrews().catch(() => []),
        listTools().catch(() => []),
        listCategories().catch(() => []),
      ]);
      setAgents(a || []);
      setCrews(c || []);
      setTools(t || []);
      setCategories(cats || []);
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }
  useEffect(() => { refresh(); }, []);

  // Crew membership map
  const agentCrewMap = useMemo(() => {
    const map: Record<string, string[]> = {};
    for (const c of crews) {
      for (const a of (c as any).agents || []) {
        const id = String(a.id);
        if (!map[id]) map[id] = [];
        map[id].push(c.name);
      }
    }
    return map;
  }, [crews]);

  const catNameMap = useMemo(() => {
    const m: Record<string, string> = {};
    for (const c of categories) m[String(c.id)] = c.name;
    return m;
  }, [categories]);

  const filtered = useMemo(() => {
    let arr = agents as any[];
    if (catFilter === '__none__') arr = arr.filter(a => a.category_id == null);
    else if (catFilter !== '__all__') arr = arr.filter(a => String(a.category_id) === String(catFilter));
    if (crewFilter) {
      arr = arr.filter(a => (agentCrewMap[String(a.id)] || []).some(name => name === crewFilter));
    }
    if (toolsFilter) {
      arr = arr.filter(a => Array.isArray(a.tools) && a.tools.some((t: any) => {
        const name = typeof t === 'string' ? t : t.name;
        return name === toolsFilter;
      }));
    }
    if (statusFilter === 'assigned') arr = arr.filter(a => (agentCrewMap[String(a.id)] || []).length > 0);
    else if (statusFilter === 'unassigned') arr = arr.filter(a => (agentCrewMap[String(a.id)] || []).length === 0);
    if (search.trim()) {
      const s = search.toLowerCase();
      arr = arr.filter(a =>
        String(a.role || '').toLowerCase().includes(s) ||
        String(a.goal || '').toLowerCase().includes(s) ||
        String(a.backstory || '').toLowerCase().includes(s),
      );
    }
    // Apply sort
    arr = [...arr].sort((a, b) => {
      switch (sortBy) {
        case 'role': return String(a.role || '').localeCompare(String(b.role || ''));
        case 'goal': return String(a.goal || '').localeCompare(String(b.goal || ''));
        case 'tools': return (b.tools?.length ?? 0) - (a.tools?.length ?? 0);
        case 'crews': return (agentCrewMap[String(b.id)]?.length ?? 0) - (agentCrewMap[String(a.id)]?.length ?? 0);
        case 'temperature': return (Number(b.temperature) || 0) - (Number(a.temperature) || 0);
        default: return 0;
      }
    });
    return arr;
  }, [agents, search, catFilter, crewFilter, toolsFilter, statusFilter, sortBy, agentCrewMap]);

  async function doCreate() {
    setBusy(true);
    try {
      const body: any = {
        role: form.role, goal: form.goal, backstory: form.backstory,
        model: form.model, temperature: form.temperature, tools: form.tools,
        allow_delegation: form.allow_delegation, allow_code_execution: form.allow_code_execution,
        max_iter: form.max_iter, max_rpm: form.max_rpm, category_id: form.category_id,
      };
      await createAgent(body);
      push('Agent created', 'success');
      setCreateOpen(false);
      setForm(defaultForm());
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Create failed', 'error'); }
    setBusy(false);
  }

  async function doSave() {
    if (!editTarget) return;
    setBusy(true);
    try {
      const body: any = {
        role: form.role, goal: form.goal, backstory: form.backstory,
        model: form.model, temperature: form.temperature, tools: form.tools,
        allow_delegation: form.allow_delegation, allow_code_execution: form.allow_code_execution,
        max_iter: form.max_iter, max_rpm: form.max_rpm, category_id: form.category_id,
      };
      await updateAgent(editTarget.id, body);
      push('Agent saved', 'success');
      setEditTarget(null);
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Save failed', 'error'); }
    setBusy(false);
  }

  async function doDelete(a: Agent) {
    setBusy(true);
    try {
      await removeAgent(a.id);
      push(`Agent "${a.role}" deleted`, 'success');
      setConfirmDelete(null);
      setSelectedKeys(prev => prev.filter(k => String(k) !== String(a.id)));
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Delete failed', 'error'); }
    setBusy(false);
  }

  async function doDuplicate(a: Agent) {
    setBusy(true);
    try {
      const body: any = {
        ...a,
        role: `${a.role}-copy-${Date.now().toString(36).slice(-4)}`,
        id: undefined,
        created_at: undefined,
        updated_at: undefined,
      };
      delete body.id;
      await createAgent(body);
      push(`Agent duplicated as "${body.role}"`, 'success');
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Duplicate failed', 'error'); }
    setBusy(false);
  }

  async function doBulkDelete() {
    if (selectedKeys.length === 0) return;
    setBusy(true);
    let ok = 0, fail = 0;
    for (const k of selectedKeys) {
      try {
        await removeAgent(k);
        ok++;
      } catch { fail++; }
    }
    push(`Deleted ${ok} agents${fail ? `, ${fail} failed` : ''}`, fail ? 'warning' : 'success');
    setSelectedKeys([]);
    await refresh();
    setBusy(false);
  }

  async function doBulkMoveCategory(catId: number | null) {
    if (selectedKeys.length === 0) return;
    setBusy(true);
    let ok = 0, fail = 0;
    for (const k of selectedKeys) {
      try {
        await updateAgent(k, { category_id: catId });
        ok++;
      } catch { fail++; }
    }
    push(`Moved ${ok} agents to category${fail ? `, ${fail} failed` : ''}`, fail ? 'warning' : 'success');
    setSelectedKeys([]);
    setBulkCategoryOpen(false);
    await refresh();
    setBusy(false);
  }

  function openEdit(a: Agent) {
    setEditTarget(a);
    setForm({
      role: a.role || '',
      goal: a.goal || '',
      backstory: (a as any).backstory || '',
      model: (a as any).model || 'gpt-4o',
      temperature: Number((a as any).temperature ?? 0.7),
      tools: Array.isArray((a as any).tools) ? (a as any).tools.map((t: any) => typeof t === 'string' ? t : t.name || String(t)) : [],
      allow_delegation: Boolean((a as any).allow_delegation),
      allow_code_execution: Boolean((a as any).allow_code_execution),
      max_iter: Number((a as any).max_iter ?? 25),
      max_rpm: Number((a as any).max_rpm ?? 0),
      category_id: (a as any).category_id ?? null,
    });
  }

  const crewFilterOptions = useMemo(() => {
    const names = new Set<string>();
    for (const c of crews) names.add(c.name);
    return Array.from(names).sort();
  }, [crews]);

  const toolsFilterOptions = useMemo(() => {
    const names = new Set<string>();
    for (const a of agents as any[]) {
      for (const t of a.tools || []) {
        const n = typeof t === 'string' ? t : t.name;
        if (n) names.add(String(n));
      }
    }
    return Array.from(names).sort();
  }, [agents]);

  const catOptions = useMemo(() => [
    { value: '__all__',  label: '// all categories' },
    { value: '__none__', label: '// uncategorized' },
    ...categories.map((c: any) => ({ value: String(c.id), label: c.name })),
  ], [categories]);

  const formCatOptions = useMemo(() => [
    { value: '__none__', label: '// none' },
    ...categories.map((c: any) => ({ value: String(c.id), label: c.name })),
  ], [categories]);

  const toolOptions = useMemo(() =>
    tools.map(t => ({ value: t.name, label: t.name })),
    [tools]);

  const modelOptions = [
    { value: 'gpt-4o',            label: 'gpt-4o (OpenAI)' },
    { value: 'gpt-4o-mini',       label: 'gpt-4o-mini (OpenAI)' },
    { value: 'claude-sonnet-4-5', label: 'claude-sonnet-4-5 (Anthropic)' },
    { value: 'llama3.1',          label: 'llama3.1 (Ollama)' },
    { value: 'mixtral-8x7b',       label: 'mixtral-8x7b (Groq)' },
  ];

  return (
    <Page
      title="agents"
      subtitle="manage crew members · filter, sort, bulk-edit"
      status={busy ? 'busy' : 'ok'}
      statusText={busy ? 'syncing' : `${filtered.length} / ${agents.length}`}
      actions={
        <>
          <Button label="↻ refresh" variant="ghost" onClick={refresh} />
          <Button label="+ new agent" variant="primary" onClick={() => { setCreateOpen(true); setForm(defaultForm()); }} />
        </>
      }
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      {/* Filters — knowledge-style: search input + category <select> dropdown (Phase 14) */}
      <div style={{ display: 'flex', gap: 8, marginBottom: 12, flexWrap: 'wrap', alignItems: 'center' }}>
        <input
          type="text"
          value={search}
          onChange={e => setSearch(e.target.value)}
          placeholder="// search role, goal, backstory"
          style={{ flex: 1, minWidth: 200, padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)' }}
        />
        <select
          value={catFilter}
          onChange={e => setCatFilter(e.target.value)}
          title="filter by category"
          style={{ padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)', minWidth: 180 }}
        >
          <option value="__all__">// all cats ({agents.length})</option>
          {categories.map((c: any) => (
            <option key={c.id} value={String(c.id)}>
              {c.name} ({agents.filter((a: any) => String(a.category_id) === String(c.id)).length})
            </option>
          ))}
          {(() => {
            const count = agents.filter((a: any) => a.category_id == null).length;
            return count > 0 ? <option value="__none__">uncategorized ({count})</option> : null;
          })()}
        </select>
        {crewFilterOptions.length > 5 && (
          <select value={crewFilter} onChange={(e) => setCrewFilter(e.target.value)} style={{ padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)' }} title="crew filter">
            <option value="">any crew</option>
            {crewFilterOptions.map(n => <option key={n} value={n}>{n}</option>)}
          </select>
        )}
        {toolsFilterOptions.length > 5 && (
          <select value={toolsFilter} onChange={(e) => setToolsFilter(e.target.value)} style={{ padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)' }} title="tool filter">
            <option value="">any tool</option>
            {toolsFilterOptions.map(n => <option key={n} value={n}>{n}</option>)}
          </select>
        )}
        <select
          value={statusFilter}
          onChange={e => setStatusFilter(e.target.value)}
          title="filter by assignment status"
          style={{ padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)' }}
        >
          <option value="">// any status</option>
          <option value="assigned">assigned</option>
          <option value="unassigned">unassigned</option>
        </select>
        <select
          value={sortBy}
          onChange={e => setSortBy(e.target.value)}
          title="sort agents by"
          style={{ padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)' }}
        >
          <option value="role">sort: role</option>
          <option value="goal">sort: goal</option>
          <option value="tools">sort: #tools</option>
          <option value="crews">sort: #crews</option>
          <option value="temperature">sort: temperature</option>
        </select>
        {(search || catFilter !== '__all__' || crewFilter || toolsFilter || statusFilter) && (
          <button
            className="btn btn-sm btn-ghost"
            onClick={() => { setSearch(''); setCatFilter('__all__'); setCrewFilter(''); setToolsFilter(''); setStatusFilter(''); }}
            title="clear all filters"
            style={{ padding: '4px 10px', fontSize: 11 }}
          >
            ✕ clear filters
          </button>
        )}
      </div>

      {/* Bulk action bar appears when items selected */}
      {selectedKeys.length > 0 && (
        <div style={{
          display: 'flex', alignItems: 'center', gap: 8,
          padding: '6px 10px', border: '1px solid var(--amber)',
          background: 'rgba(255,176,0,0.06)', marginBottom: 10,
        }}>
          <span style={{ fontSize: 11, color: 'var(--amber)' }}>⚡ {selectedKeys.length} selected</span>
          <div style={{ flex: 1 }} />
          <button className="btn btn-sm btn-ghost" onClick={() => setBulkCategoryOpen(true)}>
            <Tag size={11} /> move to category
          </button>
          <ConfirmButton
            label="delete all"
            confirmLabel={`delete ${selectedKeys.length}`}
            danger="danger"
            onConfirm={doBulkDelete}
          />
          <button className="btn btn-sm btn-ghost" onClick={() => setSelectedKeys([])}>✕ clear</button>
        </div>
      )}

      {filtered.length === 0 ? (
        <EmptyState
          variant={search || catFilter !== '__all__' || crewFilter || toolsFilter || statusFilter ? 'filter' : 'default'}
          title={search || catFilter !== '__all__' || crewFilter ? '// no agents match the filter' : '// no agents yet'}
          message={!search && catFilter === '__all__' && !crewFilter ? 'Create your first agent to power a crew.' : undefined}
          action={(!search && catFilter === '__all__' && !crewFilter) ? { label: '+ new agent', onClick: () => setCreateOpen(true) } : { label: '✕ clear filters', onClick: () => { setSearch(''); setCatFilter('__all__'); setCrewFilter(''); setToolsFilter(''); setStatusFilter(''); } }}
        />
      ) : (
        <DataTable<any>
          rows={filtered}
          rowKey={(r) => String(r.id)}
          selectable
          selectedKeys={selectedKeys}
          onSelectionChange={setSelectedKeys}
          maxHeight={680}
          pageSize={25}
          compact
          caption={`${filtered.length} agents · click row to edit · checkboxes for bulk action`}
          columns={[
            {
              key: 'role', label: 'Role', sortable: true, width: '18%',
              render: (row) => (
                <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  <Bot size={12} style={{ color: 'var(--cyan)' }} />
                  <span style={{ color: 'var(--fg-0)' }}>{row.role}</span>
                  <CopyButton value={row.role} label="" showToast={push} title="copy role" />
                </div>
              ),
            },
            {
              key: 'goal', label: 'Goal', sortable: true, width: '24%',
              render: (row) => (
                <span style={{ color: 'var(--fg-1)', fontSize: 11, display: 'block', maxWidth: 280, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={row.goal}>
                  {row.goal || <span style={{ color: 'var(--fg-2)' }}>—</span>}
                </span>
              ),
            },
            {
              key: 'category', label: 'Category', width: '10%',
              render: (row) => row.category_id ? (
                <span className="status status-info" style={{ fontSize: 9, padding: '1px 6px' }}>{catNameMap[String(row.category_id)] || `#${row.category_id}`}</span>
              ) : <span style={{ color: 'var(--fg-2)', fontSize: 10 }}>—</span>,
            },
            {
              key: 'model', label: 'Model', width: '12%',
              render: (row) => <code style={{ color: 'var(--cyan)', fontSize: 10 }}>{row.model || 'gpt-4o'}</code>,
            },
            {
              key: 'tools', label: 'Tools', sortable: true, width: '14%', align: 'center',
              render: (row) => (
                <span style={{ color: 'var(--amber)' }}>{row.tools?.length ?? 0}</span>
              ),
              sortFn: (a, b) => (a.tools?.length ?? 0) - (b.tools?.length ?? 0),
            },
            {
              key: 'crews', label: 'Crews', sortable: true, width: '12%', align: 'center',
              render: (row) => {
                const cs = agentCrewMap[String(row.id)] || [];
                if (cs.length === 0) return <span style={{ color: 'var(--fg-2)', fontSize: 10 }}>—</span>;
                return <span className="status status-ok" style={{ fontSize: 9, padding: '1px 6px' }}>{cs.length}</span>;
              },
              sortFn: (a, b) => (agentCrewMap[String(a.id)]?.length ?? 0) - (agentCrewMap[String(b.id)]?.length ?? 0),
            },
            {
              key: 'temperature', label: 'Temp', sortable: true, width: '6%', align: 'center',
              render: (row) => <span style={{ color: 'var(--amber)', fontSize: 11 }}>{Number(row.temperature ?? 0.7).toFixed(1)}</span>,
            },
            {
              key: 'actions', label: 'Actions', width: '14%', align: 'right',
              render: (row) => (
                <div className="dt-actions">
                  <button className="btn btn-sm btn-ghost" onClick={(e) => { e.stopPropagation(); openEdit(row); }} title="edit">
                    <Edit3 size={11} />
                  </button>
                  <button className="btn btn-sm btn-ghost" onClick={(e) => { e.stopPropagation(); doDuplicate(row); }} title="duplicate">
                    <Copy size={11} />
                  </button>
                  <ConfirmButton
                    label="🗑"
                    confirmLabel="delete?"
                    danger="danger"
                    onConfirm={() => doDelete(row)}
                  />
                </div>
              ),
            },
          ]}
          onRowClick={(row) => openEdit(row)}
        />
      )}

      {/* Create / Edit Modal */}
      <Modal
        open={createOpen || (editTarget !== null && !confirmDelete)}
        onClose={() => { setCreateOpen(false); setEditTarget(null); }}
        title={editTarget ? `edit: ${editTarget.role}` : '+ new agent'}
        size="lg"
        actions={
          <>
            <button className="btn btn-ghost" onClick={() => { setCreateOpen(false); setEditTarget(null); }}>cancel</button>
            <button className="btn btn-primary" disabled={busy || !form.role} onClick={editTarget ? doSave : doCreate}>
              <Save size={12} /> {editTarget ? 'save' : 'create'}
            </button>
          </>
        }
      >
        <Columns sizes={[1, 1]}>
          <TextInput label="role *" value={form.role} onChange={(v) => setForm({ ...form, role: v })} placeholder="senior-research-analyst" required />
          <Selectbox label="model" value={form.model} onChange={(v) => setForm({ ...form, model: v })} options={modelOptions} />
        </Columns>
        <TextArea label="goal" value={form.goal} onChange={(v) => setForm({ ...form, goal: v })} rows={2} placeholder="What this agent should achieve" />
        <TextArea label="backstory" value={form.backstory} onChange={(v) => setForm({ ...form, backstory: v })} rows={3} placeholder="Background/personality of this agent" />
        <Columns sizes={[1, 1]}>
          <Slider label="temperature" value={Math.round((form.temperature || 0) * 100)} onChange={(v) => setForm({ ...form, temperature: v / 100 })} min={0} max={200} hint="0 = deterministic, 2 = creative" />
          <Selectbox label="category" value={form.category_id === null ? '__none__' : String(form.category_id)} onChange={(v) => setForm({ ...form, category_id: v === '__none__' ? null : Number(v) })} options={formCatOptions} />
        </Columns>
        <Multiselect label="tools" values={form.tools || []} onChange={(vs) => setForm({ ...form, tools: vs })} options={toolOptions} hint="select tools this agent can use" />
        <Columns sizes={[1, 1, 1, 1]}>
          <NumberInput label="max iterations" value={form.max_iter} onChange={(v) => setForm({ ...form, max_iter: v })} min={1} hint="agent loop limit" />
          <NumberInput label="max RPM" value={form.max_rpm} onChange={(v) => setForm({ ...form, max_rpm: v })} min={0} hint="0 = unlimited" />
          <Checkbox label="allow delegation" value={form.allow_delegation} onChange={(v) => setForm({ ...form, allow_delegation: v })} />
          <Checkbox label="code execution" value={form.allow_code_execution} onChange={(v) => setForm({ ...form, allow_code_execution: v })} />
        </Columns>
      </Modal>

      {/* Bulk-move-category modal */}
      <Modal
        open={bulkCategoryOpen}
        onClose={() => setBulkCategoryOpen(false)}
        title={`move ${selectedKeys.length} agents to category`}
        size="sm"
        actions={
          <>
            <button className="btn btn-ghost" onClick={() => setBulkCategoryOpen(false)}>cancel</button>
          </>
        }
      >
        <Selectbox
          label="new category"
          value="__none__"
          onChange={(v) => doBulkMoveCategory(v === '__none__' ? null : Number(v))}
          options={formCatOptions}
        />
        <div className="hint" style={{ marginTop: 6 }}>// {selectedKeys.length} agents will be re-categorized</div>
      </Modal>

      <ConfirmDialog
        open={confirmDelete !== null}
        onConfirm={() => confirmDelete && doDelete(confirmDelete)}
        onCancel={() => setConfirmDelete(null)}
        title="Delete agent?"
        message={`Permanently delete '${confirmDelete?.role ?? ''}'? This cannot be undone.`}
      />
    </Page>
  );
}

export default function AgentsPage() {
  return (
    <ProtectedPage>
      <InnerAgentsPage />
    </ProtectedPage>
  );
}