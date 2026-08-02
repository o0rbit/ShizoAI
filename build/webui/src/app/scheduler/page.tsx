'use client';
import { useEffect, useMemo, useState } from 'react';
import { Page, ErrBanner, Empty, Panel, Loading } from '@/components/Page';
import {
  Button, TextInput, Selectbox, Columns, DataFrame, NumberInput,
  Modal, ConfirmDialog, useToast, ToastContainer, Expander, TextArea, Slider, Checkbox, Tabs,
  DataTable, FilterBar, StatusPill, CopyButton, ConfirmButton, EmptyState, RelativeTime, Sparkline,
} from '@/lib/ui';
import { t, useT } from '@/lib/i18n';
import {
  listScheduledJobs, createScheduledJob, updateScheduledJob, deleteScheduledJob,
  triggerScheduledJob, listCrews, type ScheduledJob, type Crew,
} from '@/lib/api';
import { Plus, Trash2, Save, Play, Clock, Calendar, History } from 'lucide-react';
import { ProtectedPage } from "@/components/ProtectedPage";

interface ScheduleForm {
  name: string;
  crew_id: number | null;
  cron: string;
  interval_value: number;
  interval_unit: 'minutes' | 'hours' | 'days';
  inputs: string;
  enabled: boolean;
}

function defaultForm(): ScheduleForm {
  return {
    name: '',
    crew_id: null,
    cron: '',
    interval_value: 60,
    interval_unit: 'minutes',
    inputs: '{}',
    enabled: true,
  };
}

const CRON_PRESETS = [
  { label: 'every minute',     value: '* * * * *' },
  { label: 'every 5 minutes',  value: '*/5 * * * *' },
  { label: 'every 15 minutes', value: '*/15 * * * *' },
  { label: 'every 30 minutes', value: '*/30 * * * *' },
  { label: 'every hour',       value: '0 * * * *' },
  { label: 'every 6 hours',    value: '0 */6 * * *' },
  { label: 'every day at 00:00', value: '0 0 * * *' },
  { label: 'every monday 00:00', value: '0 0 * * 1' },
];

function InnerSchedulerPage() {
  const [schedules, setSchedules] = useState<ScheduledJob[]>([]);
  const [history, setHistory] = useState<any[]>([]);
  const [crews, setCrews] = useState<Crew[]>([]);
  const [editTarget, setEditTarget] = useState<ScheduledJob | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState<ScheduledJob | null>(null);
  const [historyTarget, setHistoryTarget] = useState<ScheduledJob | null>(null);
  const [form, setForm] = useState<ScheduleForm>(defaultForm());
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [selectedSchedules, setSelectedSchedules] = useState<(string | number)[]>([]);
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  async function refresh() {
    setBusy(true); setErr(null);
    try {
      const [s, c] = await Promise.all([
        listScheduledJobs().catch(() => []),
        listCrews().catch(() => []),
      ]);
      setSchedules(s || []);
      setCrews(c || []);
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }

  async function loadHistory(s: ScheduledJob) {
    setHistoryTarget(s);
    setHistory([]);
    try {
      const r = await fetch(`/api/schedules/${s.id}/history`, { credentials: 'include' });
      if (r.ok) setHistory(await r.json());
    } catch {}
  }

  useEffect(() => { refresh(); const i = setInterval(refresh, 15000); return () => clearInterval(i); }, []);

  async function doCreate() {
    setBusy(true);
    try {
      const body: any = {
        name: form.name,
        crew_id: form.crew_id,
        cron: form.cron || null,
        interval_value: form.interval_value,
        interval_unit: form.interval_unit,
        inputs: JSON.parse(form.inputs || '{}'),
        enabled: form.enabled,
      };
      await createScheduledJob(body);
      push('Schedule created', 'success');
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
        crew_id: form.crew_id,
        cron: form.cron || null,
        interval_value: form.interval_value,
        interval_unit: form.interval_unit,
        inputs: JSON.parse(form.inputs || '{}'),
        enabled: form.enabled,
      };
      await updateScheduledJob(editTarget.id, body);
      push('Schedule saved', 'success');
      setEditTarget(null);
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Save failed', 'error'); }
    setBusy(false);
  }

  async function doDelete() {
    if (!confirmDelete) return;
    setBusy(true);
    try {
      await deleteScheduledJob(confirmDelete.id);
      push('Schedule deleted', 'success');
      setConfirmDelete(null);
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Delete failed', 'error'); }
    setBusy(false);
  }

  async function doToggle(s: ScheduledJob) {
    setBusy(true);
    try {
      await updateScheduledJob(s.id, { enabled: !s.enabled } as any);
      push(s.enabled ? 'disabled' : 'enabled', 'success');
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Toggle failed', 'error'); }
    setBusy(false);
  }

  async function doTrigger(s: ScheduledJob) {
    setBusy(true);
    try {
      await triggerScheduledJob(s.id);
      push(`Triggered ${s.name}`, 'success');
      await loadHistory(s);
    } catch (e: any) { setErr(String(e?.message || e)); push('Trigger failed', 'error'); }
    setBusy(false);
  }

  function openEdit(s: ScheduledJob) {
    setEditTarget(s);
    setForm({
      name: s.name || '',
      crew_id: s.crew_id ?? null,
      cron: s.cron || '',
      interval_value: Number((s as any).interval_value ?? 60),
      interval_unit: ((s as any).interval_unit as any) || 'minutes',
      inputs: JSON.stringify((s as any).inputs || {}, null, 2),
      enabled: Boolean(s.enabled),
    });
  }

  const crewOptions = useMemo(() => [
    { value: '', label: '// select crew' },
    ...crews.map(c => ({ value: String(c.id), label: c.name })),
  ], [crews]);

  const unitOptions = [
    { value: 'minutes', label: 'minutes' },
    { value: 'hours',   label: 'hours' },
    { value: 'days',    label: 'days' },
  ];

  const cronOptions = useMemo(() => [
    { value: '', label: '// custom cron' },
    ...CRON_PRESETS.map(p => ({ value: p.value, label: p.label })),
  ], []);

  return (
    <Page
      title="scheduler"
      subtitle="cron + interval-based crew scheduling"
      status={busy ? 'busy' : 'ok'}
      statusText={busy ? 'syncing' : `${schedules.length} schedules`}
      actions={
        <>
          <Button label="+ new schedule" variant="primary" onClick={() => { setCreateOpen(true); setForm(defaultForm()); }}>
            <Plus size={12} /> new
          </Button>
          <Button label="↻ refresh" variant="ghost" onClick={refresh} />
        </>
      }
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      {schedules.length === 0 ? (
        <EmptyState
          title="// no schedules — create one to start"
          action={{ label: '+ new schedule', onClick: () => { setCreateOpen(true); setForm(defaultForm()); } }}
        />
      ) : (
        <DataTable<any>
          rows={schedules}
          rowKey={(r) => String(r.id)}
          maxHeight={680}
          pageSize={25}
          compact
          selectable
          selectedKeys={selectedSchedules}
          onSelectionChange={setSelectedSchedules}
          caption={`${schedules.length} schedules · click row to edit · checkboxes for bulk action`}
          columns={[
            {
              key: 'name', label: 'Name', sortable: true, width: '16%',
              render: (s) => (
                <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  <Calendar size={11} style={{ color: 'var(--cyan)' }} />
                  <span style={{ color: 'var(--fg-0)' }}>{s.name}</span>
                  <CopyButton value={s.name} label="" showToast={push} title="copy name" />
                </div>
              ),
            },
            {
              key: 'crew', label: 'Crew', width: '14%',
              render: (s) => (
                <span style={{ color: 'var(--amber)', fontSize: 11 }}>{crews.find((c: any) => c.id === s.crew_id)?.name || `crew #${s.crew_id}`}</span>
              ),
            },
            {
              key: 'schedule', label: 'Schedule', width: '18%',
              render: (s) => s.cron ? (
                <code style={{ color: 'var(--cyan)', fontSize: 10 }}><Clock size={9} /> {s.cron}</code>
              ) : (
                <span style={{ color: 'var(--amber)', fontSize: 10 }}>every {s.interval_value} {s.interval_unit}</span>
              ),
            },
            {
              key: 'enabled', label: 'Status', sortable: true, width: '10%',
              render: (s) => <StatusPill status={s.enabled ? 'enabled' : 'disabled'} />,
              sortFn: (a, b) => Number(b.enabled) - Number(a.enabled),
            },
            {
              key: 'actions', label: 'Actions', width: '32%', align: 'right',
              render: (s) => (
                <div className="dt-actions">
                  <button className="btn btn-sm btn-ghost" onClick={(e) => { e.stopPropagation(); doToggle(s); }} title={s.enabled ? 'disable' : 'enable'}>
                    {s.enabled ? '⏸' : '▶'}
                  </button>
                  <button className="btn btn-sm btn-primary" onClick={(e) => { e.stopPropagation(); doTrigger(s); }} title="run now">
                    <Play size={10} /> run
                  </button>
                  <button className="btn btn-sm btn-ghost" onClick={(e) => { e.stopPropagation(); loadHistory(s); }} title="history">
                    <History size={10} />
                  </button>
                  <button className="btn btn-sm btn-ghost" onClick={(e) => { e.stopPropagation(); openEdit(s); }} title="edit">edit</button>
                  <ConfirmButton label="🗑" confirmLabel="delete?" danger="danger" onConfirm={() => { setConfirmDelete(s); doDelete(); }} />
                </div>
              ),
            },
          ]}
          onRowClick={(row) => openEdit(row)}
        />
      )}

      {selectedSchedules.length > 0 && (
        <div style={{
          display: 'flex', alignItems: 'center', gap: 8,
          padding: '6px 10px', border: '1px solid var(--amber)',
          background: 'rgba(255,176,0,0.06)', marginBottom: 10, marginTop: 8,
        }}>
          <span style={{ fontSize: 11, color: 'var(--amber)' }}>⚡ {selectedSchedules.length} selected</span>
          <div style={{ flex: 1 }} />
          <button className="btn btn-sm btn-ghost" onClick={() => setSelectedSchedules([])}>✕ clear</button>
        </div>
      )}

      {/* ── Create / Edit dialog ── */}
      <Modal
        open={createOpen || (editTarget !== null && !confirmDelete)}
        onClose={() => { setCreateOpen(false); setEditTarget(null); }}
        title={editTarget ? `edit: ${editTarget.name}` : '+ new schedule'}
        size="md"
        actions={
          <>
            <button className="btn btn-ghost" onClick={() => { setCreateOpen(false); setEditTarget(null); }}>cancel</button>
            <button className="btn btn-primary" disabled={busy || !form.name || !form.crew_id} onClick={editTarget ? doSave : doCreate}>
              <Save size={12} /> {editTarget ? 'save' : 'create'}
            </button>
          </>
        }
      >
        <TextInput
          label="name *"
          value={form.name}
          onChange={(v) => setForm({ ...form, name: v })}
          placeholder="daily-research-job"
          required
        />
        <Selectbox
          label="crew *"
          value={form.crew_id === null ? '' : String(form.crew_id)}
          onChange={(v) => setForm({ ...form, crew_id: v === '' ? null : Number(v) })}
          options={crewOptions}
        />
        <div className="hint" style={{ marginTop: 8, marginBottom: 4 }}>// schedule type</div>
        <Tabs
          tabs={['cron', 'interval']}
          active={form.cron ? 0 : 1}
          onChange={(i) => setForm({ ...form, cron: i === 0 ? '0 * * * *' : '' })}
        >
          <div>
            <Selectbox
              label="cron preset"
              value={form.cron}
              onChange={(v) => setForm({ ...form, cron: v })}
              options={cronOptions}
            />
            <TextInput
              label="cron expression"
              value={form.cron}
              onChange={(v) => setForm({ ...form, cron: v })}
              placeholder="*/15 * * * *"
              hint="5 fields: minute hour day-of-month month day-of-week"
            />
          </div>
          <div>
            <Columns sizes={[1, 1]}>
              <NumberInput
                label="interval"
                value={form.interval_value}
                onChange={(v) => setForm({ ...form, interval_value: v })}
                min={1}
                hint="every N units"
              />
              <Selectbox
                label="unit"
                value={form.interval_unit}
                onChange={(v) => setForm({ ...form, interval_unit: v as any })}
                options={unitOptions}
              />
            </Columns>
          </div>
        </Tabs>
        <Expander title="// inputs (JSON)" defaultOpen={false}>
          <TextArea
            value={form.inputs}
            onChange={(v) => setForm({ ...form, inputs: v })}
            rows={4}
            placeholder='{"topic": "AI trends", "depth": 3}'
          />
        </Expander>
        <div style={{ marginTop: 8 }}>
          <label style={{ display: 'flex', alignItems: 'center', gap: 6, cursor: 'pointer' }}>
            <input
              type="checkbox"
              checked={form.enabled}
              onChange={(e) => setForm({ ...form, enabled: e.target.checked })}
            />
            <span>enabled (will run on schedule)</span>
          </label>
        </div>
      </Modal>

      {/* History dialog */}
      <Modal
        open={historyTarget !== null}
        onClose={() => setHistoryTarget(null)}
        title={`history: ${historyTarget?.name ?? ''}`}
        size="md"
        actions={
          <button className="btn btn-primary" onClick={() => setHistoryTarget(null)}>close</button>
        }
      >
        {history.length === 0 ? (
          <Empty>// no history yet — trigger this schedule to generate runs</Empty>
        ) : (
          <DataFrame
            rows={history.map((h: any) => ({
              ID: h.id,
              Started: h.started_at ? new Date(h.started_at).toLocaleString() : '—',
              Finished: h.finished_at ? new Date(h.finished_at).toLocaleString() : '—',
              Status: h.status,
              Duration: h.finished_at && h.started_at
                ? `${Math.round((new Date(h.finished_at).getTime() - new Date(h.started_at).getTime()) / 1000)}s`
                : '—',
            }))}
            columns={['ID', 'Started', 'Finished', 'Status', 'Duration']}
          />
        )}
      </Modal>

      {/* Confirm delete */}
      <ConfirmDialog
        open={confirmDelete !== null}
        onConfirm={doDelete}
        onCancel={() => setConfirmDelete(null)}
        title="Delete schedule?"
        message={`Permanently delete '${confirmDelete?.name ?? ''}'? This cannot be undone.`}
      />
    </Page>
  );
}

export default function SchedulerPage() {
  return (
    <ProtectedPage>
      <InnerSchedulerPage />
    </ProtectedPage>
  );
}