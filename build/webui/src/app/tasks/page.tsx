'use client';
import { useEffect, useMemo, useState } from 'react';
import { Page, ErrBanner, Empty } from '@/components/Page';
import {
  Button, TextInput, TextArea, Selectbox, Columns,
  Modal, ConfirmDialog, useToast, ToastContainer, Checkbox, Multiselect,
  DataTable, FilterBar, StatusPill, CopyButton, ConfirmButton, EmptyState,
} from '@/lib/ui';
import { t, useT } from '@/lib/i18n';
import {
  getAuthStatus, listTasks, createTask, updateTask, removeTask, listCategories, listAgents, listCrews, type Task, type Agent,
} from '@/lib/api';
import { Plus, Trash2, Save, ListChecks, Edit3, Copy, Tag } from 'lucide-react';
import { ProtectedPage } from "@/components/ProtectedPage";

function InnerTasksPage() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [authed, setAuthed] = useState<boolean | null>(null);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [crews, setCrews] = useState<any[]>([]);
  const [categories, setCategories] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [catFilter, setCatFilter] = useState<string>('__all__');
  const [agentFilter, setAgentFilter] = useState<string>('');
  const [crewFilter, setCrewFilter] = useState<string>('');
  const [asyncFilter, setAsyncFilter] = useState<string>('');
  const [outputFilter, setOutputFilter] = useState<string>('');
  const [sortBy, setSortBy] = useState<string>('description');
  const [editTarget, setEditTarget] = useState<Task | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState<Task | null>(null);
  const [selectedKeys, setSelectedKeys] = useState<(string | number)[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [form, setForm] = useState<any>(defaultForm());
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  function defaultForm() {
    return {
      description: '',
      expected_output: '',
      agent_id: null as number | null,
      tools: [] as string[],
      context: '',
      async_execution: false,
      output_json: '',
      output_pydantic: '',
      category_id: null as number | null,
    };
  }

  async function refresh() {
    setBusy(true); setErr(null);
    try {
      const [t, a, c, cats] = await Promise.all([
        listTasks(),
        listAgents().catch((e: any) => { if (e?.status === 401) throw e; return []; }),
        listCrews().catch(() => []),
        listCategories().catch(() => []),
      ]);
      setTasks(t || []);
      setAgents(a || []);
      setCrews(c || []);
      setCategories(cats || []);
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }
  useEffect(() => { refresh(); }, []);

  const taskCrewMap = useMemo(() => {
    const map: Record<string, string[]> = {};
    for (const c of crews) {
      for (const t of (c as any).tasks || []) {
        const id = String(t.id);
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

  const agentNameMap = useMemo(() => {
    const m: Record<string, string> = {};
    for (const a of agents) m[String(a.id)] = (a as any).role || `#${a.id}`;
    return m;
  }, [agents]);

  const filtered = useMemo(() => {
    let arr = tasks as any[];
    if (catFilter === '__none__') arr = arr.filter(t => t.category_id == null);
    else if (catFilter !== '__all__') arr = arr.filter(t => String(t.category_id) === String(catFilter));
    if (agentFilter) arr = arr.filter(t => String(t.agent_id) === String(agentFilter));
    if (crewFilter) arr = arr.filter(t => (taskCrewMap[String(t.id)] || []).some(name => name === crewFilter));
    if (asyncFilter === 'yes') arr = arr.filter(t => Boolean(t.async_execution));
    else if (asyncFilter === 'no') arr = arr.filter(t => !t.async_execution);
    if (outputFilter === 'json') arr = arr.filter(t => t.output_json);
    else if (outputFilter === 'pydantic') arr = arr.filter(t => t.output_pydantic);
    else if (outputFilter === 'none') arr = arr.filter(t => !t.output_json && !t.output_pydantic);
    if (search.trim()) {
      const s = search.toLowerCase();
      arr = arr.filter(t =>
        String(t.description || '').toLowerCase().includes(s) ||
        String(t.expected_output || '').toLowerCase().includes(s),
      );
    }
    arr = [...arr].sort((a, b) => {
      switch (sortBy) {
        case 'description': return String(a.description || '').localeCompare(String(b.description || ''));
        case 'agent':      return String(agentNameMap[String(a.agent_id)] || '').localeCompare(String(agentNameMap[String(b.agent_id)] || ''));
        case 'tools':      return (b.tools?.length ?? 0) - (a.tools?.length ?? 0);
        case 'crews':      return (taskCrewMap[String(b.id)]?.length ?? 0) - (taskCrewMap[String(a.id)]?.length ?? 0);
        case 'async':      return Number(b.async_execution) - Number(a.async_execution);
        default: return 0;
      }
    });
    return arr;
  }, [tasks, search, catFilter, agentFilter, crewFilter, asyncFilter, outputFilter, sortBy, taskCrewMap, agentNameMap]);

  async function doCreate() {
    setBusy(true);
    try {
      const body: any = {
        description: form.description, expected_output: form.expected_output,
        agent_id: form.agent_id, tools: form.tools, context: form.context,
        async_execution: form.async_execution, category_id: form.category_id,
      };
      if (form.output_json) body.output_json = form.output_json;
      if (form.output_pydantic) body.output_pydantic = form.output_pydantic;
      await createTask(body);
      push('Task created', 'success');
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
        description: form.description, expected_output: form.expected_output,
        agent_id: form.agent_id, tools: form.tools, context: form.context,
        async_execution: form.async_execution, category_id: form.category_id,
      };
      if (form.output_json) body.output_json = form.output_json;
      if (form.output_pydantic) body.output_pydantic = form.output_pydantic;
      await updateTask(editTarget.id, body);
      push('Task saved', 'success');
      setEditTarget(null);
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Save failed', 'error'); }
    setBusy(false);
  }

  async function doDelete(t: Task) {
    setBusy(true);
    try {
      await removeTask(t.id);
      push(`Task deleted`, 'success');
      setConfirmDelete(null);
      setSelectedKeys(prev => prev.filter(k => String(k) !== String(t.id)));
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Delete failed', 'error'); }
    setBusy(false);
  }

  async function doDuplicate(t: Task) {
    setBusy(true);
    try {
      const body: any = {
        ...t,
        description: `${String(t.description || '').slice(0, 50)}-copy-${Date.now().toString(36).slice(-4)}`,
        id: undefined, created_at: undefined, updated_at: undefined,
      };
      delete body.id;
      await createTask(body);
      push('Task duplicated', 'success');
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Duplicate failed', 'error'); }
    setBusy(false);
  }

  async function doBulkDelete() {
    if (selectedKeys.length === 0) return;
    setBusy(true);
    let ok = 0, fail = 0;
    for (const k of selectedKeys) {
      try { await removeTask(k); ok++; } catch { fail++; }
    }
    push(`Deleted ${ok} tasks${fail ? `, ${fail} failed` : ''}`, fail ? 'warning' : 'success');
    setSelectedKeys([]);
    await refresh();
    setBusy(false);
  }

  function openEdit(t: Task) {
    setEditTarget(t);
    setForm({
      description: t.description || '',
      expected_output: (t as any).expected_output || '',
      agent_id: (t as any).agent_id ?? null,
      tools: Array.isArray((t as any).tools) ? (t as any).tools.map((x: any) => typeof x === 'string' ? x : x.name || String(x)) : [],
      context: (t as any).context || '',
      async_execution: Boolean((t as any).async_execution),
      output_json: (t as any).output_json || '',
      output_pydantic: (t as any).output_pydantic || '',
      category_id: (t as any).category_id ?? null,
    });
  }

  const catOptions = useMemo(() => [
    { value: '__all__',  label: '// all categories' },
    { value: '__none__', label: '// uncategorized' },
    ...categories.map((c: any) => ({ value: String(c.id), label: c.name })),
  ], [categories]);

  const formCatOptions = useMemo(() => [
    { value: '__none__', label: '// none' },
    ...categories.map((c: any) => ({ value: String(c.id), label: c.name })),
  ], [categories]);

  const agentOptions = useMemo(() => [
    { value: '', label: '// no agent' },
    ...agents.map((a: any) => ({ value: String(a.id), label: (a as any).role || `#${a.id}` })),
  ], [agents]);

  const crewFilterOptions = useMemo(() => {
    const names = new Set<string>();
    for (const c of crews) names.add(c.name);
    return Array.from(names).sort();
  }, [crews]);

  return (
    <Page
      title="tasks"
      subtitle="manage crew tasks · filter, sort, bulk-edit"
      status={busy ? 'busy' : 'ok'}
      statusText={busy ? 'syncing' : `${filtered.length} / ${tasks.length}`}
      actions={
        <>
          <Button label="↻ refresh" variant="ghost" onClick={refresh} />
          <Button label="+ new task" variant="primary" onClick={() => { setCreateOpen(true); setForm(defaultForm()); }} />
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
          placeholder="// search description, expected output"
          style={{ flex: 1, minWidth: 200, padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)' }}
        />
        <select
          value={catFilter}
          onChange={e => setCatFilter(e.target.value)}
          title="filter by category"
          style={{ padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)', minWidth: 180 }}
        >
          <option value="__all__">// all cats ({tasks.length})</option>
          {categories.map((c: any) => (
            <option key={c.id} value={String(c.id)}>
              {c.name} ({tasks.filter((t: any) => String(t.category_id) === String(c.id)).length})
            </option>
          ))}
          {(() => {
            const count = tasks.filter((t: any) => t.category_id == null).length;
            return count > 0 ? <option value="__none__">uncategorized ({count})</option> : null;
          })()}
        </select>
        {agents.length > 5 && (
          <select value={agentFilter} onChange={(e) => setAgentFilter(e.target.value)} style={{ padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)' }} title="filter by agent">
            <option value="">any agent</option>
            {agents.map((a: any) => <option key={a.id} value={String(a.id)}>{a.role}</option>)}
          </select>
        )}
        {crewFilterOptions.length > 5 && (
          <select value={crewFilter} onChange={(e) => setCrewFilter(e.target.value)} style={{ padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)' }} title="filter by crew">
            <option value="">any crew</option>
            {crewFilterOptions.map(n => <option key={n} value={n}>{n}</option>)}
          </select>
        )}
        <select
          value={asyncFilter}
          onChange={e => setAsyncFilter(e.target.value)}
          title="async filter"
          style={{ padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)' }}
        >
          <option value="">// any async</option>
          <option value="yes">async only</option>
          <option value="no">sync only</option>
        </select>
        <select
          value={outputFilter}
          onChange={e => setOutputFilter(e.target.value)}
          title="output format filter"
          style={{ padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)' }}
        >
          <option value="">// any output</option>
          <option value="json">JSON schema</option>
          <option value="pydantic">Pydantic</option>
          <option value="none">no output</option>
        </select>
        <select
          value={sortBy}
          onChange={e => setSortBy(e.target.value)}
          title="sort by"
          style={{ padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)' }}
        >
          <option value="description">sort: description</option>
          <option value="agent">sort: agent</option>
          <option value="tools">sort: #tools</option>
          <option value="crews">sort: #crews</option>
          <option value="async">sort: async</option>
        </select>
        {(search || catFilter !== '__all__' || agentFilter || crewFilter || asyncFilter || outputFilter) && (
          <button
            className="btn btn-sm btn-ghost"
            onClick={() => { setSearch(''); setCatFilter('__all__'); setAgentFilter(''); setCrewFilter(''); setAsyncFilter(''); setOutputFilter(''); }}
            title="clear all filters"
            style={{ padding: '4px 10px', fontSize: 11 }}
          >
            ✕ clear filters
          </button>
        )}
      </div>

      {selectedKeys.length > 0 && (
        <div style={{
          display: 'flex', alignItems: 'center', gap: 8,
          padding: '6px 10px', border: '1px solid var(--amber)',
          background: 'rgba(255,176,0,0.06)', marginBottom: 10,
        }}>
          <span style={{ fontSize: 11, color: 'var(--amber)' }}>⚡ {selectedKeys.length} selected</span>
          <div style={{ flex: 1 }} />
          <ConfirmButton label="delete all" confirmLabel={`delete ${selectedKeys.length}`} danger="danger" onConfirm={doBulkDelete} />
          <button className="btn btn-sm btn-ghost" onClick={() => setSelectedKeys([])}>✕ clear</button>
        </div>
      )}

      {filtered.length === 0 ? (
        <EmptyState
          variant={search || catFilter !== '__all__' || agentFilter || crewFilter || asyncFilter || outputFilter ? 'filter' : 'default'}
          title={search || catFilter !== '__all__' || agentFilter || crewFilter ? '// no tasks match the filter' : '// no tasks yet'}
          message={!search && catFilter === '__all__' && !agentFilter && !crewFilter ? 'Tasks are the units of work in a crew.' : undefined}
          action={(!search && catFilter === '__all__' && !agentFilter && !crewFilter) ? { label: '+ new task', onClick: () => setCreateOpen(true) } : { label: '✕ clear filters', onClick: () => { setSearch(''); setCatFilter('__all__'); setAgentFilter(''); setCrewFilter(''); setAsyncFilter(''); setOutputFilter(''); } }}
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
          caption={`${filtered.length} tasks · click row to edit · checkboxes for bulk action`}
          columns={[
            {
              key: 'description', label: 'Description', sortable: true, width: '30%',
              render: (row) => (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                    <ListChecks size={11} style={{ color: 'var(--cyan)', flexShrink: 0 }} />
                    <span style={{ color: 'var(--fg-0)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: 280 }} title={row.description}>
                      {row.description || <span style={{ color: 'var(--fg-2)' }}>—</span>}
                    </span>
                    <CopyButton value={String(row.description || '')} label="" showToast={push} title="copy description" />
                  </div>
                  {row.expected_output && (
                    <div style={{ color: 'var(--fg-2)', fontSize: 10, fontStyle: 'italic', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: 320 }} title={row.expected_output}>
                      → {row.expected_output}
                    </div>
                  )}
                </div>
              ),
            },
            {
              key: 'agent', label: 'Agent', sortable: true, width: '14%',
              render: (row) => row.agent_id ? (
                <span style={{ color: 'var(--cyan)', fontSize: 11 }}>{agentNameMap[String(row.agent_id)]}</span>
              ) : <span style={{ color: 'var(--fg-2)', fontSize: 10 }}>—</span>,
              sortFn: (a, b) => String(agentNameMap[String(a.agent_id)] || '').localeCompare(String(agentNameMap[String(b.agent_id)] || '')),
            },
            {
              key: 'category', label: 'Category', width: '10%',
              render: (row) => row.category_id ? (
                <span className="status status-info" style={{ fontSize: 9, padding: '1px 6px' }}>{catNameMap[String(row.category_id)] || `#${row.category_id}`}</span>
              ) : <span style={{ color: 'var(--fg-2)', fontSize: 10 }}>—</span>,
            },
            {
              key: 'tools', label: 'Tools', sortable: true, width: '8%', align: 'center',
              render: (row) => <span style={{ color: 'var(--amber)' }}>{row.tools?.length ?? 0}</span>,
              sortFn: (a, b) => (a.tools?.length ?? 0) - (b.tools?.length ?? 0),
            },
            {
              key: 'crews', label: 'Crews', sortable: true, width: '8%', align: 'center',
              render: (row) => {
                const cs = taskCrewMap[String(row.id)] || [];
                if (cs.length === 0) return <span style={{ color: 'var(--fg-2)', fontSize: 10 }}>—</span>;
                return <span className="status status-ok" style={{ fontSize: 9, padding: '1px 6px' }}>{cs.length}</span>;
              },
              sortFn: (a, b) => (taskCrewMap[String(a.id)]?.length ?? 0) - (taskCrewMap[String(b.id)]?.length ?? 0),
            },
            {
              key: 'async', label: 'Mode', sortable: true, width: '10%', align: 'center',
              render: (row) => Boolean(row.async_execution)
                ? <StatusPill status="running" label="ASYNC" pulse />
                : <span style={{ color: 'var(--fg-2)', fontSize: 10 }}>sync</span>,
              sortFn: (a, b) => Number(b.async_execution) - Number(a.async_execution),
            },
            {
              key: 'output', label: 'Output', width: '10%', align: 'center',
              render: (row) => {
                if (row.output_json) return <code style={{ color: 'var(--cyan)', fontSize: 9 }} title={row.output_json}>JSON</code>;
                if (row.output_pydantic) return <code style={{ color: 'var(--cyan)', fontSize: 9 }} title={row.output_pydantic}>{String(row.output_pydantic).split('.').pop()}</code>;
                return <span style={{ color: 'var(--fg-2)', fontSize: 10 }}>—</span>;
              },
            },
            {
              key: 'actions', label: 'Actions', width: '10%', align: 'right',
              render: (row) => (
                <div className="dt-actions">
                  <button className="btn btn-sm btn-ghost" onClick={(e) => { e.stopPropagation(); openEdit(row); }} title="edit">
                    <Edit3 size={11} />
                  </button>
                  <button className="btn btn-sm btn-ghost" onClick={(e) => { e.stopPropagation(); doDuplicate(row); }} title="duplicate">
                    <Copy size={11} />
                  </button>
                  <ConfirmButton label="🗑" confirmLabel="delete?" danger="danger" onConfirm={() => doDelete(row)} />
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
        title={editTarget ? 'edit task' : '+ new task'}
        size="lg"
        actions={
          <>
            <button className="btn btn-ghost" onClick={() => { setCreateOpen(false); setEditTarget(null); }}>cancel</button>
            <button className="btn btn-primary" disabled={busy || !form.description} onClick={editTarget ? doSave : doCreate}>
              <Save size={12} /> {editTarget ? 'save' : 'create'}
            </button>
          </>
        }
      >
        <TextArea
          label="description *"
          value={form.description}
          onChange={(v) => setForm({ ...form, description: v })}
          rows={2}
          placeholder="Research the latest {{topic}} developments"
          required
        />
        <TextArea
          label="expected output"
          value={form.expected_output}
          onChange={(v) => setForm({ ...form, expected_output: v })}
          rows={2}
          placeholder="A markdown report with 3 sections"
        />
        <Columns sizes={[2, 1]}>
          <Selectbox
            label="agent"
            value={form.agent_id === null ? '' : String(form.agent_id)}
            onChange={(v) => setForm({ ...form, agent_id: v === '' ? null : Number(v) })}
            options={agentOptions}
          />
          <Selectbox
            label="category"
            value={form.category_id === null ? '__none__' : String(form.category_id)}
            onChange={(v) => setForm({ ...form, category_id: v === '__none__' ? null : Number(v) })}
            options={formCatOptions}
          />
        </Columns>
        <Multiselect
          label="tools"
          values={form.tools || []}
          onChange={(vs) => setForm({ ...form, tools: vs })}
          options={[
            { value: 'SerperDevTool', label: 'SerperDevTool' },
            { value: 'ScrapeWebsiteTool', label: 'ScrapeWebsiteTool' },
            { value: 'FileReadTool', label: 'FileReadTool' },
            { value: 'DirectoryReadTool', label: 'DirectoryReadTool' },
            { value: 'CodeInterpreterTool', label: 'CodeInterpreterTool' },
            { value: 'WebRagTool', label: 'WebRagTool' },
            { value: 'TavilySearchTool', label: 'TavilySearchTool' },
          ]}
        />
        <TextArea
          label="context (allow delegation)"
          value={form.context}
          onChange={(v) => setForm({ ...form, context: v })}
          rows={2}
          placeholder="Optional context from upstream task"
        />
        <Columns sizes={[1, 1, 1]}>
          <Checkbox label="async execution" value={form.async_execution} onChange={(v) => setForm({ ...form, async_execution: v })} hint="run in parallel with other tasks" />
          <TextInput label="output JSON schema" value={form.output_json} onChange={(v) => setForm({ ...form, output_json: v })} placeholder='{"type": "object"}' />
          <TextInput label="output pydantic" value={form.output_pydantic} onChange={(v) => setForm({ ...form, output_pydantic: v })} placeholder="class name" />
        </Columns>
      </Modal>

      <ConfirmDialog
        open={confirmDelete !== null}
        onConfirm={() => confirmDelete && doDelete(confirmDelete)}
        onCancel={() => setConfirmDelete(null)}
        title="Delete task?"
        message={`Permanently delete this task? This cannot be undone.`}
      />
    </Page>
  );
}

export default function TasksPage() {
  return (
    <ProtectedPage>
      <InnerTasksPage />
    </ProtectedPage>
  );
}