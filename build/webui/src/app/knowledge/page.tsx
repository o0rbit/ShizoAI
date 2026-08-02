"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { Page, ErrBanner, Panel } from "@/components/Page";
import { Button, DataTable, ConfirmDialog, useToast, ToastContainer, EmptyState, Modal, TextInput, TextArea, Selectbox } from "@/lib/ui";
import { useT } from "@/lib/i18n";
import {
  listKnowledge, removeKnowledge, bulkImportKnowledge, bulkExportKnowledge, reimportAutoKnowledge,
  createKnowledge, updateKnowledge,
  listKnowledgeCategories, type KnowledgeSource, type KnowledgeCategory,
} from "@/lib/api";
import { Database, FileUp, FileDown, RefreshCw, Trash2, Search, Pencil, Save, X, FolderTree } from "lucide-react";
import { ProtectedPage } from "@/components/ProtectedPage";

function InnerKnowledgePage() {
  const [sources, setSources] = useState<KnowledgeSource[]>([]);
  const [filter, setFilter] = useState("");
  const [categories, setCategories] = useState<KnowledgeCategory[]>([]);
  const [collectionFilter, setCollectionFilter] = useState<string>("");
  const [subCollectionFilter, setSubCollectionFilter] = useState<string>("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState<KnowledgeSource | null>(null);
  const [editTarget, setEditTarget] = useState<KnowledgeSource | null>(null);
  const [editForm, setEditForm] = useState({ name: "", description: "", content: "", category_id: "" });
  const [createOpen, setCreateOpen] = useState(false);
  const [createForm, setCreateForm] = useState({ name: "", description: "", content: "", category_id: "" });
  const [selectedIds, setSelectedIds] = useState<string[]>([]);

  // P32: Bulk delete
  async function bulkDelete() {
    if (selectedIds.length === 0) return;
    if (!confirm(`Delete ${selectedIds.length} knowledge sources?`)) return;
    setBusy(true);
    let ok = 0, err = 0;
    for (const id of selectedIds) {
      try { await removeKnowledge(id); ok++; } catch { err++; }
    }
    push(`Bulk delete: ${ok} ok, ${err} failed`, err > 0 ? "error" : "success");
    setSelectedIds([]);
    await refresh();
    setBusy(false);
  }
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  async function refresh() {
    setBusy(true);
    setErr(null);
    try {
      const [s, cats] = await Promise.all([
        listKnowledge().catch(() => []),
        listKnowledgeCategories().catch(() => []),
      ]);
      setSources(s || []);
      setCategories(cats || []);
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }
  useEffect(() => { refresh(); }, []);

  // Bug #221-KNOWLEDGE-FILTER (2026-07-23): use s.collection / s.subfolder directly
  // (added by session_manager.list_knowledge) so the filter actually matches.
  const normalizedSources = useMemo(() => sources.map((s: any) => ({
    ...s,
    collection: (s.collection ?? (typeof s.metadata === "object" && s.metadata?.collection)) || null,
    subfolder: (s.subfolder ?? (typeof s.metadata === "object" && s.metadata?.subfolder)) || null,
  })), [sources]);

  // Distinct collections present in the actual data, merged with the
  // /api/knowledge/categories list so empty collections still show as options.
  // Bug #221-KNOWLEDGE-FILTER (2026-07-23): use s.collection (metadata->>'collection')
  // as the canonical key — knowledge_categories table is empty, so the API
  // synthesizes categories from metadata with id="meta:<name>".
  const collectionsInData = useMemo(() => {
    const counts = new Map<string, number>();
    for (const s of normalizedSources) {
      const key = s.collection || "uncategorized";
      counts.set(key, (counts.get(key) || 0) + 1);
    }
    const apiNames: string[] = [];
    for (const c of categories as any[]) {
      const n = String(c?.name || "");
      if (n) apiNames.push(n);
    }
    return Array.from(new Set([...counts.keys(), ...apiNames]))
      .map(name => ({ name, count: counts.get(name) || 0 }))
      .sort((a, b) => a.name.localeCompare(b.name));
  }, [normalizedSources, categories]);

  // Lookup table: collection name -> category object (for source_count etc.)
  const categoryByName = useMemo(() => {
    const m = new Map<string, any>();
    for (const c of categories as any[]) {
      const n = String(c?.name || "");
      if (n) m.set(n, c);
    }
    return m;
  }, [categories]);

  // Distinct subfolders for the currently selected collection.
  const subfolderOptions = useMemo(() => {
    if (!collectionFilter) return [] as string[];
    const seen = new Set<string>();
    for (const s of normalizedSources) {
      const col = s.collection || "uncategorized";
      if (col === collectionFilter && s.subfolder) seen.add(s.subfolder);
    }
    return Array.from(seen).sort();
  }, [normalizedSources, collectionFilter]);

  // Real filter behavior: text + collection + subfolder match.
  const filtered = useMemo(() => {
    let arr = normalizedSources;
    if (collectionFilter) {
      arr = arr.filter(s => (s.collection || "uncategorized") === collectionFilter);
    }
    if (subCollectionFilter) {
      arr = arr.filter(s => (s.subfolder || "") === subCollectionFilter);
    }
    const q = filter.toLowerCase().trim();
    if (!q) return arr;
    return arr.filter(s =>
      (s.name || "").toLowerCase().includes(q) ||
      (s.description || "").toLowerCase().includes(q) ||
      (s.source_path || "").toLowerCase().includes(q) ||
      (s.collection || "").toLowerCase().includes(q) ||
      (s.subfolder || "").toLowerCase().includes(q)
    );
  }, [normalizedSources, collectionFilter, subCollectionFilter, filter]);

  async function onImportFiles(files: FileList | null) {
    if (!files || files.length === 0) return;
    setBusy(true);
    try {
      const arr = Array.from(files);
      const r = await bulkImportKnowledge(arr);
      push(`Imported ${r.imported_count} file(s)${r.skipped_count ? `, ${r.skipped_count} skipped` : ""}`, r.skipped_count ? "warning" : "success");
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push("Import failed", "error"); }
    setBusy(false);
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  async function onExportAll() {
    setBusy(true);
    try {
      const r = await bulkExportKnowledge();
      const blob = new Blob([r.markdown], { type: "text/markdown" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `shizoai-knowledge-${new Date().toISOString().slice(0,10)}.md`;
      link.click();
      URL.revokeObjectURL(url);
      push(`Exported ${r.count} knowledge sources`, "success");
    } catch (e: any) { setErr(String(e?.message || e)); push("Export failed", "error"); }
    setBusy(false);
  }

  async function onReimportAuto() {
    setBusy(true);
    try {
      const r = await reimportAutoKnowledge();
      push(`Auto-import: ${r.imported}/${r.total} synced${r.skipped ? `, ${r.skipped} skipped` : ""}`, r.skipped ? "warning" : "success");
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push("Auto-reimport failed", "error"); }
    setBusy(false);
  }

  async function onDelete() {
    if (!confirmDelete) return;
    setBusy(true);
    try {
      await removeKnowledge(confirmDelete.id);
      push(`Deleted ${confirmDelete.name}`, "success");
      setConfirmDelete(null);
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push("Delete failed", "error"); }
    setBusy(false);
  }

  function openEdit(r: KnowledgeSource) {
    setEditForm({
      name: r.name || "",
      description: r.description || "",
      content: (r as any).content || "",
      category_id: String((r as any).category_id || ""),
    });
    setEditTarget(r);
  }

  async function onSaveEdit() {
    if (!editTarget) return;
    setBusy(true);
    try {
      await updateKnowledge(editTarget.id, {
        name: editForm.name,
        description: editForm.description,
        content: editForm.content,
        category_id: editForm.category_id ? Number(editForm.category_id) : null,
      });
      push(`Updated ${editForm.name}`, "success");
      setEditTarget(null);
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push("Update failed", "error"); }
    setBusy(false);
  }

  async function onCreate() {
    setBusy(true);
    try {
      await createKnowledge({
        name: createForm.name,
        description: createForm.description,
        content: createForm.content,
        category_id: createForm.category_id ? Number(createForm.category_id) : null,
      });
      push(`Created ${createForm.name}`, "success");
      setCreateOpen(false);
      setCreateForm({ name: "", description: "", content: "", category_id: "" });
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push("Create failed", "error"); }
    setBusy(false);
  }

  const expanded = expandedId ? filtered.find(r => r.id === expandedId) : null;
  const catOptions = [{ value: "", label: "(no collection)" }, ...categories.map((c) => ({ value: String(c.id), label: c.name }))];

  return (
    <Page
      title="knowledge"
      subtitle={`manage RAG knowledge sources — ${sources.length} sources in ${collectionsInData.length} collections`}
      status={busy ? "busy" : "ok"}
      statusText={busy ? "working" : `${sources.length} sources`}
      actions={
        <>
          <Button label="refresh" variant="ghost" onClick={refresh} disabled={busy}><RefreshCw size={12}/> refresh</Button>
          <Button label="auto-import" variant="ghost" onClick={onReimportAuto} disabled={busy}><Database size={12}/> auto-import</Button>
          <Button label="+ new" variant="primary" onClick={() => setCreateOpen(true)} disabled={busy}>+ new entry</Button>
          <Button label="import" variant="primary" onClick={() => fileInputRef.current?.click()} disabled={busy}><FileUp size={12}/> import .md</Button>
          <Button label="export" variant="primary" onClick={onExportAll} disabled={busy || sources.length === 0}><FileDown size={12}/> export all</Button>
          {selectedIds.length > 0 && (
            <Button label="bulk delete" variant="danger" onClick={bulkDelete} disabled={busy}>
              <Trash2 size={12}/> delete ({selectedIds.length})
            </Button>
          )}
          <input
            ref={fileInputRef}
            type="file"
            accept=".md,.markdown,.txt"
            multiple
            style={{ display: "none" }}
            onChange={e => onImportFiles(e.target.files)}
          />
        </>
      }
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      {/* Bug #221-KNOWLEDGE-FILTER (2026-07-23): standalone collection overview gone.
          Dropdowns below are now the single source of truth — no more "uncategorized" tile. */}


      <Panel title={`// knowledge sources (${filtered.length}/${sources.length})`}>
        <div style={{ display: "flex", gap: 8, marginBottom: 12, flexWrap: "wrap" }}>
          <input
            type="text"
            value={filter}
            onChange={e => setFilter(e.target.value)}
            placeholder="// filter by name, description, or source path"
            style={{ flex: 1, minWidth: 200, padding: "6px 10px", background: "var(--bg-0)", border: "1px solid var(--border)", color: "var(--fg-0)", fontFamily: "var(--font-mono)" }}
          />
          <select
            value={collectionFilter}
            onChange={e => { setCollectionFilter(e.target.value); setSubCollectionFilter(""); }}
            style={{ padding: "6px 10px", background: "var(--bg-0)", border: "1px solid var(--border)", color: "var(--fg-0)", fontFamily: "var(--font-mono)", minWidth: 180 }}
            title="collection filter"
          >
            <option value="">// all collections ({sources.length})</option>
            {collectionsInData.map((c) => {
              const apiCount = categoryByName.get(c.name)?.source_count;
              const liveCount = c.count;
              const display = apiCount !== undefined && apiCount !== liveCount
                ? `${liveCount} (+${apiCount - liveCount} in api)`
                : liveCount;
              return (
                <option key={c.name} value={c.name}>
                  {c.name} ({display})
                </option>
              );
            })}
          </select>
          <select
            value={subCollectionFilter}
            onChange={e => setSubCollectionFilter(e.target.value)}
            style={{ padding: "6px 10px", background: "var(--bg-0)", border: "1px solid var(--border)", color: "var(--fg-0)", fontFamily: "var(--font-mono)", minWidth: 150 }}
            title="subfolder filter"
            disabled={!collectionFilter}
          >
            <option value="">// all subfolders</option>
            <option value="root">(no subfolder)</option>
            {subfolderOptions.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </div>
        {filtered.length === 0 ? (
          <EmptyState icon={<Database size={32}/>} title="no knowledge sources yet">
            {sources.length === 0
              ? <span>Click <b>import .md</b> to upload Markdown, or <b>auto-import</b> to sync assets/knowledge/*.md</span>
              : <span>No matches for "{filter}"</span>}
          </EmptyState>
        ) : (
          <DataTable
            columns={[
              { key: "name", label: "Name", sortable: true, render: (r: any) => <b>{r.name}</b> },
              { key: "collection", label: "Collection", width: 200, sortable: true, render: (r: any) => {
                  const col = r.collection || null;
                  const sub = r.subfolder || null;
                  return (
                    <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
                      {col ? <span style={{ fontSize: 11, padding: "2px 6px", background: "var(--bg-1)", border: "1px solid var(--border)", borderRadius: 4, color: "var(--amber)", alignSelf: "flex-start" }}>{col}</span>
                            : <span style={{ color: "var(--fg-2)" }}>—</span>}
                      {sub && <span style={{ fontSize: 10, color: "var(--fg-2)", paddingLeft: 4 }}>└ {sub}</span>}
                    </div>
                  );
                } },
              { key: "desc", label: "Description", sortable: true, render: (r: any) => <span style={{ color: "var(--fg-1)" }}>{(r.description || "—").slice(0, 80)}</span> },
              { key: "src", label: "Source", sortable: true, render: (r: any) => <code style={{ fontSize: 11 }}>{(r.source_path || r.source_type || "—").slice(0, 50)}</code> },
              { key: "size", label: "Size", sortable: true, render: (r: any) => <span>{Math.round(((r.content?.length) || 0) / 1024)} KB</span> },
              { key: "actions", label: "", width: 120, render: (r: any) => (
                  <div style={{ display: "flex", gap: 4, justifyContent: "flex-end" }}>
                    <Button label="edit" variant="ghost" onClick={() => { openEdit(r); }}>
                      <Pencil size={11}/>
                    </Button>
                    <Button label="delete" variant="ghost" onClick={() => { setConfirmDelete(r); }}>
                      <Trash2 size={11}/>
                    </Button>
                  </div>
                ) },
            ]}
            rows={filtered}
            rowKey={(r: any) => r.id}
            selectable
            selectedKeys={selectedIds}
            onSelectionChange={(keys) => setSelectedIds(keys as string[])}
            onRowClick={(r: any) => setExpandedId(expandedId === r.id ? null : Number(r.id))}
          />
        )}
      </Panel>

      {expanded && (
        <Panel title={`// preview: ${expanded.name}`}>
          <pre style={{ whiteSpace: "pre-wrap", fontSize: 11, maxHeight: 400, overflow: "auto", padding: 8, background: "var(--bg-0)", border: "1px solid var(--border)" }}>
            {((expanded as any).content || "(no content)").slice(0, 8000)}
          </pre>
        </Panel>
      )}

      {/* P29: Edit modal */}
      <Modal open={editTarget !== null} onClose={() => setEditTarget(null)} title={`edit: ${editTarget?.name ?? ""}`} size="lg"
        actions={
          <>
            <Button label="cancel" variant="ghost" onClick={() => setEditTarget(null)}>cancel</Button>
            <Button label="save" variant="primary" onClick={onSaveEdit} disabled={busy || !editForm.name}>
              <Save size={12}/> save
            </Button>
          </>
        }>
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <TextInput label="name *" value={editForm.name} onChange={(v) => setEditForm({ ...editForm, name: v })} required />
          <TextInput label="description" value={editForm.description} onChange={(v) => setEditForm({ ...editForm, description: v })} />
          <Selectbox label="collection" value={editForm.category_id} onChange={(v) => setEditForm({ ...editForm, category_id: v })} options={catOptions} />
          <TextArea label="content" value={editForm.content} onChange={(v) => setEditForm({ ...editForm, content: v })} rows={12} />
        </div>
      </Modal>

      {/* P29: Create modal */}
      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="create new knowledge entry" size="lg"
        actions={
          <>
            <Button label="cancel" variant="ghost" onClick={() => setCreateOpen(false)}>cancel</Button>
            <Button label="create" variant="primary" onClick={onCreate} disabled={busy || !createForm.name}>
              <Save size={12}/> create
            </Button>
          </>
        }>
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <TextInput label="name *" value={createForm.name} onChange={(v) => setCreateForm({ ...createForm, name: v })} required />
          <TextInput label="description" value={createForm.description} onChange={(v) => setCreateForm({ ...createForm, description: v })} />
          <Selectbox label="collection" value={createForm.category_id} onChange={(v) => setCreateForm({ ...createForm, category_id: v })} options={catOptions} />
          <TextArea label="content" value={createForm.content} onChange={(v) => setCreateForm({ ...createForm, content: v })} rows={12} />
        </div>
      </Modal>

      <ConfirmDialog
        open={!!confirmDelete}
        onCancel={() => setConfirmDelete(null)}
        onConfirm={onDelete}
        title="delete knowledge source?"
        message={confirmDelete ? `"${confirmDelete.name}" will be permanently deleted` : ""}
        variant="danger"
      />
    </Page>
  );
}


export default function KnowledgePage() {
  return (
    <ProtectedPage>
      <InnerKnowledgePage />
    </ProtectedPage>
  );
}