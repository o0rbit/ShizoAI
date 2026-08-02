'use client';
import { useEffect, useMemo, useRef, useState } from 'react';
import { Page, ErrBanner, Empty, Panel, Loading } from '@/components/Page';
import {
  Button, TextInput, TextArea, Selectbox, Columns, DataFrame,
  Modal, ConfirmDialog, useToast, ToastContainer, Expander,
  Tabs,
} from '@/lib/ui';
import { t, useT } from '@/lib/i18n';
import {
  listCrews, runKickoff, getKickoffStatus, listKickoffs, stopKickoff,
  getUsageSummary, subscribeKickoffEvents, type Crew, type Kickoff,
} from '@/lib/api';
import { Play, Square, RefreshCw, Activity, FileText, Terminal } from 'lucide-react';
import { ProtectedPage } from "@/components/ProtectedPage";

interface RunState {
  id: string | number | null;
  status: 'idle' | 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';
  logs: { ts: number; level: string; msg: string }[];
  result: any | null;
  events: any[];
}

function InnerKickoffPage() {
  const [crews, setCrews] = useState<Crew[]>([]);
  const [kickoffs, setKickoffs] = useState<Kickoff[]>([]);
  const [selectedCrew, setSelectedCrew] = useState<string>('');
  const [inputs, setInputs] = useState<Record<string, string>>({});
  const [usage, setUsage] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [run, setRun] = useState<RunState>({
    id: null, status: 'idle', logs: [], result: null, events: [],
  });
  const [activeTab, setActiveTab] = useState(0);
  const pollRef = useRef<any>(null);
  const eventSourceRef = useRef<EventSource | null>(null);
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  async function refresh() {
    setBusy(true); setErr(null);
    try {
      const [c, k, u] = await Promise.all([
        listCrews(),
        listKickoffs().catch(() => []),
        getUsageSummary().catch(() => null),
      ]);
      setCrews(c || []);
      setKickoffs(k || []);
      setUsage(u);
      if (!selectedCrew && c && c.length > 0) setSelectedCrew(String(c[0].id));
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }
  useEffect(() => { refresh(); }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
      if (eventSourceRef.current) eventSourceRef.current.close();
    };
  }, []);

  const crew = crews.find(c => String(c.id) === selectedCrew);
  const placeholders = useMemo(() => extractPlaceholders(crew), [crew]);

  function extractPlaceholders(c: Crew | undefined): string[] {
    if (!c) return [];
    const text = JSON.stringify(c);
    const matches = text.matchAll(/\{\{([a-zA-Z_][a-zA-Z0-9_]*)\}\}/g);
    const set = new Set<string>();
    for (const m of matches) set.add(m[1]);
    return Array.from(set);
  }

  function appendLog(level: string, msg: string) {
    setRun(prev => ({
      ...prev,
      logs: [...prev.logs, { ts: Date.now(), level, msg }].slice(-500),
    }));
  }

  async function doRun() {
    if (!selectedCrew) return;
    setBusy(true);
    setRun({ id: null, status: 'running', logs: [], result: null, events: [] });
    appendLog('info', `> starting kickoff for crew ${selectedCrew}`);
    try {
      const r = await runKickoff(Number(selectedCrew), inputs);
      setRun(prev => ({ ...prev, id: r.id, status: 'pending' }));
      appendLog('info', `> kickoff #${r.id} started`);
      push(`Kickoff #${r.id} started`, 'success');
      setActiveTab(0); // switch to console tab

      // Try SSE first, fall back to polling
      try {
        const es = subscribeKickoffEvents(
          String(r.id),
          (evt) => {
            appendLog(evt.type, typeof evt.data === 'string' ? evt.data : JSON.stringify(evt.data));
            if (evt.type === 'status' || (evt.type === 'message' && typeof evt.data === 'object' && evt.data?.status)) {
              const s = typeof evt.data === 'object' ? evt.data?.status : evt.data;
              setRun(prev => ({ ...prev, status: s }));
              if (['completed', 'failed', 'cancelled'].includes(s)) {
                es.close();
                finalizeRun(r.id);
              }
            }
            if (evt.type === 'done') {
              es.close();
              finalizeRun(r.id);
            }
          },
          () => {
            // SSE error — fall back to polling
            es.close();
            pollKickoff(r.id);
          },
        );
        eventSourceRef.current = es;
      } catch {
        // SSE not available — use polling
        pollKickoff(r.id);
      }
    } catch (e: any) {
      setErr(String(e?.message || e));
      push('Run failed', 'error');
      appendLog('error', String(e?.message || e));
      setRun(prev => ({ ...prev, status: 'failed' }));
    }
    setBusy(false);
  }

  function pollKickoff(id: string | number) {
    if (pollRef.current) clearInterval(pollRef.current);
    pollRef.current = setInterval(async () => {
      try {
        const s: any = await getKickoffStatus(String(id));
        appendLog('status', `> status: ${s.status}`);
        setRun(prev => ({ ...prev, status: s.status }));
        if (['completed', 'failed', 'cancelled'].includes(s.status)) {
          clearInterval(pollRef.current!);
          pollRef.current = null;
          finalizeRun(id);
        }
      } catch (e: any) {
        appendLog('error', `> poll error: ${String(e?.message || e)}`);
        clearInterval(pollRef.current!);
        pollRef.current = null;
      }
    }, 2000);
  }

  async function finalizeRun(id: string | number) {
    try {
      const s: any = await getKickoffStatus(String(id));
      setRun(prev => ({ ...prev, status: s.status, result: s }));
      appendLog('info', `> kickoff #${id} ${s.status}`);
      push(`Kickoff ${s.status}`, s.status === 'completed' ? 'success' : s.status === 'failed' ? 'error' : 'info');
      await refresh();
    } catch (e: any) {
      appendLog('error', `> finalize error: ${String(e?.message || e)}`);
    }
  }

  async function doStop() {
    if (!run.id) return;
    setBusy(true);
    try {
      await stopKickoff(String(run.id));
      push('Stop signal sent', 'info');
      appendLog('warn', '> stop signal sent');
    } catch (e: any) {
      setErr(String(e?.message || e));
    }
    setBusy(false);
  }

  const isRunning = run.status === 'running' || run.status === 'pending';
  const tokenUsage = run.result?.token_usage || run.result?.usage_metrics || usage;

  return (
    <Page
      title={t('page.kickoff')}
      subtitle="run a crew"
      status={isRunning ? 'busy' : 'ok'}
      statusText={isRunning ? run.status : 'idle'}
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      {/* Top: crew selector + placeholder inputs */}
      <Columns sizes={[1, 1]}>
        <Panel title="// crew">
          <Selectbox
            label={t('common.search', 'select crew')}
            value={selectedCrew}
            onChange={setSelectedCrew}
            options={crews.map(c => ({ value: String(c.id), label: c.name }))}
            disabled={isRunning}
          />
          {crew && (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 8, marginTop: 8 }}>
              <div>
                <div className="hint">// agents</div>
                <div style={{ color: 'var(--amber)', fontSize: 18, fontWeight: 700 }}>
                  {(crew as any).agents?.length ?? (crew as any).agent_ids?.length ?? 0}
                </div>
              </div>
              <div>
                <div className="hint">// tasks</div>
                <div style={{ color: 'var(--cyan)', fontSize: 18, fontWeight: 700 }}>
                  {(crew as any).tasks?.length ?? (crew as any).task_ids?.length ?? 0}
                </div>
              </div>
              <div>
                <div className="hint">// process</div>
                <div style={{ color: 'var(--green)' }}>{(crew as any).process || 'sequential'}</div>
              </div>
            </div>
          )}
        </Panel>

        <Panel
          title="// placeholders"
          actions={
            isRunning ? (
              <Button label={`⏹ ${t('common.stop')}`} variant="danger" onClick={doStop} loading={busy} />
            ) : (
              <Button label={`▶ ${t('action.run')}`} variant="primary" onClick={doRun} loading={busy} />
            )
          }
        >
          {placeholders.length === 0 ? (
            <p className="hint">// no placeholders — kickoff will use defaults</p>
          ) : (
            placeholders.map(p => (
              <TextInput
                key={p} label={p}
                value={inputs[p] || ''}
                onChange={(v) => setInputs({ ...inputs, [p]: v })}
                disabled={isRunning}
              />
            ))
          )}
        </Panel>
      </Columns>

      {/* Token usage summary (if available) */}
      {tokenUsage && (
        <Panel title="// token usage (live)">
          <Columns sizes={[1, 1, 1, 1]}>
            <div className="panel" style={{ padding: 8 }}>
              <div className="hint">// requests</div>
              <div style={{ fontSize: 20, fontWeight: 700, color: 'var(--cyan)' }}>
                {(tokenUsage.requests || 0).toLocaleString()}
              </div>
            </div>
            <div className="panel" style={{ padding: 8 }}>
              <div className="hint">// prompt tokens</div>
              <div style={{ fontSize: 20, fontWeight: 700 }}>
                {(tokenUsage.prompt_tokens || 0).toLocaleString()}
              </div>
            </div>
            <div className="panel" style={{ padding: 8 }}>
              <div className="hint">// completion tokens</div>
              <div style={{ fontSize: 20, fontWeight: 700 }}>
                {(tokenUsage.completion_tokens || 0).toLocaleString()}
              </div>
            </div>
            <div className="panel" style={{ padding: 8, borderColor: 'var(--amber)' }}>
              <div className="hint" style={{ color: 'var(--amber)' }}>// total tokens</div>
              <div style={{ fontSize: 20, fontWeight: 700, color: 'var(--amber)' }}>
                {(tokenUsage.total_tokens || 0).toLocaleString()}
              </div>
            </div>
          </Columns>
        </Panel>
      )}

      {/* Console + output area */}
      {(isRunning || run.result) && (
        <Panel
          title={
            <span>
              <Terminal size={12} /> &nbsp;
              {isRunning ? `${run.status} #${run.id ?? '...'}` : `result #${run.id}`}
            </span> as any
          }
          actions={
            <Button label="clear log" variant="ghost" onClick={() => setRun(prev => ({ ...prev, logs: [] }))} />
          }
        >
          <Tabs
            tabs={['console', 'output', 'metadata']}
            active={activeTab}
            onChange={setActiveTab}
          >
            {/* Console tab */}
            <div style={{ maxHeight: 360, overflow: 'auto', background: 'var(--bg-0)', border: '1px solid var(--border)', padding: 8, fontFamily: 'var(--font-mono)', fontSize: 11 }}>
              {run.logs.length === 0 ? (
                <span className="hint">// no log entries yet</span>
              ) : run.logs.map((l, i) => (
                <div key={i} style={{
                  color: l.level === 'error' ? 'var(--red)'
                    : l.level === 'warn' ? 'var(--yellow)'
                    : l.level === 'status' ? 'var(--green)'
                    : l.level === 'tool' ? 'var(--cyan)'
                    : 'var(--fg-1)',
                }}>
                  <span style={{ color: 'var(--fg-2)' }}>[{new Date(l.ts).toLocaleTimeString()}]</span>{' '}
                  <span style={{ color: 'var(--fg-2)' }}>{l.level.padEnd(6)}</span> {l.msg}
                </div>
              ))}
            </div>

            {/* Output tab */}
            <div>
              {(() => {
                // Bug fix (2026-07-30): the Kickoff response schema uses
                // `output_summary`, not `result`. The old code read
                // `run.result.result` which was always undefined so the
                // tab permanently showed '// no output yet' — even after
                // a successful kickoff where output_summary was populated.
                // We also fall back to run.result.result / run.result.output
                // so we keep working when the field name changes again.
                const r = run.result as any;
                const text: string | null =
                  r?.output_summary ?? r?.output ?? r?.result ?? null;
                if (text && typeof text === 'string') {
                  return (
                    <pre style={{
                      whiteSpace: 'pre-wrap', color: 'var(--fg-0)',
                      background: 'var(--bg-0)', border: '1px solid var(--border)',
                      padding: 10, maxHeight: 360, overflow: 'auto', fontFamily: 'var(--font-mono)', fontSize: 12,
                    }}>
                      {text}
                    </pre>
                  );
                }
                if (text != null) {
                  return (
                    <pre style={{
                      whiteSpace: 'pre-wrap', color: 'var(--fg-0)',
                      background: 'var(--bg-0)', border: '1px solid var(--border)',
                      padding: 10, maxHeight: 360, overflow: 'auto', fontFamily: 'var(--font-mono)', fontSize: 12,
                    }}>
                      {JSON.stringify(text, null, 2)}
                    </pre>
                  );
                }
                return <div className="hint">// no output yet</div>;
              })()}
            </div>

            {/* Metadata tab */}
            <div>
              {run.result ? (
                <pre style={{
                  whiteSpace: 'pre-wrap', color: 'var(--fg-1)',
                  background: 'var(--bg-0)', border: '1px solid var(--border)',
                  padding: 10, maxHeight: 360, overflow: 'auto', fontFamily: 'var(--font-mono)', fontSize: 11,
                }}>
                  {JSON.stringify({
                    id: run.result.id,
                    crew_id: run.result.crew_id,
                    status: run.result.status,
                    started_at: run.result.started_at,
                    finished_at: run.result.finished_at,
                    duration_sec: run.result.finished_at && run.result.started_at
                      ? Math.round((new Date(run.result.finished_at).getTime() - new Date(run.result.started_at).getTime()) / 1000)
                      : null,
                    token_usage: run.result.token_usage || run.result.usage_metrics,
                    inputs: run.result.inputs,
                  }, null, 2)}
                </pre>
              ) : (
                <div className="hint">// no metadata yet</div>
              )}
            </div>
          </Tabs>
        </Panel>
      )}

      {/* Recent kickoffs */}
      <Panel title="// recent kickoffs">
        {kickoffs.length === 0 ? <Empty>// no kickoffs yet</Empty> : (
          <DataFrame
            rows={kickoffs.slice(0, 20).map((k: any) => ({
              ID: k.id,
              Crew: crews.find(c => c.id === k.crew_id)?.name || `crew ${k.crew_id}`,
              Status: k.status,
              Started: k.started_at || '—',
              Finished: k.finished_at || '—',
            }))}
            columns={['ID', 'Crew', 'Status', 'Started', 'Finished']}
          />
        )}
      </Panel>
    </Page>
  );
}

export default function KickoffPage() {
  return (
    <ProtectedPage>
      <InnerKickoffPage />
    </ProtectedPage>
  );
}