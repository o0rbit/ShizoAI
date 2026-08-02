"use client";
import { Fragment, useEffect, useMemo, useState } from "react";
import { Page, ErrBanner, Panel } from "@/components/Page";
import { Button, DataTable, ConfirmDialog, useToast, ToastContainer, EmptyState } from "@/lib/ui";
import { useT } from "@/lib/i18n";
import {
  listTools, listToolCategories, listMCPServers,
  createTool, updateTool, disableTool, enableTool, deleteTool,
  getAuthStatus, type Tool, type MCPServer, type ToolCategory,
} from "@/lib/api";
import { Plus, Trash2, Save, Wrench, RefreshCw, Power, PowerOff } from "lucide-react";
import { CreateToolModal, EditToolModal, ToggleConfirmDialog } from "./ToolModals";
import { ProtectedPage } from "@/components/ProtectedPage";

type Tab = "native" | "awesome" | "mcphub";

function isNativeTool(name: string): boolean {
  const NATIVE = new Set([
    "SerperDevTool","ScrapeWebsiteTool","BrowserbaseLoadTool","CodeInterpreterTool",
    "DirectoryReadTool","DirectorySearchTool","FileReadTool","FileWriterTool",
    "GithubSearchTool","PGSearchTool","VisionTool","WebRagTool",
    "ScrapeElementFromWebsiteTool","TXTSearchTool","JSONSearchTool","MDXSearchTool",
    "PDFSearchTool","CSVSearchTool","DOCXSearchTool","XMLSearchTool",
    "BedrockInvokeModelTool","BedrockKBRetrieverTool","BrowserTool","ComposioTool",
    "DALL-E Tool","FirecrawlSearchTool","FirecrawlScrapeWebsiteTool","MySQLSearchTool",
    "NL2SQLTool","PatronusTools","QASearchTool","RagTool","MultiOnTool",
    "OxylabsUniversalScraperTool","ScrapeGraphScraperTool","SearxngSearchTool",
    "SerplyJobSearchTool","SerplyNewsSearchTool","SerplyScholarSearchTool",
    "SerplyShoppingSearchTool","SnowflakeSearchTool","SpiderTool","TavilySearchTool",
    "TavilySearchResults","VectorDB","WeaviateVectorSearchTool","WebsiteSearchTool",
    "YahooFinanceNewsTool","YouTubeChannelSearchTool","YouTubeVideoSearchTool",
  ]);
  return NATIVE.has(name);
}

function isMCPTool(name: string): boolean {
  if (!name) return false;
  return name.startsWith("mcp__") || name.toLowerCase().includes("mcp_");
}

function InnerToolsPage() {
  const [tools, setTools] = useState<Tool[]>([]);
  const [toolCategories, setToolCategories] = useState<ToolCategory[]>([]);
  const [mcpServers, setMcpServers] = useState<MCPServer[]>([]);
  const [search, setSearch] = useState("");
  const [tab, setTab] = useState<Tab>("native");
  const [categoryFilter, setCategoryFilter] = useState<string>("__all__");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const { toasts, push, dismiss } = useToast();

  const [authed, setAuthed] = useState<boolean | null>(null);
  const [loaded, setLoaded] = useState(false);

  // P29: Create/Edit/Toggle state
  const [createOpen, setCreateOpen] = useState(false);
  const [editTool, setEditTool] = useState<any | null>(null);
  const [confirmToggle, setConfirmToggle] = useState<any | null>(null);
  const [toolForm, setToolForm] = useState({
    name: "", description: "", code: "", category: "general", parameters: "{}",
  });
  const [selectedToolIds, setSelectedToolIds] = useState<string[]>([]);

  // P32: Bulk actions
  async function bulkToggleTools(active: boolean) {
    if (selectedToolIds.length === 0) return;
    setBusy(true);
    let ok = 0, err = 0;
    for (const id of selectedToolIds) {
      try {
        if (active) await enableTool(id);
        else await disableTool(id);
        ok++;
      } catch { err++; }
    }
    push(`Bulk ${active ? "enable" : "disable"}: ${ok} ok, ${err} failed`, err > 0 ? "error" : "success");
    setSelectedToolIds([]);
    await refresh();
    setBusy(false);
  }

  async function bulkDeleteTools() {
    if (selectedToolIds.length === 0) return;
    if (!confirm(`Delete ${selectedToolIds.length} tools? This cannot be undone.`)) return;
    setBusy(true);
    let ok = 0, err = 0;
    for (const id of selectedToolIds) {
      try {
        await deleteTool(id);
        ok++;
      } catch { err++; }
    }
    push(`Bulk delete: ${ok} ok, ${err} failed`, err > 0 ? "error" : "success");
    setSelectedToolIds([]);
    await refresh();
    setBusy(false);
  }

  async function refresh() {
    setBusy(true);
    setErr(null);
    try {
      let t: any[] = [];
      let cats: any[] = [];
      let mcp: any[] = [];
      let authOk = true;
      try {
        t = await listTools();
        setAuthed(true);
      } catch (e: any) {
        if (e?.status === 401) { authOk = false; setAuthed(false); }
      }
      try { cats = await listToolCategories(); } catch {}
      try { mcp = await listMCPServers(); } catch {}
      setTools(t || []);
      setToolCategories(cats || []);
      setMcpServers(mcp || []);
      if (!authOk) { setTools([]); setToolCategories([]); setMcpServers([]); }
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
    setLoaded(true);
  }

  useEffect(() => { refresh(); }, []);

  // P29: Create handler
  async function handleCreateTool() {
    try {
      setBusy(true);
      const params = toolForm.parameters ? JSON.parse(toolForm.parameters) : {};
      await createTool({
        name: toolForm.name, description: toolForm.description,
        code: toolForm.code, category: toolForm.category,
        parameters: params, is_active: true,
      });
      push(`Tool '${toolForm.name}' created`, "success");
      setCreateOpen(false);
      setToolForm({ name: "", description: "", code: "", category: "general", parameters: "{}" });
      await refresh();
    } catch (e: any) { push(`Create failed: ${e?.message || e}`, "error"); }
    setBusy(false);
  }

  // P29: Save edit handler
  async function handleSaveTool() {
    if (!editTool) return;
    try {
      setBusy(true);
      const params = toolForm.parameters ? JSON.parse(toolForm.parameters) : {};
      await updateTool(editTool.id, {
        name: toolForm.name, description: toolForm.description,
        code: toolForm.code, category: toolForm.category, parameters: params,
      });
      push(`Tool '${toolForm.name}' updated`, "success");
      setEditTool(null);
      await refresh();
    } catch (e: any) { push(`Update failed: ${e?.message || e}`, "error"); }
    setBusy(false);
  }

  // P29: Toggle enable/disable
  async function handleConfirmToggle() {
    if (!confirmToggle) return;
    try {
      setBusy(true);
      if (confirmToggle.is_active) await disableTool(confirmToggle.id);
      else await enableTool(confirmToggle.id);
      push(`Tool '${confirmToggle.name}' ${confirmToggle.is_active ? "disabled" : "enabled"}`, "success");
      setConfirmToggle(null);
      await refresh();
    } catch (e: any) { push(`Toggle failed: ${e?.message || e}`, "error"); }
    setBusy(false);
  }

  function openToolEdit(t: any) {
    setToolForm({
      name: t.name || "", description: t.description || "",
      code: t.code || "", category: t.category || "general",
      parameters: JSON.stringify(t.parameters || {}, null, 2),
    });
    setEditTool(t);
  }

  const buckets = useMemo(() => {
    const native = tools.filter(t => isNativeTool(t.name));
    const mcp = tools.filter(t => isMCPTool(t.name));
    const awesome = tools.filter(t => !isNativeTool(t.name) && !isMCPTool(t.name));
    return { native, awesome, mcp };
  }, [tools]);

  const tabs: { key: Tab; label: string; color: string; count: number }[] = [
    { key: "native", label: "native (built-in)", color: "var(--cyan)", count: buckets.native.length },
    { key: "awesome", label: "awesome (custom)", color: "var(--amber)", count: buckets.awesome.length },
    { key: "mcphub", label: "mcp hub", color: "var(--green)", count: buckets.mcp.length + mcpServers.length },
  ];

  const visibleTools = useMemo(() => {
    let arr = tab === "mcphub" ? buckets.mcp : tab === "awesome" ? buckets.awesome : buckets.native;
    if (categoryFilter !== "__all__" && categoryFilter !== "__none__") {
      const cat = toolCategories.find((c: ToolCategory) => String(c.id) === String(categoryFilter));
      if (cat) arr = arr.filter(t => (t.category || "") === cat.name);
    } else if (categoryFilter === "__none__") {
      arr = arr.filter(t => !t.category);
    }
    if (!search.trim()) return arr;
    const s = search.toLowerCase();
    return arr.filter(t =>
      (t.name || "").toLowerCase().includes(s) ||
      (t.description || "").toLowerCase().includes(s)
    );
  }, [buckets, tab, toolCategories, categoryFilter, search]);

  return (
    <Page
      title="tools"
      subtitle="native + awesome + mcp hub"
      status={busy ? "busy" : (loaded ? "ok" : "busy")}
      statusText={busy ? "syncing" : (loaded ? `${tools.length} tools` : "loading...")}
      actions={
        <Fragment>
          <Button label="+ new tool" variant="primary"
            onClick={() => {
              setToolForm({ name: "", description: "", code: "", category: "general", parameters: "{}" });
              setCreateOpen(true);
            }}
            disabled={busy}>
            <Plus size={12}/> new tool
          </Button>
          <Button label="↻ refresh" variant="ghost" onClick={refresh} disabled={busy}>
            <RefreshCw size={12}/> refresh
          </Button>
          {selectedToolIds.length > 0 && (
            <>
              <Button label="bulk enable" variant="primary" onClick={() => bulkToggleTools(true)} disabled={busy}>
                <Power size={12}/> enable ({selectedToolIds.length})
              </Button>
              <Button label="bulk disable" variant="danger" onClick={() => bulkToggleTools(false)} disabled={busy}>
                <PowerOff size={12}/> disable ({selectedToolIds.length})
              </Button>
              <Button label="bulk delete" variant="danger" onClick={bulkDeleteTools} disabled={busy}>
                <Trash2 size={12}/> delete ({selectedToolIds.length})
              </Button>
              <Button label="clear sel" variant="ghost" onClick={() => setSelectedToolIds([])} disabled={busy}>
                ✕ clear
              </Button>
            </>
          )}
        </Fragment>
      }
    >
      <ToastContainer toasts={toasts} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      {authed === false ? (
        <Panel title="// please log in">
          <div style={{ padding: 24, textAlign: "center" }}>
            <p style={{ color: "var(--fg-1)", marginBottom: 16 }}>You need to be logged in to view tools.</p>
            <a href="/login" className="btn btn-primary"
              style={{ display: "inline-block", padding: "8px 16px", background: "var(--cyan)", color: "var(--bg-0)", textDecoration: "none", borderRadius: 4 }}>
              → go to login
            </a>
          </div>
        </Panel>
      ) : (
        <Panel title={`// tools (${tools.length})`}>
          <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
            <input type="text" value={search} onChange={e => setSearch(e.target.value)}
              placeholder="// search tool name or description"
              style={{ flex: 1, padding: "6px 10px", background: "var(--bg-0)", border: "1px solid var(--border)", color: "var(--fg-0)", fontFamily: "var(--font-mono)" }} />
            <select value={categoryFilter} onChange={e => setCategoryFilter(e.target.value)}
              style={{ padding: "6px 10px", background: "var(--bg-0)", border: "1px solid var(--border)", color: "var(--fg-0)", fontFamily: "var(--font-mono)", minWidth: 280 }}
              title="category filter">
              <option value="__all__">// all categories ({tools.length})</option>
              {toolCategories.map((c: ToolCategory) => (
                <option key={c.id} value={String(c.id)}>
                  {c.name} ({tools.filter((t: any) => (t.category || "") === c.name).length})
                </option>
              ))}
              {tools.filter((t: any) => !t.category).length > 0 && (
                <option value="__none__">uncategorized ({tools.filter((t: any) => !t.category).length})</option>
              )}
            </select>
          </div>

          {visibleTools.length === 0 ? (
            <EmptyState
              title={search ? "// no tools match the search" : `// no ${tab} tools yet`}
              action={search ? { label: "✕ clear search", onClick: () => setSearch("") } : undefined}
            />
          ) : (
            <DataTable<any>
              rows={visibleTools}
              rowKey={(r) => String(r.id)}
              maxHeight={680}
              pageSize={25}
              compact
              selectable
              selectedKeys={selectedToolIds}
              onSelectionChange={(keys) => setSelectedToolIds(keys as string[])}
              caption={`${visibleTools.length} ${tab} tools · click row to edit · ${selectedToolIds.length} selected`}
              columns={[
                { key: "name", label: "Name", sortable: true, width: "20%",
                  render: (t) => (
                    <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                      <Wrench size={11} style={{ color: "var(--cyan)" }} />
                      <span style={{ color: "var(--fg-0)" }}>{t.name}</span>
                    </div>
                  ),
                  sortFn: (a, b) => String(a.name).localeCompare(String(b.name)),
                },
                { key: "description", label: "Description", sortable: true, width: "32%",
                  render: (t) => (
                    <span style={{ color: "var(--fg-1)", fontSize: 11, display: "block", maxWidth: 400, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={t.description}>
                      {t.description || <span style={{ color: "var(--fg-2)" }}>—</span>}
                    </span>
                  ),
                },
                { key: "category", label: "Category", sortable: true, width: "16%",
                  render: (t) => (
                    <code style={{ fontSize: 11, padding: "2px 6px", background: "var(--bg-1)", border: "1px solid var(--border)", borderRadius: 4 }}>
                      {t.category || "—"}
                    </code>
                  ),
                },
                { key: "status", label: "Status", sortable: true, width: "8%",
                  render: (t) => (
                    <span style={{ color: t.is_active ? "var(--green)" : "var(--fg-2)" }}>
                      {t.is_active ? "enabled" : "disabled"}
                    </span>
                  ),
                  sortFn: (a, b) => Number(b.is_active) - Number(a.is_active),
                },
                { key: "actions", label: "Actions", width: "24%", align: "right",
                  render: (t) => (
                    <div style={{ display: "flex", gap: 4, justifyContent: "flex-end" }}>
                      <Button label="edit" variant="ghost" onClick={() => openToolEdit(t)}>
                        <Wrench size={11}/> edit
                      </Button>
                      <Button label={t.is_active ? "disable" : "enable"}
                        variant={t.is_active ? "danger" : "primary"}
                        onClick={() => setConfirmToggle(t)}>
                        <Power size={11}/> {t.is_active ? "disable" : "enable"}
                      </Button>
                    </div>
                  ),
                },
              ]}
              onRowClick={(row) => openToolEdit(row)}
            />
          )}
        </Panel>
      )}

      {/* P29: Create/Edit/Toggle modals */}
      <CreateToolModal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        onSubmit={handleCreateTool}
        form={toolForm}
        setForm={setToolForm}
        toolCategories={toolCategories}
        busy={busy}
      />
      <EditToolModal
        open={editTool !== null}
        onClose={() => setEditTool(null)}
        onSubmit={handleSaveTool}
        editTool={editTool}
        form={toolForm}
        setForm={setToolForm}
        toolCategories={toolCategories}
        busy={busy}
      />
      <ToggleConfirmDialog
        confirmToggle={confirmToggle}
        onCancel={() => setConfirmToggle(null)}
        onConfirm={handleConfirmToggle}
      />
    </Page>
  );
}


export default function ToolsPage() {
  return (
    <ProtectedPage>
      <InnerToolsPage />
    </ProtectedPage>
  );
}