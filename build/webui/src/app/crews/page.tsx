'use client';
import { useEffect, useMemo, useState } from 'react';
import { Page, ErrBanner, Empty, Panel, Loading } from '@/components/Page';
import {
  Button, TextInput, TextArea, Selectbox, Multiselect, NumberInput,
  Columns, DataFrame, Expander, Form, Checkbox, Slider,
  Modal, ConfirmDialog, useToast, ToastContainer, DownloadButton,
  DataTable, FilterBar, StatusPill, CopyButton, ConfirmButton, EmptyState,
} from '@/lib/ui';
import { t, useT } from '@/lib/i18n';
import {
  getAuthStatus, listCrews, createCrew, updateCrew, removeCrew, listCategories,
  createCategory, listAgents, listTasks, listLLMProviders,
  runKickoff, type Crew, type Agent, type Task, type LLMProvider,
} from '@/lib/api';
import { Trash2, Copy, Play, Save, Plus, ChevronUp, ChevronDown, AlertTriangle, Check, Edit3 } from 'lucide-react';
import { ProtectedPage } from "@/components/ProtectedPage";

interface CrewForm {
  name: string;
  description: string;
  category_id: number | null;
  agent_ids: number[];
  task_ids: number[];
  process: 'sequential' | 'hierarchical';
  manager_llm: string;
  manager_agent_id: number | null;
  inputs: Record<string, string>;
  memory: boolean;
  cache: boolean;
  planning: boolean;
  verbose: boolean;
  max_rpm: number;
  temperature: number;
}

function defaultForm(): CrewForm {
  return {
    name: '',
    description: '',
    category_id: null,
    agent_ids: [],
    task_ids: [],
    process: 'sequential',
    manager_llm: '',
    manager_agent_id: null,
    inputs: {},
    memory: false,
    cache: false,
    planning: false,
    verbose: false,
    max_rpm: 0,
    temperature: 0.7,
  };
}

function InnerCrewsPage() {
  const [crews, setCrews] = useState<Crew[]>([]);
  const [authed, setAuthed] = useState<boolean | null>(null);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [categories, setCategories] = useState<any[]>([]);
  const [llmProviders, setLLMProviders] = useState<LLMProvider[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [categoryFilter, setCategoryFilter] = useState<string>('__all__');
  const [search, setSearch] = useState('');
  const [editTarget, setEditTarget] = useState<Crew | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState<Crew | null>(null);
  const [runTarget, setRunTarget] = useState<Crew | null>(null);
  const [runInputs, setRunInputs] = useState<Record<string, string>>({});
  const [runBusy, setRunBusy] = useState(false);
  const [runResult, setRunResult] = useState<any>(null);
  const [form, setForm] = useState<CrewForm>(defaultForm());
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  async function refresh() {
    setBusy(true);
    setErr(null);
    try {
      const [c, a, t, cats, llm] = await Promise.all([
        listCrews(),
        listAgents().catch((e: any) => { if (e?.status === 401) throw e; return []; }),
        listTasks().catch((e: any) => { if (e?.status === 401) throw e; return []; }),
        listCategories().catch(() => []),
        listLLMProviders().catch(() => []),
      ]);
      setCrews(c || []);
      setAgents(a || []);
      setTasks(t || []);
      setCategories(cats || []);
      setLLMProviders(llm || []);
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }
  useEffect(() => { refresh(); }, []);

  const filteredCrews = useMemo(() => {
    let cs = crews;
    if (categoryFilter === '__all__') {
      // no-op
    } else if (categoryFilter === '__none__') {
      cs = cs.filter((c: any) => c.category_id == null);
    } else {
      cs = cs.filter((c: any) => String(c.category_id) === String(categoryFilter));
    }
    if (search.trim()) {
      const s = search.toLowerCase();
      cs = cs.filter((c: any) =>
        String(c.name || '').toLowerCase().includes(s) ||
        String(c.description || '').toLowerCase().includes(s),
      );
    }
    return cs;
  }, [crews, categoryFilter, search]);

  const isValid = (f: CrewForm, c: Crew | null): { ok: boolean; warnings: string[] } => {
    const warnings: string[] = [];
    if (!f.name.trim()) warnings.push('Name is required');
    if (!c && f.agent_ids.length === 0) warnings.push('No agents assigned');
    if (!c && f.task_ids.length === 0) warnings.push('No tasks assigned');
    if (f.process === 'hierarchical' && !f.manager_llm && !f.manager_agent_id)
      warnings.push('Hierarchical process needs a manager LLM or agent');
    if (f.max_rpm < 0) warnings.push('Max RPM must be >= 0');
    return { ok: warnings.length === 0, warnings };
  };

  // ── CRUD ──
  async function doCreate() {
    setBusy(true);
    try {
      const body: any = { name: form.name, description: form.description };
      if (form.category_id) body.category_id = form.category_id;
      if (form.agent_ids.length) body.agent_ids = form.agent_ids;
      if (form.task_ids.length) body.task_ids = form.task_ids;
      body.process = form.process;
      if (form.manager_llm) body.manager_llm = form.manager_llm;
      if (form.manager_agent_id) body.manager_agent_id = form.manager_agent_id;
      body.memory = form.memory; body.cache = form.cache;
      body.planning = form.planning; body.verbose = form.verbose;
      body.max_rpm = form.max_rpm; body.temperature = form.temperature;
      const r = await createCrew(body);
      push(`Crew '${r.name}' created`, 'success');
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
        name: form.name,
        description: form.description,
        category_id: form.category_id,
        agent_ids: form.agent_ids,
        task_ids: form.task_ids,
        process: form.process,
        manager_llm: form.manager_llm,
        manager_agent_id: form.manager_agent_id,
        memory: form.memory,
        cache: form.cache,
        planning: form.planning,
        verbose: form.verbose,
        max_rpm: form.max_rpm,
        temperature: form.temperature,
      };
      await updateCrew(editTarget.id, body);
      push('Crew saved', 'success');
      setEditTarget(null);
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Save failed', 'error'); }
    setBusy(false);
  }

  async function doDelete() {
    if (!confirmDelete) return;
    setBusy(true);
    try {
      await removeCrew(confirmDelete.id);
      push(`Crew '${confirmDelete.name}' deleted`, 'success');
      setConfirmDelete(null);
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Delete failed', 'error'); }
    setBusy(false);
  }

  async function doDuplicate() {
    if (!editTarget) return;
    setBusy(true);
    try {
      const c = await createCrew({ name: `${editTarget.name}-copy` } as any);
      push(`Duplicated as '${c.name}'`, 'success');
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Duplicate failed', 'error'); }
    setBusy(false);
  }

  // ── Run ──
  async function doRun() {
    if (!runTarget) return;
    setRunBusy(true);
    setRunResult(null);
    try {
      const r = await runKickoff(runTarget.id, runInputs);
      push(`Kickoff #${r.id} started`, 'success');
      // Poll for status (simple, not SSE)
      const poll = setInterval(async () => {
        try {
          const res = await fetch(`/api/kickoffs/${r.id}`, { credentials: 'include' });
          if (!res.ok) { clearInterval(poll); setRunBusy(false); return; }
          const s = await res.json();
          if (['completed', 'failed', 'cancelled'].includes(s.status)) {
            clearInterval(poll);
            setRunResult(s);
            setRunBusy(false);
          }
        } catch { clearInterval(poll); setRunBusy(false); }
      }, 2000);
    } catch (e: any) {
      setErr(String(e?.message || e));
      push('Run failed', 'error');
      setRunBusy(false);
    }
  }

  // ── Form helpers ──
  function openEdit(c: Crew) {
    setEditTarget(c);
    setForm({
      name: c.name || '',
      description: c.description || '',
      category_id: c.category_id ?? null,
      agent_ids: (c as any).agent_ids ?? (c as any).agents?.map((a: any) => a.id) ?? [],
      task_ids: (c as any).task_ids ?? (c as any).tasks?.map((t: any) => t.id) ?? [],
      process: ((c as any).process as any) ?? 'sequential',
      manager_llm: (c as any).manager_llm ?? '',
      manager_agent_id: (c as any).manager_agent_id ?? null,
      inputs: {},
      memory: Boolean((c as any).memory),
      cache: Boolean((c as any).cache),
      planning: Boolean((c as any).planning),
      verbose: Boolean((c as any).verbose),
      max_rpm: Number((c as any).max_rpm ?? 0),
      temperature: Number((c as any).temperature ?? 0.7),
    });
  }

  function openRun(c: Crew) {
    setRunTarget(c);
    setRunInputs({});
    setRunResult(null);
  }

  // Detect placeholders from selected agents + tasks (extract {{var}} tokens)
  const placeholders = useMemo(() => {
    const set = new Set<string>();
    const re = /\{\{([a-zA-Z_][a-zA-Z0-9_]*)\}\}/g;
    const collect = (text: string) => {
      const m = text.matchAll(re);
      for (const x of m) set.add(x[1]);
    };
    for (const id of form.agent_ids) {
      const a = agents.find((x) => x.id === id) as any;
      if (a) {
        collect(a.role || ''); collect(a.goal || ''); collect(a.backstory || '');
      }
    }
    for (const id of form.task_ids) {
      const t = tasks.find((x) => x.id === id) as any;
      if (t) { collect(t.description || ''); collect(t.expected_output || ''); }
    }
    return Array.from(set);
  }, [form.agent_ids, form.task_ids, agents, tasks]);

  // Run placeholders from selected crew (full JSON scan)
  const runPlaceholders = useMemo(() => {
    const set = new Set<string>();
    const re = /\{\{([a-zA-Z_][a-zA-Z0-9_]*)\}\}/g;
    if (runTarget) {
      const text = JSON.stringify(runTarget);
      const m = text.matchAll(re);
      for (const x of m) set.add(x[1]);
    }
    return Array.from(set);
  }, [runTarget]);

  const formValid = isValid(form, editTarget);
  const catOptions = useMemo(() => [
    { value: '__none__', label: '// uncategorized' },
    ...categories.map((c: any) => ({ value: String(c.id), label: c.name })),
  ], [categories]);

  const filterCatOptions = useMemo(() => [
    { value: '__all__', label: '// all categories' },
    { value: '__none__', label: '// uncategorized' },
    ...categories.map((c: any) => ({ value: String(c.id), label: c.name })),
  ], [categories]);

  const agentOptions = agents.map((a: any) => ({ value: String(a.id), label: a.role || `agent #${a.id}` }));
  const taskOptions = tasks.map((t: any) => ({ value: String(t.id), label: (t.description || `task #${t.id}`).slice(0, 60) }));
  const llmOptions = [
    { value: '', label: '// default' },
    ...llmProviders.map((l: any) => ({ value: l.name || l.model || String(l.id), label: l.name || l.model || `LLM #${l.id}` })),
  ];

  return (
    <Page
      title="crews"
      subtitle="manage crew orchestration"
      status={busy ? 'busy' : 'ok'}
      statusText={busy ? 'syncing' : `${filteredCrews.length} crews`}
      actions={
        <>
          <Button label="+ new crew" variant="primary" onClick={() => { setCreateOpen(true); setForm(defaultForm()); }} />
          <Button label="↻ refresh" variant="ghost" onClick={refresh} />
        </>
      }
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      {/* Filters — knowledge-style: search input + category <select> dropdown (Phase 14) */}
      <div style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
          <input
            type="text"
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="// search crew name or description"
            style={{ flex: 1, padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)' }}
          />
          <select
            value={categoryFilter}
            onChange={e => setCategoryFilter(e.target.value)}
            title="filter by category"
            style={{ padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)', minWidth: 180 }}
          >
            <option value="__all__">// all crews ({crews.length})</option>
            {categories.map((c: any) => (
              <option key={c.id} value={String(c.id)}>
                {c.name} ({crews.filter((cr: any) => String(cr.category_id) === String(c.id)).length})
              </option>
            ))}
            {/* uncategorized bucket (rows with NULL category_id) */}
            {(() => {
              const count = crews.filter((cr: any) => cr.category_id == null).length;
              return count > 0 ? <option value="__none__">uncategorized ({count})</option> : null;
            })()}
          </select>
        </div>

      {/* Crew list — DataTable */}
      {filteredCrews.length === 0 ? (
        <EmptyState
          variant={search || categoryFilter !== '__all__' ? 'filter' : 'default'}
          title={search || categoryFilter !== '__all__' ? '// no crews match the filter' : '// no crews yet'}
          message={!search && categoryFilter === '__all__' ? 'Create your first crew to orchestrate agents + tasks.' : undefined}
          action={(!search && categoryFilter === '__all__') ? { label: '+ new crew', onClick: () => { setCreateOpen(true); setForm(defaultForm()); } } : { label: '✕ clear filters', onClick: () => { setSearch(''); setCategoryFilter('__all__'); } }}
        />
      ) : (
        <DataTable<any>
          rows={filteredCrews}
          rowKey={(r) => String(r.id)}
          maxHeight={680}
          pageSize={20}
          compact
          caption={`${filteredCrews.length} crews · click row to edit · ▶ to run inline`}
          columns={[
            {
              key: 'name', label: 'Name', sortable: true, width: '20%',
              render: (c) => (
                <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  <span style={{ color: 'var(--amber)', fontWeight: 600 }}>{c.name}</span>
                  <CopyButton value={c.name} label="" showToast={push} title="copy name" />
                </div>
              ),
              sortFn: (a, b) => String(a.name || '').localeCompare(String(b.name || '')),
            },
            {
              key: 'description', label: 'Description', sortable: true, width: '24%',
              render: (c) => (
                <span style={{ color: 'var(--fg-1)', fontSize: 11, display: 'block', maxWidth: 320, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={c.description}>
                  {c.description || <span style={{ color: 'var(--fg-2)' }}>—</span>}
                </span>
              ),
            },
            {
              key: 'category', label: 'Category', width: '10%',
              render: (c) => c.category_id ? (
                <span className="status status-info" style={{ fontSize: 9, padding: '1px 6px' }}>{categories.find((x: any) => x.id === c.category_id)?.name || `#${c.category_id}`}</span>
              ) : <span style={{ color: 'var(--fg-2)', fontSize: 10 }}>—</span>,
            },
            {
              key: 'agents', label: 'Agents', sortable: true, width: '8%', align: 'center',
              render: (c) => {
                const n = (c.agent_ids?.length ?? c.agents?.length ?? 0);
                return <span style={{ color: 'var(--amber)', fontSize: 13, fontWeight: 600 }}>{n}</span>;
              },
              sortFn: (a, b) => (a.agent_ids?.length ?? a.agents?.length ?? 0) - (b.agent_ids?.length ?? b.agents?.length ?? 0),
            },
            {
              key: 'tasks', label: 'Tasks', sortable: true, width: '8%', align: 'center',
              render: (c) => {
                const n = (c.task_ids?.length ?? c.tasks?.length ?? 0);
                return <span style={{ color: 'var(--cyan)', fontSize: 13, fontWeight: 600 }}>{n}</span>;
              },
              sortFn: (a, b) => (a.task_ids?.length ?? a.tasks?.length ?? 0) - (b.task_ids?.length ?? b.tasks?.length ?? 0),
            },
            {
              key: 'process', label: 'Process', width: '12%',
              render: (c) => (
                <StatusPill status={c.process === 'hierarchical' ? 'review' : 'todo'} label={c.process || 'sequential'} />
              ),
            },
            {
              key: 'actions', label: 'Actions', width: '18%', align: 'right',
              render: (c) => (
                <div className="dt-actions">
                  <button className="btn btn-sm btn-primary" onClick={(e) => { e.stopPropagation(); openRun(c); }} title="run kickoff" style={{ padding: '0 8px' }}>
                    <Play size={11} /> run
                  </button>
                  <button className="btn btn-sm btn-ghost" onClick={(e) => { e.stopPropagation(); openEdit(c); }} title="edit">
                    <Edit3 size={11} />
                  </button>
                  <ConfirmButton label="🗑" confirmLabel="delete?" danger="danger" onConfirm={() => { setConfirmDelete(c); doDelete(); }} />
                </div>
              ),
            },
          ]}
          onRowClick={(row) => openEdit(row)}
        />
      )}

      {/* ── Create dialog ── */}
      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="+ new crew"
        size="lg"
        actions={
          <>
            <button className="btn btn-ghost" onClick={() => setCreateOpen(false)}>cancel</button>
            <button className="btn btn-primary" disabled={busy || !formValid.ok} onClick={doCreate}>
              <Save size={12} /> create
            </button>
          </>
        }
      >
        <CrewEditorFields
          form={form} setForm={setForm} agents={agents} tasks={tasks}
          llmProviders={llmProviders} categories={categories}
          agentOptions={agentOptions} taskOptions={taskOptions}
          llmOptions={llmOptions} catOptions={catOptions}
          placeholders={placeholders}
        />
        {!formValid.ok && (
          <div className="err-banner" style={{ marginTop: 8 }}>
            <AlertTriangle size={12} /> {formValid.warnings.join(' · ')}
          </div>
        )}
      </Modal>

      {/* ── Edit dialog ── */}
      <Modal
        open={editTarget !== null && !confirmDelete}
        onClose={() => setEditTarget(null)}
        title={`edit: ${editTarget?.name ?? ''}`}
        size="lg"
        actions={
          <>
            <button className="btn btn-ghost" onClick={() => setEditTarget(null)}>cancel</button>
            <button className="btn btn-danger" onClick={() => editTarget && setConfirmDelete(editTarget)}>
              <Trash2 size={12} /> delete
            </button>
            <button className="btn btn-primary" disabled={busy || !formValid.ok} onClick={doSave}>
              <Save size={12} /> save
            </button>
          </>
        }
      >
        <CrewEditorFields
          form={form} setForm={setForm} agents={agents} tasks={tasks}
          llmProviders={llmProviders} categories={categories}
          agentOptions={agentOptions} taskOptions={taskOptions}
          llmOptions={llmOptions} catOptions={catOptions}
          placeholders={placeholders}
        />
        {!formValid.ok && (
          <div className="err-banner" style={{ marginTop: 8 }}>
            <AlertTriangle size={12} /> {formValid.warnings.join(' · ')}
          </div>
        )}
      </Modal>

      {/* ── Confirm delete ── */}
      <ConfirmDialog
        open={confirmDelete !== null}
        onConfirm={doDelete}
        onCancel={() => setConfirmDelete(null)}
        title="Delete crew?"
        message={`Permanently delete '${confirmDelete?.name ?? ''}'? This cannot be undone.`}
      />

      {/* ── Run dialog ── */}
      <Modal
        open={runTarget !== null && !runResult}
        onClose={() => { setRunTarget(null); setRunResult(null); }}
        title={`▶ run: ${runTarget?.name ?? ''}`}
        size="md"
        actions={
          <>
            <button className="btn btn-ghost" onClick={() => { setRunTarget(null); setRunResult(null); }}>cancel</button>
            <button className="btn btn-primary" disabled={runBusy} onClick={doRun}>
              <Play size={12} /> start kickoff
            </button>
          </>
        }
      >
        <div className="hint">// inputs (placeholders detected from agent + task config)</div>
        {runPlaceholders.length === 0 ? (
          <div className="hint">// no placeholders — kickoff will run with empty inputs</div>
        ) : (
          runPlaceholders.map(p => (
            <TextInput
              key={p} label={p}
              value={runInputs[p] || ''}
              onChange={(v) => setRunInputs({ ...runInputs, [p]: v })}
              disabled={runBusy}
            />
          ))
        )}
        {runBusy && <Spinner text="running..." />}
      </Modal>

      {/* ── Run result ── */}
      <Modal
        open={runResult !== null}
        onClose={() => { setRunTarget(null); setRunResult(null); }}
        title={`✓ ${runResult?.status || 'done'}: ${runTarget?.name ?? ''}`}
        size="lg"
        actions={
          <button className="btn btn-primary" onClick={() => { setRunTarget(null); setRunResult(null); }}>close</button>
        }
      >
        {runResult && (
          <div>
            <div className="hint">
              status: <span style={{ color: runResult.status === 'completed' ? 'var(--green)' : 'var(--red)' }}>
                {runResult.status}
              </span>
              {runResult.started_at && <> · started: {runResult.started_at}</>}
              {runResult.finished_at && <> · finished: {runResult.finished_at}</>}
            </div>
            <Panel title="// output">
              <pre style={{ whiteSpace: 'pre-wrap', color: 'var(--fg-0)', maxHeight: 400, overflow: 'auto' }}>
                {typeof runResult.result === 'string'
                  ? runResult.result
                  : JSON.stringify(runResult.result, null, 2)}
              </pre>
            </Panel>
          </div>
        )}
      </Modal>
    </Page>
  );
}

// ── Crew editor fields component (used in create + edit modals) ──
function CrewEditorFields({
  form, setForm, agents, tasks, llmProviders, categories,
  agentOptions, taskOptions, llmOptions, catOptions, placeholders,
}: any) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <Columns sizes={[1, 1]}>
        <TextInput
          label="name *"
          value={form.name}
          onChange={(v) => setForm({ ...form, name: v })}
          placeholder="my-research-crew"
          required
        />
        <Selectbox
          label="category"
          value={form.category_id === null ? '__none__' : String(form.category_id)}
          onChange={(v) => setForm({ ...form, category_id: v === '__none__' ? null : Number(v) })}
          options={catOptions}
        />
      </Columns>

      <TextArea
        label="description"
        value={form.description}
        onChange={(v) => setForm({ ...form, description: v })}
        rows={2}
        placeholder="What does this crew do?"
      />

      <Expander title="// agents" defaultOpen>
        <Multiselect
          label="assigned agents"
          values={form.agent_ids.map(String)}
          onChange={(vs) => setForm({ ...form, agent_ids: vs.map(Number) })}
          options={agentOptions}
        />
      </Expander>

      <Expander title="// tasks" defaultOpen>
        <Multiselect
          label="assigned tasks"
          values={form.task_ids.map(String)}
          onChange={(vs) => setForm({ ...form, task_ids: vs.map(Number) })}
          options={taskOptions}
        />
      </Expander>

      <Columns sizes={[1, 1]}>
        <Selectbox
          label="process"
          value={form.process}
          onChange={(v) => setForm({ ...form, process: v as any })}
          options={[
            { value: 'sequential',    label: 'sequential' },
            { value: 'hierarchical',  label: 'hierarchical' },
          ]}
        />
        <Selectbox
          label="manager LLM"
          value={form.manager_llm}
          onChange={(v) => setForm({ ...form, manager_llm: v })}
          options={llmOptions}
          disabled={form.process !== 'hierarchical'}
          hint={form.process !== 'hierarchical' ? 'only for hierarchical' : undefined}
        />
      </Columns>

      <Columns sizes={[1, 1]}>
        <Slider
          label="temperature"
          value={Math.round(form.temperature * 100)}
          onChange={(v) => setForm({ ...form, temperature: v / 100 })}
          min={0} max={200}
          hint="0 = deterministic, 2 = creative"
        />
        <NumberInput
          label="max RPM"
          value={form.max_rpm}
          onChange={(v) => setForm({ ...form, max_rpm: v })}
          min={0}
          hint="rate-limit (0 = unlimited)"
        />
      </Columns>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr 1fr', gap: 8 }}>
        <Checkbox label="memory"   value={form.memory}   onChange={(v) => setForm({ ...form, memory: v })} />
        <Checkbox label="cache"    value={form.cache}    onChange={(v) => setForm({ ...form, cache: v })} />
        <Checkbox label="planning" value={form.planning} onChange={(v) => setForm({ ...form, planning: v })} />
        <Checkbox label="verbose"   value={form.verbose}   onChange={(v) => setForm({ ...form, verbose: v })} />
      </div>

      {placeholders.length > 0 && (
        <Expander title={`// detected placeholders (${placeholders.length})`}>
          <div className="hint">
            These {'{{...}}'} tokens were found in the selected agent + task config:
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
            {placeholders.map((p: string) => (
              <span key={p} className="status status-info">{p}</span>
            ))}
          </div>
        </Expander>
      )}
    </div>
  );
}

// Local Spinner component (was imported from ui.tsx but ensuring availability)
function Spinner({ text }: { text?: string }) {
  return <div className="loading">{text ?? 'loading...'}</div>;
}

export default function CrewsPage() {
  return (
    <ProtectedPage>
      <InnerCrewsPage />
    </ProtectedPage>
  );
}