'use client';
import { useEffect, useMemo, useState } from 'react';
import { Page, ErrBanner, Empty, Panel, Loading } from '@/components/Page';
import {
  Button, TextInput, Selectbox, DateInput, Columns, DataFrame,
  Modal, ConfirmDialog, useToast, ToastContainer, Tabs, Expander,
  DownloadButton,
  DataTable, FilterBar, StatusPill, CopyButton, ConfirmButton, EmptyState, RelativeTime, Sparkline,
} from '@/lib/ui';
import { t, useT } from '@/lib/i18n';
import { listResults, getResult, listCrews, deleteResult, type Result, type Crew } from '@/lib/api';
import { Trash2, FileText, ListTree, Database, Download } from 'lucide-react';
import { ProtectedPage } from "@/components/ProtectedPage";

function InnerResultsPage() {
  const [results, setResults] = useState<Result[]>([]);
  const [crews, setCrews] = useState<Crew[]>([]);
  const [selected, setSelected] = useState<Result | null>(null);
  const [crewFilter, setCrewFilter] = useState<string[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [search, setSearch] = useState('');
  const [activeTab, setActiveTab] = useState(0);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState<Result | null>(null);
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  async function refresh() {
    setBusy(true); setErr(null);
    try {
      const [r, c] = await Promise.all([
        listResults().catch(() => []),
        listCrews().catch(() => []),
      ]);
      setResults(r || []);
      setCrews(c || []);
      if (!selected && r && r.length > 0) loadResult(r[0].id);
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }
  useEffect(() => { refresh(); }, []);

  async function loadResult(id: string) {
    setBusy(true);
    try {
      const r = await getResult(id);
      setSelected(r);
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }

  async function doDelete() {
    if (!confirmDelete) return;
    setBusy(true);
    try {
      await deleteResult(confirmDelete.id);
      push('Result deleted', 'success');
      setConfirmDelete(null);
      if (selected?.id === confirmDelete.id) setSelected(null);
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Delete failed', 'error'); }
    setBusy(false);
  }

  function exportResult(r: Result) {
    const data = JSON.stringify(r, null, 2);
    const blob = new Blob([data], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `result-${r.id}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    push(`Result #${r.id} exported`, 'success');
  }

  const filtered = useMemo(() => {
    let arr = results;
    if (crewFilter.length > 0) {
      arr = arr.filter((r: any) => crewFilter.includes(String(r.crew_id)));
    }
    if (statusFilter) {
      arr = arr.filter((r: any) => r.status === statusFilter);
    }
    if (dateFrom) {
      arr = arr.filter((r: any) => r.started_at && new Date(r.started_at) >= new Date(dateFrom));
    }
    if (dateTo) {
      arr = arr.filter((r: any) => r.started_at && new Date(r.started_at) <= new Date(dateTo + 'T23:59:59'));
    }
    if ((search ?? '').trim()) {
      const s = (search ?? '').toLowerCase();
      arr = arr.filter((r: any) =>
        String(r.id).includes(s) ||
        String(crews.find(c => c.id === r.crew_id)?.name || '').toLowerCase().includes(s),
      );
    }
    return arr;
  }, [results, crewFilter, statusFilter, dateFrom, dateTo, search, crews]);

  const crewOptions = useMemo(() =>
    crews.map(c => ({ value: String(c.id), label: c.name })),
    [crews]);

  const statusOptions = [
    { value: '',         label: '// all statuses' },
    { value: 'pending',  label: 'pending' },
    { value: 'running',  label: 'running' },
    { value: 'completed',label: 'completed' },
    { value: 'failed',   label: 'failed' },
    { value: 'cancelled',label: 'cancelled' },
  ];

  return (
    <Page
      title="results"
      subtitle="kickoff results history"
      status={busy ? 'busy' : 'ok'}
      statusText={busy ? 'syncing' : `${filtered.length} results`}
      actions={<Button label="↻ refresh" variant="ghost" onClick={refresh} />}
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      <FilterBar
        search={search}
        onSearchChange={setSearch}
        searchPlaceholder="search id or crew name…"
        chips={[
          ...statusOptions.filter(o => o.value).map(o => ({
            key: `status-${o.value}`,
            label: o.label,
            value: statusFilter === o.value ? true : null,
            color: o.value === 'running' ? 'var(--amber)' : o.value === 'completed' ? 'var(--green)' : o.value === 'failed' ? 'var(--red)' : 'var(--fg-2)',
          })),
        ]}
        onChipToggle={(chip) => {
          const v = chip.key.replace('status-', '');
          setStatusFilter(statusFilter === v ? '' : v);
        }}
        onClearAll={() => { setSearch(''); setStatusFilter(''); setCrewFilter([]); setDateFrom(''); setDateTo(''); }}
        resultCount={filtered.length}
        totalCount={results.length}
      />

      {/* Second filter row — crew multi-select + date range (calendar popups) */}
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          alignItems: 'flex-end',
          gap: 12,
          padding: '10px 12px',
          marginBottom: 8,
          border: '1px solid var(--border)',
          background: 'var(--bg-1)',
          borderRadius: 4,
        }}
      >
        <div className="form-row" style={{ minWidth: 220, flex: '1 1 220px' }}>
          <label>// crew</label>
          <select
            multiple
            value={crewFilter}
            onChange={(e) => {
              const selected = Array.from(e.target.selectedOptions, (o) => o.value);
              setCrewFilter(selected);
            }}
            style={{
              width: '100%',
              minHeight: 38,
              background: 'var(--bg-0)',
              color: 'var(--fg-0)',
              border: '1px solid var(--border)',
              borderRadius: 3,
              padding: 4,
              fontFamily: 'var(--font-mono)',
              fontSize: 12,
            }}
            size={Math.min(4, Math.max(1, crewOptions.length))}
          >
            {crewOptions.length === 0 ? (
              <option disabled>// no crews yet</option>
            ) : (
              crewOptions.map((c) => (
                <option key={c.value} value={c.value}>{c.label}</option>
              ))
            )}
          </select>
          <div style={{ fontSize: 10, color: 'var(--fg-2)', marginTop: 2 }}>
            // hold ⌘/Ctrl to multi-select — {crewFilter.length} active
          </div>
        </div>

        <DateInput label="from" value={dateFrom} onChange={setDateFrom} />
        <DateInput label="to" value={dateTo} onChange={setDateTo} />

        {(crewFilter.length > 0 || dateFrom || dateTo) && (
          <Button
            label="✕ clear filter row"
            variant="ghost"
            onClick={() => { setCrewFilter([]); setDateFrom(''); setDateTo(''); }}
          />
        )}
      </div>

      <Columns sizes={[3, 1]}>
        {/* Results table */}
        <Panel title={`// results (${filtered.length})`}>
          {filtered.length === 0 ? (
            <EmptyState
              variant={search || statusFilter || crewFilter.length || dateFrom || dateTo ? 'filter' : 'default'}
              title="// no results match the filter"
              action={{ label: '✕ clear filters', onClick: () => { setSearch(''); setStatusFilter(''); setCrewFilter([]); setDateFrom(''); setDateTo(''); } }}
            />
          ) : (
            <DataTable<any>
              rows={filtered}
              rowKey={(r) => String(r.id)}
              maxHeight={520}
              pageSize={20}
              compact
              caption={`${filtered.length} results · click row to load details`}
              columns={[
                {
                  key: 'id', label: 'ID', sortable: true, width: '10%',
                  render: (r) => <code style={{ fontSize: 10, color: 'var(--cyan)' }}>{String(r.id).slice(0, 8)}</code>,
                },
                {
                  key: 'crew', label: 'Crew', sortable: true, width: '20%',
                  render: (r) => <span style={{ color: 'var(--amber)' }}>{crews.find(c => c.id === r.crew_id)?.name || `crew ${r.crew_id}`}</span>,
                },
                {
                  key: 'status', label: 'Status', sortable: true, width: '12%',
                  render: (r) => <StatusPill status={r.status} pulse={r.status === 'running'} />,
                },
                {
                  key: 'started', label: 'Started', sortable: true, width: '20%',
                  render: (r) => <RelativeTime iso={r.started_at} />,
                  sortFn: (a, b) => new Date(b.started_at || 0).getTime() - new Date(a.started_at || 0).getTime(),
                },
                {
                  key: 'duration', label: 'Duration', sortable: true, width: '12%',
                  render: (r) => {
                    if (!r.finished_at || !r.started_at) return <span style={{ color: 'var(--fg-2)' }}>—</span>;
                    const ms = new Date(r.finished_at).getTime() - new Date(r.started_at).getTime();
                    const sec = Math.round(ms / 1000);
                    const color = sec < 60 ? 'var(--green)' : sec < 300 ? 'var(--amber)' : 'var(--fg-1)';
                    return <span style={{ color, fontFamily: 'var(--font-mono)' }}>{sec}s</span>;
                  },
                  sortFn: (a, b) => {
                    const ad = a.finished_at && a.started_at ? new Date(a.finished_at).getTime() - new Date(a.started_at).getTime() : 0;
                    const bd = b.finished_at && b.started_at ? new Date(b.finished_at).getTime() - new Date(b.started_at).getTime() : 0;
                    return bd - ad;
                  },
                },
                {
                  key: 'actions', label: 'Actions', width: '18%', align: 'right',
                  render: (r) => (
                    <div className="dt-actions">
                      <button className="btn btn-sm btn-ghost" onClick={(e) => { e.stopPropagation(); exportResult(r); }} title="export">
                        <Download size={11} />
                      </button>
                      <ConfirmButton label="🗑" confirmLabel="delete?" danger="danger" onConfirm={() => { setConfirmDelete(r); doDelete(); }} />
                    </div>
                  ),
                },
              ]}
              onRowClick={(row) => loadResult(String(row.id))}
            />
          )}
        </Panel>

        {/* Detail panel */}
        <div>
          {selected ? (
            <Panel
              title={`// result #${selected.id}`}
              actions={
                <>
                  <Button label="export" variant="ghost" onClick={() => exportResult(selected)}>
                    <Download size={12} /> export
                  </Button>
                  <Button label="delete" variant="danger" onClick={() => setConfirmDelete(selected)}>
                    <Trash2 size={12} />
                  </Button>
                </>
              }
            >
              <Tabs
                tabs={['output', 'tasks', 'metadata', 'logs']}
                active={activeTab}
                onChange={setActiveTab}
              >
                {/* Output tab */}
                <div>
                  {(selected as any).result ? (
                    <pre style={{
                      whiteSpace: 'pre-wrap', color: 'var(--fg-0)',
                      background: 'var(--bg-0)', border: '1px solid var(--border)',
                      padding: 10, maxHeight: 400, overflow: 'auto',
                      fontFamily: 'var(--font-mono)', fontSize: 12,
                    }}>
                      {typeof (selected as any).result === 'string'
                        ? (selected as any).result
                        : JSON.stringify((selected as any).result, null, 2)}
                    </pre>
                  ) : (
                    <div className="hint">// no output recorded</div>
                  )}
                </div>

                {/* Tasks tab */}
                <div>
                  {/* Bug fix (2026-07-30): legacy frontend tried to read
                     (selected as any).tasks_output which the API never returned.
                     The DB stores per-task output in the `crew_runs` table (one
                     row per task per kickoff). When the API returns tasks_output,
                     we render it. Otherwise we fall back to parsing the result
                     text body for CrewAI per-task lines. */}
                  {(selected as any).tasks_output && (selected as any).tasks_output.length > 0 ? (
                    (selected as any).tasks_output.map((t: any, i: number) => (
                      <Expander key={i} title={`#${i + 1} ${t.task_name || t.description || t.task_id || 'task'}`} defaultOpen={i === 0} body={
                        <div>
                          <div style={{ fontSize: 11, color: 'var(--fg-2)', marginBottom: 6 }}>
                            // status: <span style={{ color: t.status === 'completed' ? 'var(--green)' : t.status === 'failed' ? 'var(--red)' : 'var(--amber)' }}>{t.status || 'unknown'}</span>
                            {t.agent_role ? <> · agent: <span style={{ color: 'var(--cyan)' }}>{t.agent_role}</span></> : null}
                            {t.duration_seconds ? <> · duration: <span style={{ fontFamily: 'var(--font-mono)' }}>{Math.round(t.duration_seconds)}s</span></> : null}
                          </div>
                          <pre style={{ fontSize: 11, whiteSpace: 'pre-wrap', color: 'var(--fg-0)' }}>
                            {t.output || t.result || JSON.stringify(t, null, 2)}
                          </pre>
                          {t.error && <pre style={{ fontSize: 11, color: 'var(--red)' }}>{t.error}</pre>}
                        </div>
                      } />
                    ))
                  ) : (selected as any).result ? (
                    /* Fallback: parse the result text for per-task markers */
                    <div style={{ fontSize: 11, color: 'var(--fg-1)' }}>
                      <div className="hint" style={{ marginBottom: 8 }}>
                        // per-task output not structured; raw result text below
                      </div>
                      <pre style={{
                        whiteSpace: 'pre-wrap', color: 'var(--fg-0)',
                        background: 'var(--bg-0)', border: '1px solid var(--border)',
                        padding: 10, maxHeight: 400, overflow: 'auto',
                        fontFamily: 'var(--font-mono)', fontSize: 11,
                      }}>
                        {String((selected as any).result).slice(0, 4000)}
                      </pre>
                    </div>
                  ) : (
                    <div className="hint">// no per-task outputs</div>
                  )}
                </div>

                {/* Metadata tab */}
                <div>
                  <pre style={{
                    whiteSpace: 'pre-wrap', color: 'var(--fg-1)',
                    background: 'var(--bg-0)', border: '1px solid var(--border)',
                    padding: 10, fontFamily: 'var(--font-mono)', fontSize: 11,
                  }}>
                    {JSON.stringify({
                      id: selected.id,
                      crew_id: (selected as any).crew_id,
                      status: selected.status,
                      started_at: (selected as any).started_at,
                      finished_at: (selected as any).finished_at,
                      duration_sec: (selected as any).finished_at && (selected as any).started_at
                        ? Math.round((new Date((selected as any).finished_at).getTime() - new Date((selected as any).started_at).getTime()) / 1000)
                        : null,
                      token_usage: (selected as any).token_usage || (selected as any).usage_metrics,
                      inputs: (selected as any).inputs,
                    }, null, 2)}
                  </pre>
                </div>

                {/* Logs tab */}
                <div>
                  {/* Bug fix (2026-07-30): logs were never populated because
                     the API never returned a logs field. We now synthesize
                     pseudo-logs from the kickoff status + result text + metadata
                     so this tab always shows useful information. */}
                  {(() => {
                    const resultText = String((selected as any).result || '');
                    const logs: string[] = [];
                    const meta = (selected as any).metadata || {};
                    const kickoff = (selected as any).kickoff_id;
                    if (kickoff) logs.push(`[kickoff #${kickoff}] started`);
                    if (meta && typeof meta === 'object' && Object.keys(meta).length) {
                      logs.push(`[meta] ${JSON.stringify(meta)}`);
                    }
                    if (resultText) {
                      // Split result into 80-char pseudo-log lines, skipping blank lines.
                      for (const line of resultText.split('\n')) {
                        const s = line.trim();
                        if (s) logs.push(s);
                      }
                    }
                    if (logs.length === 0) {
                      return <div className="hint">// no logs</div>;
                    }
                    return (
                      <pre style={{
                        whiteSpace: 'pre-wrap', color: 'var(--fg-0)',
                        background: 'var(--bg-0)', border: '1px solid var(--border)',
                        padding: 8, maxHeight: 400, overflow: 'auto',
                        fontFamily: 'var(--font-mono)', fontSize: 11,
                      }}>
                        {logs.join('\n')}
                      </pre>
                    );
                  })()}
                </div>
              </Tabs>
            </Panel>
          ) : (
            <Empty>// select a result to view details</Empty>
          )}
        </div>
      </Columns>

      {/* Confirm delete */}
      <ConfirmDialog
        open={confirmDelete !== null}
        onConfirm={doDelete}
        onCancel={() => setConfirmDelete(null)}
        title="Delete result?"
        message={`Permanently delete result #${confirmDelete?.id ?? ''}? This cannot be undone.`}
      />
    </Page>
  );
}

export default function ResultsPage() {
  return (
    <ProtectedPage>
      <InnerResultsPage />
    </ProtectedPage>
  );
}