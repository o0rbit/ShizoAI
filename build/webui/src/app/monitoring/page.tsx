'use client';
import { useEffect, useMemo, useState, useRef } from 'react';
import { Page, ErrBanner, Empty, Panel, Loading } from '@/components/Page';
import {
  Button, Columns, DataFrame, useToast, ToastContainer, Tabs,
  Sparkline, DataTable, FilterBar, StatusPill, RelativeTime,
} from '@/lib/ui';
import { t, useT } from '@/lib/i18n';
import {
  getMonitoringStatus, getPrometheusMetrics, listKickoffs, listCrews,
  listAgents, listTasks, type MonitoringStatus,
} from '@/lib/api';
import { ProtectedPage } from "@/components/ProtectedPage";

const TIMEFRAMES = [
  { id: '5m',  label: '5m',  points: 5,    interval: 60_000 },
  { id: '1h',  label: '1h',  points: 60,   interval: 60_000 },
  { id: '6h',  label: '6h',  points: 36,   interval: 600_000 },
  { id: '24h', label: '24h', points: 48,   interval: 1_800_000 },
  { id: '7d',  label: '7d',  points: 42,   interval: 14_400_000 },
  { id: '30d', label: '30d', points: 60,   interval: 43_200_000 },
];

// History point: { ts, requests, errors, latency_ms }
type MetricPoint = { ts: number; requests: number; errors: number; latency: number };

function InnerMonitoringPage() {
  const [status, setStatus] = useState<MonitoringStatus | null>(null);
  const [prom, setProm] = useState<string>('');
  const [kickoffs, setKickoffs] = useState<any[]>([]);
  const [crews, setCrews] = useState<any[]>([]);
  const [agents, setAgents] = useState<any[]>([]);
  const [tasks, setTasks] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [timeframe, setTimeframe] = useState<string>('1h');
  const [history, setHistory] = useState<MetricPoint[]>([]);
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  async function refresh() {
    setBusy(true); setErr(null);
    try {
      const [s, p, k, c, a, t] = await Promise.all([
        getMonitoringStatus().catch(() => null),
        getPrometheusMetrics().catch(() => ''),
        listKickoffs().catch(() => []),
        listCrews().catch(() => []),
        listAgents().catch(() => []),
        listTasks().catch(() => []),
      ]);
      setStatus(s);
      setProm(p);
      // Defensive dedupe (2026-07-30): if the backend ever returns the same
      // kickoff_id twice (e.g. zombie running + a new completed row for the
      // same id), keep only the most-recent. Without this, the kickoff
      // distribution table shows BOTH counts for the same logical run.
      const dedupById = (rows: any[]) => {
        const seen = new Map<number, any>();
        for (const r of rows || []) {
          const existing = seen.get(r?.id);
          // Keep the entry with a finished_at OR the newest created_at.
          if (!existing ||
              (r?.finished_at && !existing?.finished_at) ||
              (r?.status === 'completed' && existing?.status !== 'completed') ||
              (r?.updated_at && r.updated_at > (existing?.updated_at ?? 0))) {
            seen.set(r?.id, r);
          }
        }
        return Array.from(seen.values());
      };
      setKickoffs(dedupById(k));
      setCrews(c || []);
      setAgents(a || []);
      setTasks(t || []);
      // Append to history
      setHistory(prev => {
        const next: MetricPoint = {
          ts: Date.now(),
          requests: s?.requests_total ?? prev[prev.length - 1]?.requests ?? 0,
          errors: s?.errors_total ?? prev[prev.length - 1]?.errors ?? 0,
          latency: s?.avg_latency_ms ?? prev[prev.length - 1]?.latency ?? 0,
        };
        return [...prev, next].slice(-100);
      });
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }
  useEffect(() => { refresh(); const i = setInterval(refresh, 10000); return () => clearInterval(i); }, []);

  // Filter history by timeframe
  const tf = TIMEFRAMES.find(t => t.id === timeframe) || TIMEFRAMES[1];
  const cutoff = Date.now() - (tf.points * tf.interval);
  const filteredHistory = useMemo(() => history.filter(p => p.ts >= cutoff), [history, cutoff]);

  const requestSeries = filteredHistory.map(p => p.requests);
  const errorSeries = filteredHistory.map(p => p.errors);
  const latencySeries = filteredHistory.map(p => p.latency);

  const kickoffMetrics = useMemo(() => {
    // Only 'running' counts as running; 'pending' is its own column
    // (was previously lumped together → reported as duplicate when the same
    // kickoff had both running and pending rows in the history).
    const total = kickoffs.length;
    const running = kickoffs.filter((k: any) => k.status === 'running').length;
    const pending = kickoffs.filter((k: any) => k.status === 'pending').length;
    const completed = kickoffs.filter((k: any) => k.status === 'completed').length;
    const failed = kickoffs.filter((k: any) => k.status === 'failed').length;
    const cancelled = kickoffs.filter((k: any) => k.status === 'cancelled').length;
    return { total, running, pending, completed, failed, cancelled };
  }, [kickoffs]);

  function exportCSV() {
    const rows = [['timestamp', 'requests', 'errors', 'latency_ms']];
    filteredHistory.forEach(p => rows.push([new Date(p.ts).toISOString(), String(p.requests), String(p.errors), String(p.latency)]));
    const csv = rows.map(r => r.join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `monitoring-${timeframe}-${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    push(`Exported ${rows.length - 1} metric rows`, 'success');
  }

  return (
    <Page
      title="monitoring"
      subtitle="system health + live metrics"
      status={busy ? 'busy' : 'ok'}
      statusText={busy ? 'syncing' : `live · ${timeframe} · ${filteredHistory.length} points`}
      actions={
        <>
          <Button label="↻ refresh" onClick={refresh} loading={busy} />
          <Button label="⬇ export CSV" variant="ghost" onClick={exportCSV} />
        </>
      }
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      <FilterBar
        chips={TIMEFRAMES.map(t => ({
          key: `tf-${t.id}`,
          label: t.label,
          value: timeframe === t.id ? true : null,
          color: 'var(--cyan)',
        }))}
        onChipToggle={(chip) => setTimeframe(chip.key.replace('tf-', ''))}
        onClearAll={() => setTimeframe('1h')}
        resultCount={filteredHistory.length}
        totalCount={history.length}
      />

      <Columns sizes={[1, 1, 1, 1]}>
        <div className="panel" style={{ padding: 10 }}>
          <div className="panel-head">// uptime</div>
          <div style={{ fontSize: 22, fontWeight: 700, color: 'var(--green)' }}>
            {status?.uptime_sec ? formatUptime(status.uptime_sec) : '—'}
          </div>
          {requestSeries.length > 1 && <Sparkline values={requestSeries} width={120} height={20} color="var(--cyan)" />}
        </div>
        <div className="panel" style={{ padding: 10 }}>
          <div className="panel-head">// requests</div>
          <div style={{ fontSize: 22, fontWeight: 700, color: 'var(--cyan)' }}>
            {(status?.requests_total ?? 0).toLocaleString()}
          </div>
          {requestSeries.length > 1 && <Sparkline values={requestSeries} width={120} height={20} color="var(--cyan)" />}
        </div>
        <div className="panel" style={{ padding: 10 }}>
          <div className="panel-head">// errors</div>
          <div style={{ fontSize: 22, fontWeight: 700, color: status?.errors_total ? 'var(--red)' : 'var(--green)' }}>
            {(status?.errors_total ?? 0).toLocaleString()}
          </div>
          {errorSeries.length > 1 && <Sparkline values={errorSeries} width={120} height={20} color="var(--red)" />}
        </div>
        <div className="panel" style={{ padding: 10 }}>
          <div className="panel-head">// avg latency</div>
          <div style={{ fontSize: 22, fontWeight: 700, color: 'var(--amber)' }}>
            {status?.avg_latency_ms ? `${Math.round(status.avg_latency_ms)}ms` : '—'}
          </div>
          {latencySeries.length > 1 && <Sparkline values={latencySeries} width={120} height={20} color="var(--amber)" />}
        </div>
      </Columns>

      <Columns sizes={[1, 1, 1, 1]}>
        <div className="panel" style={{ padding: 10 }}>
          <div className="panel-head">// crews</div>
          <div style={{ fontSize: 22, fontWeight: 700, color: 'var(--amber)' }}>{crews.length}</div>
        </div>
        <div className="panel" style={{ padding: 10 }}>
          <div className="panel-head">// agents</div>
          <div style={{ fontSize: 22, fontWeight: 700, color: 'var(--cyan)' }}>{agents.length}</div>
        </div>
        <div className="panel" style={{ padding: 10 }}>
          <div className="panel-head">// tasks</div>
          <div style={{ fontSize: 22, fontWeight: 700, color: 'var(--green)' }}>{tasks.length}</div>
        </div>
        <div className="panel" style={{ padding: 10 }}>
          <div className="panel-head">// running</div>
          <div style={{ fontSize: 22, fontWeight: 700, color: 'var(--amber)' }}>{kickoffMetrics.running}</div>
        </div>
      </Columns>

      <Panel title={`// metric trends (${timeframe} window)`}>
        <Columns sizes={[1, 1, 1]}>
          <div>
            <div className="hint">// requests (running total)</div>
            <Sparkline values={requestSeries} width={240} height={60} color="var(--cyan)" />
            <div className="hint">latest: {requestSeries[requestSeries.length - 1] ?? '—'}</div>
          </div>
          <div>
            <div className="hint">// errors</div>
            <Sparkline values={errorSeries} width={240} height={60} color="var(--red)" />
            <div className="hint">latest: {errorSeries[errorSeries.length - 1] ?? '—'}</div>
          </div>
          <div>
            <div className="hint">// latency (ms)</div>
            <Sparkline values={latencySeries} width={240} height={60} color="var(--amber)" />
            <div className="hint">latest: {latencySeries[latencySeries.length - 1] ?? '—'}</div>
          </div>
        </Columns>
      </Panel>

      <Panel title="// kickoff status distribution">
        <DataTable
          rows={[
            { id: 'pending',   label: 'pending',   value: kickoffs.filter((k: any) => k.status === 'pending').length,  color: 'var(--fg-2)' },
            { id: 'running',   label: 'running',   value: kickoffMetrics.running,                                       color: 'var(--amber)' },
            { id: 'completed', label: 'completed', value: kickoffMetrics.completed,                                     color: 'var(--green)' },
            { id: 'failed',    label: 'failed',    value: kickoffMetrics.failed,                                        color: 'var(--red)' },
            { id: 'cancelled', label: 'cancelled', value: kickoffs.filter((k: any) => k.status === 'cancelled').length, color: 'var(--fg-1)' },
          ]}
          columns={[
            { key: 'label', label: 'Status', render: (r: any) => <StatusPill status={r.id} label={r.label} /> },
            { key: 'value', label: 'Count', align: 'right', render: (r: any) => <span style={{ color: r.color, fontWeight: 600, fontSize: 16 }}>{r.value}</span> },
            { key: 'bar', label: 'Distribution', render: (r: any) => (
              <div style={{ height: 14, background: 'var(--bg-0)', border: '1px solid var(--border)' }}>
                <div style={{ width: `${kickoffMetrics.total ? (r.value / kickoffMetrics.total * 100) : 0}%`, height: '100%', background: r.color, transition: 'width 200ms ease' }} />
              </div>
            ) },
          ]}
        />
      </Panel>

      <Panel title={`// recent kickoffs (${kickoffs.length} total)`}>
        {kickoffs.length === 0 ? <Empty>// no kickoffs yet</Empty> : (
          <DataTable
            rows={kickoffs.slice(0, 30).map((k: any) => ({
              id: k.id,
              crew: crews.find(c => c.id === k.crew_id)?.name || `crew ${k.crew_id}`,
              status: k.status,
              started: k.started_at,
              finished: k.finished_at,
            }))}
            compact
            pageSize={10}
            columns={[
              { key: 'id', label: 'ID', width: '8%', render: (r: any) => <code style={{ fontSize: 10 }}>{r.id}</code> },
              { key: 'crew', label: 'Crew', render: (r: any) => <span style={{ color: 'var(--amber)' }}>{r.crew}</span> },
              { key: 'status', label: 'Status', render: (r: any) => <StatusPill status={r.status} pulse={r.status === 'running'} /> },
              { key: 'started', label: 'Started', render: (r: any) => <RelativeTime iso={r.started} /> },
              { key: 'finished', label: 'Finished', render: (r: any) => <RelativeTime iso={r.finished} /> },
            ]}
          />
        )}
      </Panel>

      <Panel title="// prometheus metrics (raw)">
        {prom ? (
          <pre style={{
            whiteSpace: 'pre', color: 'var(--green)', background: 'var(--bg-0)',
            border: '1px solid var(--border)', padding: 10, maxHeight: 300, overflow: 'auto',
            fontFamily: 'var(--font-mono)', fontSize: 10,
          }}>
            {prom}
          </pre>
        ) : (
          <Empty>// prometheus metrics not available</Empty>
        )}
      </Panel>
    </Page>
  );
}

function formatUptime(sec: number): string {
  if (sec < 60) return `${Math.round(sec)}s`;
  if (sec < 3600) return `${Math.round(sec / 60)}m`;
  if (sec < 86400) return `${Math.round(sec / 3600)}h ${Math.round((sec % 3600) / 60)}m`;
  return `${Math.round(sec / 86400)}d ${Math.round((sec % 86400) / 3600)}h`;
}

export default function MonitoringPage() {
  return (
    <ProtectedPage>
      <InnerMonitoringPage />
    </ProtectedPage>
  );
}