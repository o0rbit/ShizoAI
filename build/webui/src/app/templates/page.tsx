'use client';
import { useEffect, useMemo, useState } from 'react';
import { Page, ErrBanner, Empty, Panel, Loading } from '@/components/Page';
import {
  Button, TextInput, TextArea, Selectbox, Columns, DataFrame,
  Modal, ConfirmDialog, useToast, ToastContainer, Expander,
  MarkdownEditor,
  DataTable, FilterBar, StatusPill, CopyButton, ConfirmButton, EmptyState, RelativeTime,
} from '@/lib/ui';
import { t, useT } from '@/lib/i18n';
import {
  listTemplates, createTemplate, updateTemplate, deleteTemplate,
  applyTemplate, importTemplateMarkdown, exportTemplateMarkdown,
  listCategories, type CrewTemplate,
} from '@/lib/api';
import { Plus, Trash2, Save, FileCode, Download, Upload, Play, Eye, Tag } from 'lucide-react';
import { ProtectedPage } from "@/components/ProtectedPage";

interface TemplateForm {
  name: string;
  description: string;
  yaml: string;
  category_id: number | null;
  variables: { name: string; default: string; description: string }[];
}

function defaultForm(): TemplateForm {
  return {
    name: '',
    description: '',
    yaml: '',
    category_id: null,
    variables: [],
  };
}

function InnerTemplatesPage() {
  const [templates, setTemplates] = useState<CrewTemplate[]>([]);
  const [categories, setCategories] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [catFilter, setCatFilter] = useState<string>('__all__');
  const [editTarget, setEditTarget] = useState<CrewTemplate | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState<CrewTemplate | null>(null);
  const [importOpen, setImportOpen] = useState(false);
  const [importFiles, setImportFiles] = useState<{ file: File; hint: string }[]>([]);
  const [importCategory, setImportCategory] = useState<string>('');
  const [importResult, setImportResult] = useState<{
    imported: any[]; skipped: any[]; totals: any;
  } | null>(null);
  const [previewTarget, setPreviewTarget] = useState<CrewTemplate | null>(null);
  const [applyResult, setApplyResult] = useState<any>(null);
  const [applyTarget, setApplyTarget] = useState<CrewTemplate | null>(null);
  const [form, setForm] = useState<TemplateForm>(defaultForm());
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  async function refresh() {
    setBusy(true); setErr(null);
    try {
      const [t, cats] = await Promise.all([
        listTemplates().catch(() => []),
        listCategories().catch(() => []),
      ]);
      setTemplates(t || []);
      setCategories(cats || []);
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }
  useEffect(() => { refresh(); }, []);

  const filtered = useMemo(() => {
    let arr = templates;
    if (catFilter === '__none__') arr = arr.filter((t: any) => t.category_id == null);
    else if (catFilter !== '__all__') arr = arr.filter((t: any) => String(t.category_id) === String(catFilter));
    if (search.trim()) {
      const s = search.toLowerCase();
      arr = arr.filter((t: any) =>
        String(t.name || '').toLowerCase().includes(s) ||
        String(t.description || '').toLowerCase().includes(s),
      );
    }
    return arr;
  }, [templates, search, catFilter]);

  async function doCreate() {
    setBusy(true);
    try {
      await createTemplate({
        name: form.name,
        description: form.description,
        yaml: form.yaml,
        crew_yaml: form.yaml,
        category_id: form.category_id,
      } as any);
      push('Template created', 'success');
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
      await updateTemplate(editTarget.id, {
        name: form.name,
        description: form.description,
        yaml: form.yaml,
        crew_yaml: form.yaml,
        category_id: form.category_id,
      } as any);
      push('Template saved', 'success');
      setEditTarget(null);
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Save failed', 'error'); }
    setBusy(false);
  }

  async function doDelete() {
    if (!confirmDelete) return;
    setBusy(true);
    try {
      await deleteTemplate(confirmDelete.id);
      push('Template deleted', 'success');
      setConfirmDelete(null);
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Delete failed', 'error'); }
    setBusy(false);
  }

  async function doApply() {
    if (!applyTarget) return;
    setBusy(true);
    try {
      const r = await applyTemplate(applyTarget.id);
      setApplyResult(r);
      push(`Crew '${r.crew?.name || 'new'}' created from template`, 'success');
    } catch (e: any) { setErr(String(e?.message || e)); push('Apply failed', 'error'); }
    setBusy(false);
  }

  async function doImport() {
    if (!importFiles.length) return;
    setBusy(true);
    setImportResult(null);
    try {
      const files = importFiles.map((f) => f.file);
      const folderHints = importFiles.map((f) => f.hint);
      const result = await importTemplateMarkdown(files, {
        category: importCategory || undefined,
        folderHints,
      });
      setImportResult(result);
      if (result.totals.imported_count > 0 && result.totals.skipped_count === 0) {
        push(`imported ${result.totals.imported_count} template(s)`, 'success');
        setImportOpen(false);
        setImportFiles([]);
        setImportCategory('');
        await refresh();
      } else if (result.totals.imported_count > 0) {
        push(`imported ${result.totals.imported_count}, skipped ${result.totals.skipped_count}`, 'warning');
        await refresh();
      } else {
        push(`import failed — ${result.totals.skipped_count} file(s) skipped`, 'error');
      }
    } catch (e: any) { setErr(String(e?.message || e)); push('Import failed', 'error'); }
    setBusy(false);
  }

  function onPickFiles(picked: FileList | null) {
    if (!picked) return;
    // For each picked file, infer category from its relative path if a
    // folder upload happened (webkitdirectory). Otherwise let the user
    // set a single category in the form.
    const list: { file: File; hint: string }[] = [];
    for (let i = 0; i < picked.length; i++) {
      const f = picked.item(i)!;
      if (!f.name.toLowerCase().endsWith('.md')) continue;
      // webkitRelativePath is set when the user picks a folder; use its
      // first segment as the category hint.
      const rel = (f as any).webkitRelativePath as string | undefined;
      const hint = rel && rel.includes('/')
        ? rel.split('/').slice(0, -1)[0]
        : '';
      list.push({ file: f, hint });
    }
    setImportFiles(list);
    // Pre-fill category from first file's hint if user hasn't typed one
    if (!importCategory && list.length > 0 && list[0].hint) {
      setImportCategory(list[0].hint);
    }
  }

  function openEdit(t: CrewTemplate) {
    setEditTarget(t);
    setForm({
      name: t.name || '',
      description: (t as any).description || '',
      yaml: ((t as any).yaml || (t as any).crew_yaml) as string || '',
      category_id: (t as any).category_id ?? null,
      variables: (t as any).variables || [],
    });
  }

  async function exportTemplateYaml(t: CrewTemplate) {
    setBusy(true);
    try {
      const result = await exportTemplateMarkdown(t.id);
      const blob = new Blob([result.markdown], { type: 'text/markdown' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${t.name || 'template'}.md`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      push(`Template exported as ${t.name}.md (cat=${result.category})`, 'success');
    } catch (e: any) { setErr(String(e?.message || e)); push('Export failed', 'error'); }
    setBusy(false);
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

  // Detect {{variables}} in YAML for preview/info
  const detectedVars = useMemo(() => {
    const re = /\{\{([a-zA-Z_][a-zA-Z0-9_]*)\}\}/g;
    const set = new Set<string>();
    for (const m of (form.yaml || '').matchAll(re)) set.add(m[1]);
    return Array.from(set);
  }, [form.yaml]);

  async function exportAllTemplates() {
    if (templates.length === 0) return;
    setBusy(true);
    try {
      const out: string[] = [`# ShizoAI Templates Export\n\n${templates.length} templates\n`];
      for (const t of templates) {
        try {
          const r = await exportTemplateMarkdown(Number(t.id));
          out.push('\n---\n\n' + r.markdown);
        } catch (e) { /* skip */ }
      }
      const blob = new Blob([out.join('\n')], { type: 'text/markdown' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url; link.download = `shizoai-templates-${new Date().toISOString().slice(0,10)}.md`;
      link.click(); URL.revokeObjectURL(url);
      push(`Exported ${templates.length} templates`, 'success');
    } catch (e: any) { setErr(String(e?.message || e)); push('Export failed', 'error'); }
    setBusy(false);
  }

  async function refreshAutoImport() {
    setBusy(true);
    try {
      const res = await fetch('/api/templates/auto_reimport', { method: 'POST',
        headers: (() => { const tk = typeof window !== 'undefined' ? localStorage.getItem('shizoai.bearer') : null; return tk ? { Authorization: `Bearer ${tk}` } : { Authorization: '' }; })(),
      });
      const data = await res.json();
      push(`Auto-import: ${data.imported_count} new, ${data.skipped_count} skipped`, data.skipped_count ? 'warning' : 'success');
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Auto-reimport failed', 'error'); }
    setBusy(false);
  }

  return (
    <Page
      title="templates"
      subtitle="reuse crew blueprints — same Markdown format as auto-importer"
      status={busy ? 'busy' : 'ok'}
      statusText={busy ? 'syncing' : `${filtered.length} templates`}
      actions={
        <>
          <Button label="refresh" variant="ghost" onClick={refresh} disabled={busy} />
          <Button label="auto-import" variant="ghost" onClick={refreshAutoImport} disabled={busy} />
          <Button label="export all" variant="primary" onClick={exportAllTemplates} disabled={busy || templates.length === 0} />
          <Button label="import .md" variant="primary" onClick={() => setImportOpen(true)} disabled={busy} />
          <Button label="+ new" variant="ghost" onClick={() => { setCreateOpen(true); setForm(defaultForm()); }} />
        </>
      }
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      {/* P5: knowledge-style search + category dropdown */}
      <div style={{ display: 'flex', gap: 8, marginBottom: 12, flexWrap: 'wrap' }}>
        <input
          type="text"
          value={search}
          onChange={e => setSearch(e.target.value)}
          placeholder="// search template name or description"
          style={{ flex: 1, minWidth: 200, padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)' }}
        />
        <select
          value={catFilter}
          onChange={e => setCatFilter(e.target.value)}
          style={{ padding: '6px 10px', background: 'var(--bg-0)', border: '1px solid var(--border)', color: 'var(--fg-0)', fontFamily: 'var(--font-mono)', minWidth: 220 }}
          title="category filter"
        >
          <option value="__all__">// all cats ({templates.length})</option>
          {categories.map((c: any) => (
            <option key={c.id} value={String(c.id)}>
              {c.name} ({templates.filter((t: any) => String(t.category_id) === String(c.id)).length})
            </option>
          ))}
          {templates.filter((t: any) => !t.category_id).length > 0 && (
            <option value="__none__">uncategorized ({templates.filter((t: any) => !t.category_id).length})</option>
          )}
        </select>
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          variant={search || catFilter !== '__all__' ? 'filter' : 'default'}
          title={search || catFilter !== '__all__' ? '// no templates match the filter' : '// no templates yet — create one or import existing'}
          action={search || catFilter !== '__all__' ? { label: '✕ clear filters', onClick: () => { setSearch(''); setCatFilter('__all__'); } } : { label: '+ new template', onClick: () => { setCreateOpen(true); setForm(defaultForm()); } }}
        />
      ) : (
        <DataTable<any>
          rows={filtered}
          rowKey={(t) => String(t.id)}
          maxHeight={520}
          pageSize={25}
          compact
          caption={`${filtered.length} templates · click row to preview`}
          columns={[
            {
              key: 'name', label: 'Name', sortable: true, width: '20%',
              render: (t) => (
                <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  <FileCode size={11} style={{ color: 'var(--cyan)' }} />
                  <span style={{ color: 'var(--fg-0)', fontWeight: 600 }}>{t.name}</span>
                  <CopyButton value={t.name} label="" showToast={push} title="copy name" />
                </div>
              ),
              sortFn: (a, b) => String(a.name).localeCompare(String(b.name)),
            },
            {
              key: 'description', label: 'Description', width: '30%',
              render: (t) => (
                <span style={{ color: 'var(--fg-1)', fontSize: 11, display: 'block', maxWidth: 360, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={t.description}>
                  {t.description || <span style={{ color: 'var(--fg-2)' }}>—</span>}
                </span>
              ),
            },
            {
              key: 'category', label: 'Category', width: '12%',
              render: (t) => t.category_id ? (
                <span className="status status-info" style={{ fontSize: 9, padding: '1px 6px' }}>{categories.find((c: any) => c.id === t.category_id)?.name || `#${t.category_id}`}</span>
              ) : <span style={{ color: 'var(--fg-2)', fontSize: 10 }}>—</span>,
            },
            {
              key: 'variables', label: 'Vars', width: '8%', align: 'center',
              render: (t) => {
                const text = (t.body || '') + JSON.stringify(t.variables || {});
                const matches = text.match(/\{\{([a-zA-Z_][a-zA-Z0-9_]*)\}\}/g) || [];
                return <span style={{ color: 'var(--amber)' }}>{new Set(matches).size}</span>;
              },
            },
            {
              key: 'actions', label: 'Actions', width: '30%', align: 'right',
              render: (t) => (
                <div className="dt-actions">
                  <button className="btn btn-sm btn-primary" onClick={(e) => { e.stopPropagation(); setApplyTarget(t); setApplyResult(null); }} title="apply">
                    <Play size={10} /> apply
                  </button>
                  <button className="btn btn-sm btn-ghost" onClick={(e) => { e.stopPropagation(); setPreviewTarget(t); }} title="preview">
                    <Eye size={10} />
                  </button>
                  <button className="btn btn-sm btn-ghost" onClick={(e) => { e.stopPropagation(); openEdit(t); }} title="edit">edit</button>
                  <button className="btn btn-sm btn-ghost" onClick={(e) => { e.stopPropagation(); exportTemplateYaml(t); }} title="export">
                    <Download size={10} />
                  </button>
                  <ConfirmButton label="🗑" confirmLabel="delete?" danger="danger" onConfirm={() => { setConfirmDelete(t); doDelete(); }} />
                </div>
              ),
            },
          ]}
          onRowClick={(row) => setPreviewTarget(row)}
        />
      )}

      {/* ── Create / Edit dialog ── */}
      <Modal
        open={createOpen || (editTarget !== null && !confirmDelete)}
        onClose={() => { setCreateOpen(false); setEditTarget(null); }}
        title={editTarget ? `edit: ${editTarget.name}` : '+ new template'}
        size="lg"
        actions={
          <>
            <button className="btn btn-ghost" onClick={() => { setCreateOpen(false); setEditTarget(null); }}>cancel</button>
            <button className="btn btn-primary" disabled={busy || !form.name} onClick={editTarget ? doSave : doCreate}>
              <Save size={12} /> {editTarget ? 'save' : 'create'}
            </button>
          </>
        }
      >
        <Columns sizes={[1, 1]}>
          <TextInput
            label="name *"
            value={form.name}
            onChange={(v) => setForm({ ...form, name: v })}
            placeholder="my-crew-template"
            required
          />
          <Selectbox
            label="category"
            value={form.category_id === null ? '__none__' : String(form.category_id)}
            onChange={(v) => setForm({ ...form, category_id: v === '__none__' ? null : Number(v) })}
            options={formCatOptions}
          />
        </Columns>
        <TextArea
          label="description"
          value={form.description}
          onChange={(v) => setForm({ ...form, description: v })}
          rows={2}
        />
        <MarkdownEditor
          value={form.yaml}
          onChange={(v) => setForm({ ...form, yaml: v })}
          rows={14}
          label="YAML / Markdown"
        />
        {detectedVars.length > 0 && (
          <Expander title={`// detected variables (${detectedVars.length})`} defaultOpen>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
              {detectedVars.map(v => (
                <span key={v} className="status status-info">
                  <Tag size={10} /> {v}
                </span>
              ))}
            </div>
          </Expander>
        )}
      </Modal>

      {/* ── Preview dialog ── */}
      <Modal
        open={previewTarget !== null}
        onClose={() => setPreviewTarget(null)}
        title={`preview: ${previewTarget?.name ?? ''}`}
        size="lg"
        actions={<button className="btn btn-primary" onClick={() => setPreviewTarget(null)}>close</button>}
      >
        {previewTarget && (
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
            <div>
              <div className="hint">// raw YAML</div>
              <pre style={{
                fontSize: 11, color: 'var(--fg-0)',
                background: 'var(--bg-0)', border: '1px solid var(--border)',
                padding: 10, maxHeight: 480, overflow: 'auto',
              }}>
                {((previewTarget as any).yaml || (previewTarget as any).crew_yaml || '// no yaml')}
              </pre>
            </div>
            <div>
              <div className="hint">// rendered preview</div>
              <div
                className="panel"
                style={{ minHeight: 200, maxHeight: 480, overflow: 'auto', padding: 12 }}
                dangerouslySetInnerHTML={{ __html: renderMarkdown(((previewTarget as any).yaml || '')) }}
              />
            </div>
          </div>
        )}
      </Modal>

      {/* ── Apply result ── */}
      <Modal
        open={applyResult !== null}
        onClose={() => { setApplyTarget(null); setApplyResult(null); }}
        title="✓ template applied"
        size="md"
        actions={
          <>
            <button className="btn btn-ghost" onClick={() => { setApplyTarget(null); setApplyResult(null); }}>close</button>
            <button className="btn btn-primary" onClick={() => { window.location.hash = 'crews'; window.location.reload(); }}>
              go to crews
            </button>
          </>
        }
      >
        {applyResult && (
          <div>
            <div className="hint">// crew created</div>
            <div style={{ padding: 10, background: 'var(--bg-0)', border: '1px solid var(--green)', marginTop: 6 }}>
              <div style={{ color: 'var(--green)', fontWeight: 700 }}>✓ {applyResult.crew?.name}</div>
              <div className="hint">id: {applyResult.crew?.id}</div>
            </div>
          </div>
        )}
      </Modal>

      {/* ── Import dialog (Markdown, multi-file) ── */}
      <Modal
        open={importOpen}
        onClose={() => {
          setImportOpen(false);
          setImportFiles([]);
          setImportCategory('');
          setImportResult(null);
        }}
        title="import template (Markdown)"
        size="md"
        actions={
          <>
            <button className="btn btn-ghost" onClick={() => {
              setImportOpen(false);
              setImportFiles([]);
              setImportCategory('');
              setImportResult(null);
            }}>cancel</button>
            <button className="btn btn-primary" disabled={busy || !importFiles.length} onClick={doImport}>
              <Upload size={12} /> import {importFiles.length > 0 ? `(${importFiles.length})` : ''}
            </button>
          </>
        }
      >
        <div className="hint" style={{ marginBottom: 6 }}>
          // same schema as the auto-importer (assets/crews/**.md). pick a single
          // .md file or a whole folder — sub-folder name becomes the category.
        </div>

        <div style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
          <label className="btn btn-ghost btn-sm" style={{ cursor: 'pointer' }}>
            <Upload size={12} /> pick file(s)
            <input
              type="file"
              accept=".md,text/markdown"
              multiple
              style={{ display: 'none' }}
              onChange={(e) => onPickFiles(e.target.files)}
            />
          </label>
          <label className="btn btn-ghost btn-sm" style={{ cursor: 'pointer' }}>
            <Upload size={12} /> pick folder
            <input
              type="file"
              accept=".md,text/markdown"
              {...({ webkitdirectory: "", directory: "" } as any)}
              /* @ts-ignore: non-standard but widely supported */
              multiple
              style={{ display: 'none' }}
              onChange={(e) => onPickFiles(e.target.files)}
            />
          </label>
          {importFiles.length > 0 && (
            <button className="btn btn-ghost btn-sm" onClick={() => setImportFiles([])}>
              ✕ clear
            </button>
          )}
        </div>

        {importFiles.length > 0 && (
          <div className="hint" style={{ marginBottom: 12, maxHeight: 120, overflow: 'auto' }}>
            {importFiles.length} file(s) queued
            <ul style={{ margin: '4px 0 0 16px', padding: 0 }}>
              {importFiles.map((f, i) => (
                <li key={i} style={{ fontSize: 11 }}>
                  {f.file.name}
                  {f.hint && <span style={{ color: 'var(--cyan)' }}> → cat={f.hint}</span>}
                </li>
              ))}
            </ul>
          </div>
        )}

        <div style={{ marginBottom: 8 }}>
          <TextInput
            label="override category (optional, blank = use file hints)"
            value={importCategory}
            onChange={setImportCategory}
            placeholder="e.g. mums"
          />
        </div>

        {importResult && (
          <div className="hint" style={{
            marginTop: 12, padding: 8, border: '1px solid var(--border)',
            background: 'var(--bg-1)',
          }}>
            {importResult.totals.imported_count} imported, {importResult.totals.skipped_count} skipped
            {importResult.imported.length > 0 && (
              <ul style={{ margin: '4px 0 0 16px', padding: 0, color: 'var(--green)' }}>
                {importResult.imported.map((it: any, i: number) => (
                  <li key={i} style={{ fontSize: 11 }}>
                    ✅ {it.file} → "{it.name}" ({it.agents} agents, cat={it.category})
                  </li>
                ))}
              </ul>
            )}
            {importResult.skipped.length > 0 && (
              <ul style={{ margin: '4px 0 0 16px', padding: 0, color: 'var(--red)' }}>
                {importResult.skipped.map((s: any, i: number) => (
                  <li key={i} style={{ fontSize: 11 }}>
                    ❌ {s.file}: {s.reason}
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </Modal>

      {/* ── Confirm delete ── */}
      <ConfirmDialog
        open={confirmDelete !== null}
        onConfirm={doDelete}
        onCancel={() => setConfirmDelete(null)}
        title="Delete template?"
        message={`Permanently delete '${confirmDelete?.name ?? ''}'? This cannot be undone.`}
      />
    </Page>
  );
}

function renderMarkdown(md: string): string {
  if (!md) return '<span class="hint">// empty</span>';
  const escape = (s: string) => s
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  let h = escape(md);
  h = h.replace(/```([\s\S]*?)```/g, (_, c) => `<pre style="background:var(--bg-0);padding:8px;border:1px solid var(--border);white-space:pre-wrap;">${c}</pre>`);
  h = h.replace(/^### (.+)$/gm, '<h3 style="color:var(--amber);margin:8px 0;">$1</h3>');
  h = h.replace(/^## (.+)$/gm,  '<h2 style="color:var(--amber);margin:10px 0;">$1</h2>');
  h = h.replace(/^# (.+)$/gm,   '<h1 style="color:var(--amber);margin:12px 0;">$1</h1>');
  h = h.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  h = h.replace(/\*(.+?)\*/g, '<em>$1</em>');
  h = h.replace(/`([^`]+)`/g, '<code style="background:var(--bg-0);padding:1px 4px;">$1</code>');
  h = h.replace(/^- (.+)$/gm, '<li style="margin-left:16px;">$1</li>');
  h = h.replace(/\n/g, '<br/>');
  return h;
}

export default function TemplatesPage() {
  return (
    <ProtectedPage>
      <InnerTemplatesPage />
    </ProtectedPage>
  );
}