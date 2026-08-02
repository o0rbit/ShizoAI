'use client';
import { useEffect, useMemo, useState } from 'react';
import { Page, ErrBanner, Empty, Panel, Loading } from '@/components/Page';
import {
  Button, Selectbox, Columns, DataFrame, Modal,
  useToast, ToastContainer, DownloadButton,
} from '@/lib/ui';
import { t, useT } from '@/lib/i18n';
import {
  listCrews, listTemplates, exportTemplateMarkdown, exportCrew, exportAllCrews, exportCrewAppZip, type Crew, type CrewTemplate,
} from '@/lib/api';
import { Download, FileText, Package, Archive } from 'lucide-react';
import { ProtectedPage } from "@/components/ProtectedPage";

function InnerExportPage() {
  const [crews, setCrews] = useState<Crew[]>([]);
  const [templates, setTemplates] = useState<CrewTemplate[]>([]);
  const [selected, setSelected] = useState<string>('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [exportedAll, setExportedAll] = useState<{ crews: Crew[]; exported_at: string } | null>(null);
  const [exportedSingle, setExportedSingle] = useState<{ yaml: string; filename?: string } | null>(null);
  const [exportedZip, setExportedZip] = useState<{ zip: string; filename: string } | null>(null);
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  async function refresh() {
    setBusy(true); setErr(null);
    try {
      const [c, tpl] = await Promise.all([listCrews(), listTemplates()]);
      setCrews(c || []); setTemplates(tpl || []);
      if (!selected && c && c.length > 0) setSelected(String(c[0].id));
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }
  useEffect(() => { refresh(); }, []);

  async function doExportAll() {
    setBusy(true);
    try {
      const r = await exportAllCrews();
      setExportedAll(r);
      push(`Exported ${r.crews.length} crews`, 'success');
    } catch (e: any) { setErr(String(e?.message || e)); push('Export failed', 'error'); }
    setBusy(false);
  }

  async function doExportSingle() {
    if (!selected) return;
    setBusy(true);
    try {
      const r = await exportCrew(selected);
      setExportedSingle(r);
      push('Crew exported', 'success');
    } catch (e: any) { setErr(String(e?.message || e)); push('Export failed', 'error'); }
    setBusy(false);
  }

  async function doExportZip() {
    if (!selected) return;
    setBusy(true);
    try {
      const r = await exportCrewAppZip(selected);
      setExportedZip(r);
      push('Crew exported as ZIP', 'success');
    } catch (e: any) { setErr(String(e?.message || e)); push('ZIP export failed', 'error'); }
    setBusy(false);
  }

  const crewOptions = useMemo(() => [
    { value: '', label: '// select crew' },
    ...crews.map(c => ({ value: String(c.id), label: c.name })),
  ], [crews]);

  const now = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);

  return (
    <Page
      title="export"
      subtitle="export canonical Markdown or legacy JSON/YAML/ZIP"
      status={busy ? 'busy' : 'ok'}
      statusText={busy ? 'working' : `${crews.length} crews available`}
      actions={<Button label="↻ refresh" variant="ghost" onClick={refresh} />}
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      <Panel title="// canonical crew template Markdown">
        <p className="hint">// same portable format consumed by auto-import and manual import</p>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 8 }}>
          {templates.map(template => <Button key={template.id} label={`download ${template.name}`} variant="ghost" onClick={async () => {
            try { const result = await exportTemplateMarkdown(Number(template.id)); const blob = new Blob([result.markdown], { type: 'text/markdown' }); const url = URL.createObjectURL(blob); const link = document.createElement('a'); link.href = url; link.download = `${template.name}.md`; link.click(); URL.revokeObjectURL(url); } catch (e: any) { setErr(String(e?.message || e)); }
          }}><Download size={12}/> markdown</Button>)}
          {templates.length === 0 && <span className="hint">// no templates available</span>}
        </div>
      </Panel>

      {/* Export ALL */}
      <Panel title="// export all crews (JSON)">
        <p className="hint">// exports every crew as a single JSON file (array format)</p>
        <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
          <Button label="fetch all crews" variant="primary" onClick={doExportAll} loading={busy}>
            <FileText size={12} /> fetch all
          </Button>
          {exportedAll && (
            <DownloadButton
              data={JSON.stringify(exportedAll, null, 2)}
              filename={`all-crews-${now}.json`}
              mime="application/json"
              label={`download (${exportedAll.crews.length} crews)`}
            />
          )}
        </div>
        {exportedAll && (
          <pre style={{
            fontSize: 10, whiteSpace: 'pre', color: 'var(--fg-1)',
            background: 'var(--bg-0)', border: '1px solid var(--border)',
            padding: 8, maxHeight: 200, overflow: 'auto',
            marginTop: 8, fontFamily: 'var(--font-mono)',
          }}>
            {JSON.stringify(exportedAll, null, 2).slice(0, 1000)}...
          </pre>
        )}
      </Panel>

      {/* Export single crew */}
      <Panel title="// export single crew (YAML)">
        <p className="hint">// exports selected crew as standalone YAML definition</p>
        <Columns sizes={[3, 1]}>
          <Selectbox
            label="select crew"
            value={selected}
            onChange={setSelected}
            options={crewOptions}
          />
          <div style={{ display: 'flex', alignItems: 'flex-end' }}>
            <Button label="fetch YAML" variant="primary" onClick={doExportSingle} loading={busy} disabled={!selected}>
              <FileText size={12} /> fetch
            </Button>
          </div>
        </Columns>
        {exportedSingle && (
          <div style={{ marginTop: 8 }}>
            <DownloadButton
              data={exportedSingle.yaml}
              filename={exportedSingle.filename || `crew-${selected}.yaml`}
              mime="text/yaml"
              label="download YAML"
            />
            <pre style={{
              fontSize: 10, whiteSpace: 'pre', color: 'var(--green)',
              background: 'var(--bg-0)', border: '1px solid var(--border)',
              padding: 8, maxHeight: 300, overflow: 'auto',
              marginTop: 8, fontFamily: 'var(--font-mono)',
            }}>
              {exportedSingle.yaml.slice(0, 2000)}
              {exportedSingle.yaml.length > 2000 ? '...' : ''}
            </pre>
          </div>
        )}
      </Panel>

      {/* Export as ZIP (standalone app) */}
      <Panel title="// export single crew as app (ZIP)">
        <p className="hint">// exports selected crew as a standalone runnable app (.zip)</p>
        <Columns sizes={[3, 1]}>
          <Selectbox
            label="select crew"
            value={selected}
            onChange={setSelected}
            options={crewOptions}
          />
          <div style={{ display: 'flex', alignItems: 'flex-end' }}>
            <Button label="build ZIP" variant="primary" onClick={doExportZip} loading={busy} disabled={!selected}>
              <Archive size={12} /> build
            </Button>
          </div>
        </Columns>
        {exportedZip && (
          <div style={{ marginTop: 8 }}>
            <DownloadButton
              data={atob(exportedZip.zip)}
              filename={exportedZip.filename || `crew-${selected}-app.zip`}
              mime="application/zip"
              label="download ZIP"
            />
            <div className="hint" style={{ marginTop: 4, color: 'var(--green)' }}>
              ✓ ZIP built — base64 decoded, {Math.round(atob(exportedZip.zip).length / 1024)} KB
            </div>
          </div>
        )}
      </Panel>

      {/* Import link */}
      <Panel title="// import crews">
        <p className="hint">// to import crews from a JSON file, use the import page</p>
        <Button
          label="go to import"
          variant="primary"
          onClick={() => { window.location.hash = 'import'; window.location.reload(); }}
        >
          <Package size={12} /> import page
        </Button>
      </Panel>
    </Page>
  );
}

export default function ExportPage() {
  return (
    <ProtectedPage>
      <InnerExportPage />
    </ProtectedPage>
  );
}