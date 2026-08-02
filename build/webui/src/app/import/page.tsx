'use client';
import { useEffect, useMemo, useState } from 'react';
import { Page, ErrBanner, Empty, Panel, Loading } from '@/components/Page';
import {
  Button, Columns, DataFrame, Modal, ConfirmDialog,
  useToast, ToastContainer, FileUploader, Expander,
} from '@/lib/ui';
import { t, useT } from '@/lib/i18n';
import { listCrews, importCrew, importAllCrews, importTemplateMarkdown, type Crew } from '@/lib/api';
import { Upload, FileUp, Eye, Check, X, AlertTriangle, RotateCcw } from 'lucide-react';
import { ProtectedPage } from "@/components/ProtectedPage";

function InnerImportPage() {
  const [crews, setCrews] = useState<Crew[]>([]);
  const [importOpen, setImportOpen] = useState(false);
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [parsedPreview, setParsedPreview] = useState<{ ok: boolean; data: any; errors: string[] } | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  async function refresh() {
    setBusy(true); setErr(null);
    try {
      const c = await listCrews();
      setCrews(c || []);
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }
  useEffect(() => { refresh(); }, []);

  async function parseFile(f: File) {
    setUploadedFile(f);
    setParsedPreview(null);
    try {
      const text = await f.text();
      if (/\.(md|markdown)$/i.test(f.name)) {
        setParsedPreview({ ok: true, data: { markdown: text }, errors: [] });
        return;
      }
      const data = JSON.parse(text);
      const errors: string[] = [];
      // Validation
      if (Array.isArray(data)) {
        // Full DB export
        if (!data.every((c: any) => c.name)) errors.push('Some entries missing "name" field');
      } else if (data && data.id && data.name) {
        // Single crew
      } else {
        errors.push('Format not recognized — expected array (full DB) or object (single crew)');
      }
      setParsedPreview({ ok: errors.length === 0, data, errors });
    } catch (e: any) {
      setParsedPreview({ ok: false, data: null, errors: [String(e?.message || e)] });
    }
  }

  async function doImport() {
    if (!parsedPreview?.ok || !uploadedFile) return;
    setBusy(true);
    try {
      if (parsedPreview.data?.markdown) {
        const r = await importTemplateMarkdown([uploadedFile]);
        push(`Imported ${r.imported || 1} crew Markdown template(s)`, 'success');
      } else if (Array.isArray(parsedPreview.data)) {
        const r = await importAllCrews(parsedPreview.data);
        push(`Imported ${r.imported || parsedPreview.data.length} crews${r.errors ? ` (${r.errors.length} errors)` : ''}`, 'success');
      } else {
        const r = await importCrew(JSON.stringify(parsedPreview.data));
        push(`Imported crew '${r.crew?.name || 'unknown'}'`, 'success');
      }
      setImportOpen(false);
      setUploadedFile(null);
      setParsedPreview(null);
      await refresh();
    } catch (e: any) {
      setErr(String(e?.message || e));
      push('Import failed', 'error');
    }
    setBusy(false);
  }

  return (
    <Page
      title="import"
      subtitle="import crews/templates from Markdown or legacy JSON"
      status={busy ? 'busy' : 'ok'}
      statusText={busy ? 'working' : `${crews.length} crews`}
      actions={
        <>
          <Button label="+ import" variant="primary" onClick={() => { setImportOpen(true); setUploadedFile(null); setParsedPreview(null); }}>
            <Upload size={12} /> import
          </Button>
          <Button label="↻ refresh" variant="ghost" onClick={refresh} />
        </>
      }
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      <Panel title="// current crews">
        {crews.length === 0 ? <Empty>// no crews yet</Empty> : (
          <DataFrame
            rows={crews.slice(0, 20).map(c => ({ ID: c.id, Name: c.name, Description: (c as any).description || '—' }))}
            columns={['ID', 'Name', 'Description']}
          />
        )}
      </Panel>

      {/* Import Modal */}
      <Modal
        open={importOpen}
        onClose={() => { setImportOpen(false); setUploadedFile(null); setParsedPreview(null); }}
        title="import crew Markdown or legacy JSON"
        size="lg"
        actions={
          <>
            <button className="btn btn-ghost" onClick={() => { setImportOpen(false); setUploadedFile(null); setParsedPreview(null); }}>cancel</button>
            <button
              className="btn btn-primary"
              disabled={busy || !parsedPreview?.ok}
              onClick={doImport}
            >
              <Upload size={12} /> import
            </button>
          </>
        }
      >
        <div className="hint" style={{ marginBottom: 8 }}>// step 1: upload Markdown (canonical) or legacy JSON</div>
        <FileUploader
          onFile={parseFile}
          accept=".md,.markdown,.json"
        />
        {uploadedFile && (
          <div className="hint" style={{ marginTop: 6, color: 'var(--cyan)' }}>
            ✓ {uploadedFile.name} ({(uploadedFile.size / 1024).toFixed(1)} KB)
          </div>
        )}

        {parsedPreview && (
          <>
            <div className="hint" style={{ marginTop: 12, marginBottom: 8 }}>// step 2: validation</div>
            {parsedPreview.ok ? (
              <div className="hint" style={{ color: 'var(--green)' }}>
                <Check size={12} /> {parsedPreview.data?.markdown ? 'valid crew Markdown' : Array.isArray(parsedPreview.data) ? `valid — ${parsedPreview.data.length} crews` : `valid single crew`}
              </div>
            ) : (
              <div className="err-banner">
                <AlertTriangle size={12} /> {parsedPreview.errors.join(' · ')}
              </div>
            )}

            <div className="hint" style={{ marginTop: 12, marginBottom: 8 }}>// step 3: preview</div>
            <Expander title="// raw JSON" defaultOpen={false}>
              <pre style={{
                fontSize: 11, whiteSpace: 'pre-wrap', color: 'var(--fg-0)',
                background: 'var(--bg-0)', border: '1px solid var(--border)',
                padding: 8, maxHeight: 240, overflow: 'auto',
                fontFamily: 'var(--font-mono)',
              }}>
                {JSON.stringify(parsedPreview.data, null, 2).slice(0, 4000)}
                {JSON.stringify(parsedPreview.data).length > 4000 ? '...' : ''}
              </pre>
            </Expander>

            {Array.isArray(parsedPreview.data) && parsedPreview.data.length > 0 && (
              <DataFrame
                rows={parsedPreview.data.slice(0, 20).map((c: any) => ({
                  Name: c.name || '?',
                  Agents: c.agents?.length ?? 0,
                  Tasks: c.tasks?.length ?? 0,
                  ID: c.id || 'new',
                }))}
                columns={['Name', 'Agents', 'Tasks', 'ID']}
              />
            )}
          </>
        )}
      </Modal>
    </Page>
  );
}

export default function ImportPage() {
  return (
    <ProtectedPage>
      <InnerImportPage />
    </ProtectedPage>
  );
}