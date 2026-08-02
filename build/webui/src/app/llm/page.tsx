"use client";
import { Fragment, useEffect, useMemo, useState } from "react";
import { Page, ErrBanner, Panel } from "@/components/Page";
import { Button, DataTable, Modal, TextInput, TextArea, Selectbox, useToast, ToastContainer, EmptyState } from "@/lib/ui";
import { useT } from "@/lib/i18n";
import {
  listLLMProviders, createLLMProvider, updateLLMProvider, deleteLLMProvider,
  testLLMProvider, refreshLLMProviders, syncLLMProviders,
  listOAuthProviders, getOAuthProvider, startPKCEFlow, exchangePKCECode,
  listOAuthTokens, deleteOAuthToken,
  listLLMCatalog, listProviderSchema, getLLMUsage,
  type OAuthProviderConfig, type PKCEStart,
} from "@/lib/api";
import {
  Brain, RefreshCw, Download, Database, Save, Wrench, Power, PowerOff,
  Plus, Trash2, Pencil, Eye, EyeOff, FolderOpen, Link2, Link2Off, Check,
} from "lucide-react";
import { ProtectedPage } from "@/components/ProtectedPage";

// ── Provider Schema (streamlit-parity) ──────────────────────────────────────
// Mirrors shared/llm_providers.py PROVIDER_SPECS
const PROVIDER_DESCRIPTIONS: Record<string, string> = {
  Ollama: "Local Ollama server",
  "Ollama Cloud": "Ollama Cloud API",
  vLLM: "Local vLLM server",
  Unsloth: "Local Unsloth/llama-server",
  "LM Studio": "LM Studio local server",
  OpenAI: "OpenAI API & OAuth (GPT-4, GPT-4o, etc.)",
  Anthropic: "Anthropic API & OAuth (Claude 3.5, etc.)",
  Groq: "Groq API & OAuth (fast inference)",
  OpenRouter: "OpenRouter & OAuth (multi-provider gateway)",
  "Google Studio": "Google AI Studio & OAuth (Gemini)",
  "Vertex AI": "Google Cloud Vertex AI & OAuth",
  DeepSeek: "DeepSeek API & OAuth",
  xAI: "xAI Grok API & OAuth",
  Cursor: "Cursor API",
};

function defaultForm() {
  return {
    name: "",
    kind: "openai",
    model: "",
    api_key: "",
    base_url: "",
    extra_config: "",
    is_active: true,
  };
}

function InnerLLMPage() {
  const [providers, setProviders] = useState<any[]>([]);
  const [catalog, setCatalog] = useState<{ catalog: Record<string, string[]>; total_models: number; providers_with_models: number }>({
    catalog: {}, total_models: 0, providers_with_models: 0,
  });
  const [schema, setSchema] = useState<any[]>([]);
  const [usage, setUsage] = useState<{ usage: any[]; totals: any }>({ usage: [], totals: {} });
  const [oauthProviders, setOauthProviders] = useState<OAuthProviderConfig[]>([]);
  const [selectedProvider, setSelectedProvider] = useState<string | null>(null);
  const [filter, setFilter] = useState("");
  const [createOpen, setCreateOpen] = useState(false);
  const [editTarget, setEditTarget] = useState<any | null>(null);
  const [confirmDelete, setConfirmDelete] = useState<any | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [form, setForm] = useState(defaultForm());
  const [showApiKey, setShowApiKey] = useState<Record<string, boolean>>({});
  const [editApiKey, setEditApiKey] = useState<Record<string, string>>({});
  const [editHost, setEditHost] = useState<Record<string, string>>({});
  const [deviceFlow, setDeviceFlow] = useState<any | null>(null);
  const [pkceFlow, setPkceFlow] = useState<any | null>(null);
  const [modelFilter, setModelFilter] = useState<string>("All");
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  useEffect(() => { refresh(); }, []);

  async function refresh() {
    setBusy(true); setErr(null);
    try {
      const [p, oauth, cat, sch, usg] = await Promise.all([
        listLLMProviders().catch(() => []),
        listOAuthProviders().catch(() => ({ providers: [] as any[] })),
        listLLMCatalog().catch(() => ({ catalog: {}, total_models: 0, providers_with_models: 0 } as any)),
        listProviderSchema().catch(() => ({ providers: [] as any[] } as any)),
        getLLMUsage().catch(() => ({ usage: [], totals: {} } as any)),
      ]);
      setProviders(p || []);
      setOauthProviders((oauth as any)?.providers || []);
      setCatalog(cat as any);
      setSchema((sch as any)?.providers || []);
      setUsage(usg as any);
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }

  async function refreshCatalog() {
    push("Scanning all providers for models...", "info");
    setBusy(true);
    try {
      await refreshLLMProviders();
      const c = await listLLMCatalog();
      setCatalog(c as any);
      push(`Found ${(c as any).total_models} models from ${(c as any).providers_with_models} providers`, "success");
      await refresh();
    } catch (e: any) { push(`Refresh failed: ${e?.message || e}`, "error"); }
    setBusy(false);
  }

  async function syncConfig() {
    setBusy(true);
    try {
      await syncLLMProviders();
      push("Config synced to database", "success");
      await refresh();
    } catch (e: any) { push(`Sync failed: ${e?.message || e}`, "error"); }
    setBusy(false);
  }

  async function exportConfig() {
    const data = JSON.stringify({ providers, catalog, schema, usage }, null, 2);
    const blob = new Blob([data], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `llm-config-${new Date().toISOString().slice(0,10)}.json`;
    link.click();
    URL.revokeObjectURL(url);
    push(`Exported config`, "success");
  }

  async function doCreate() {
    try {
      setBusy(true);
      let params: any = {};
      if (form.extra_config) {
        try { params = JSON.parse(form.extra_config); } catch {}
      }
      await createLLMProvider({
        name: form.name,
        provider_type: form.kind,
        api_base: form.base_url,
        model: form.model,
        api_key: form.api_key,
        parameters: params,
        is_active: form.is_active,
      });
      push(`Created ${form.name}`, "success");
      setCreateOpen(false); setForm(defaultForm()); await refresh();
    } catch (e: any) { push(`Create failed: ${e?.message || e}`, "error"); }
    setBusy(false);
  }

  async function doSave() {
    if (!editTarget) return;
    try {
      setBusy(true);
      let params: any = {};
      if (form.extra_config) { try { params = JSON.parse(form.extra_config); } catch {} }
      await updateLLMProvider(editTarget.id, {
        name: form.name,
        provider_type: form.kind,
        api_base: form.base_url,
        model: form.model,
        api_key: form.api_key,
        parameters: params,
        is_active: form.is_active,
      });
      push(`Updated ${editTarget.name}`, "success");
      setEditTarget(null); await refresh();
    } catch (e: any) { push(`Update failed: ${e?.message || e}`, "error"); }
    setBusy(false);
  }

  async function doDelete() {
    if (!confirmDelete) return;
    try {
      setBusy(true);
      await deleteLLMProvider(confirmDelete.id);
      push(`Deleted ${confirmDelete.name}`, "success");
      setConfirmDelete(null); await refresh();
    } catch (e: any) { push(`Delete failed: ${e?.message || e}`, "error"); }
    setBusy(false);
  }

  async function doTest(p: any) {
    try {
      setBusy(true);
      const result = await testLLMProvider(p.id);
      push(`Test ${p.name}: ${(result as any).ok ? 'OK' : 'FAILED'} — ${(result as any).error || (result as any).latency_ms + 'ms'}`, (result as any).ok ? "success" : "error");
    } catch (e: any) { push(`Test failed: ${e?.message || e}`, "error"); }
    setBusy(false);
  }

  function openEdit(p: any) {
    setForm({
      name: p.name || "",
      kind: p.provider_type || "openai",
      model: p.model || p.default_model || "",
      api_key: "",
      base_url: p.api_base || "",
      extra_config: p.parameters ? JSON.stringify(p.parameters, null, 2) : "",
      is_active: p.is_active ?? true,
    });
    setEditTarget(p);
  }

  // OAuth flows
  async function startOAuthDeviceFlow(providerId: string) {
    try {
      const cfg = oauthProviders.find(p => p.provider_id === providerId);
      const start = await (await import("@/lib/api")).startDeviceFlow(providerId, cfg?.has_client_id ? undefined : "");
      setDeviceFlow({ provider: providerId, start, status: null, countdown: start.expires_in });
    } catch (e: any) { push(`OAuth failed: ${e?.message || e}`, "error"); }
  }

  async function startOAuthPKCE(providerId: string) {
    try {
      const cfg = oauthProviders.find(p => p.provider_id === providerId);
      const pkce = await startPKCEFlow(providerId, cfg?.has_client_id ? undefined : "");
      setPkceFlow({ provider: providerId, pkce, pastedCode: "", error: null, success: false });
    } catch (e: any) { push(`PKCE failed: ${e?.message || e}`, "error"); }
  }

  async function disconnectOAuth(providerId: string) {
    try {
      await deleteOAuthToken(providerId);
      push(`OAuth disconnected for ${providerId}`, "success");
      await refresh();
    } catch (e: any) { push(`Disconnect failed: ${e?.message || e}`, "error"); }
  }

  async function submitPKCECode() {
    if (!pkceFlow || !pkceFlow.pkce || !pkceFlow.pastedCode.trim()) return;
    try {
      const result = await exchangePKCECode(
        pkceFlow.provider, pkceFlow.pastedCode.trim(),
        pkceFlow.pkce.state, pkceFlow.pkce.code_verifier, pkceFlow.pkce.state,
      );
      if ((result as any).ok) {
        setPkceFlow((prev: any) => prev ? { ...prev, success: true } : null);
        push(`${pkceFlow.provider} authorized`, "success");
        await refresh();
      } else {
        setPkceFlow((prev: any) => prev ? { ...prev, error: (result as any).error || 'Exchange failed' } : null);
      }
    } catch (e: any) {
      setPkceFlow((prev: any) => prev ? { ...prev, error: String(e?.message || e) } : null);
    }
  }

  async function cancelDeviceFlowFor() {
    if (!deviceFlow) return;
    try {
      await (await import("@/lib/api")).cancelDeviceFlow(deviceFlow.provider);
      setDeviceFlow(null);
      push("Device flow cancelled", "info");
    } catch (e: any) { push(`Cancel failed: ${e?.message || e}`, "error"); }
  }

  // ── Filter providers ──
  const filteredSchema = useMemo(() => {
    if (!filter.trim()) return schema;
    const q = filter.toLowerCase();
    return schema.filter(p =>
      p.name.toLowerCase().includes(q) ||
      (p.kind || "").toLowerCase().includes(q)
    );
  }, [schema, filter]);

  const selectedSchema = useMemo(
    () => schema.find((s: any) => s.name === selectedProvider) || null,
    [schema, selectedProvider]
  );

  const sortedCatalogKeys = useMemo(
    () => Object.keys(catalog.catalog || {}).sort(),
    [catalog]
  );

  const filteredCatalog = useMemo(() => {
    if (!catalog.catalog) return {};
    if (modelFilter === "All") return catalog.catalog;
    return { [modelFilter]: catalog.catalog[modelFilter] || [] };
  }, [catalog, modelFilter]);

  return (
    <Page
      title="LLM Providers & Models"
      subtitle={`streamlit parity: ${providers.length} providers · ${catalog.total_models} models · ${oauthProviders.filter(p => p.is_connected).length} OAuth connected`}
      status={busy ? "busy" : "ok"}
      statusText={busy ? "syncing" : `${providers.length} providers`}
      actions={
        <Fragment>
          <Button label="refresh" variant="ghost" onClick={refresh} disabled={busy}><RefreshCw size={12}/> refresh</Button>
          <Button label="sync" variant="ghost" onClick={syncConfig} disabled={busy}><Database size={12}/> sync to db</Button>
          <Button label="export" variant="ghost" onClick={exportConfig} disabled={busy}><Download size={12}/> export config</Button>
          <Button label="+ new" variant="primary" onClick={() => { setForm(defaultForm()); setCreateOpen(true); }} disabled={busy}><Plus size={12}/> new</Button>
        </Fragment>
      }
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      {/* ── Action Bar: Refresh Models ── */}
      <Panel title="// 🔄 Model Discovery">
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <Button label="refresh models" variant="primary" onClick={refreshCatalog} disabled={busy}>
            <RefreshCw size={12}/> Refresh Models (scan all providers)
          </Button>
          <span style={{ color: "var(--fg-2)", fontSize: 11 }}>
            Discovers live models from Ollama / vLLM / Unsloth / OpenRouter / LM Studio / etc.
          </span>
        </div>
      </Panel>

      {/* ── Usage Counters ── */}
      <Panel title={`// Usage Counters (${usage.usage?.length || 0} rows)`}>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 8, marginBottom: 12 }}>
          {[
            { label: "LLM Requests", value: usage.totals?.requests || 0 },
            { label: "Prompt Tokens", value: usage.totals?.prompt_tokens || 0 },
            { label: "Completion Tokens", value: usage.totals?.completion_tokens || 0 },
            { label: "Total Tokens", value: usage.totals?.total_tokens || 0 },
          ].map(m => (
            <div key={m.label} style={{ padding: 12, background: "var(--bg-1)", border: "1px solid var(--border)" }}>
              <div style={{ color: "var(--fg-2)", fontSize: 10, marginBottom: 4 }}>{m.label}</div>
              <div style={{ color: "var(--cyan)", fontSize: 24, fontWeight: 700 }}>{m.value.toLocaleString()}</div>
            </div>
          ))}
        </div>
        {(usage.usage?.length || 0) > 0 ? (
          <DataTable
            rows={usage.usage}
            rowKey={(r: any) => `${r.provider}:${r.model}`}
            columns={[
              { key: "provider", sortable: true, label: "Provider", width: "15%" },
              { key: "model", sortable: true, label: "Model", width: "20%" },
              { key: "requests", label: "Requests", sortable: true, width: "10%", render: (r: any) => r.requests?.toLocaleString() || "0" },
              { key: "prompt_tokens", label: "Prompt Tokens", sortable: true, width: "15%", render: (r: any) => r.prompt_tokens?.toLocaleString() || "0" },
              { key: "completion_tokens", label: "Completion Tokens", sortable: true, width: "15%", render: (r: any) => r.completion_tokens?.toLocaleString() || "0" },
              { key: "total_tokens", label: "Total Tokens", sortable: true, width: "15%", render: (r: any) => r.total_tokens?.toLocaleString() || "0" },
              { key: "events", label: "Events", width: "10%", render: (r: any) => r.events?.toLocaleString() || "0" },
            ]}
            pageSize={10}
          />
        ) : (
          <div style={{ color: "var(--fg-2)", fontSize: 11, padding: 8 }}>
            No recorded LLM usage yet. Counters fill during Kickoff runs.
          </div>
        )}
      </Panel>

      {/* ── OAuth providers panel ── */}
      {oauthProviders.length > 0 && (
        <Panel title={`// OAuth providers (${oauthProviders.length})`}>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: 8 }}>
            {oauthProviders.map(p => (
              <div key={p.provider_id} style={{ border: "1px solid var(--border)", padding: 10, background: "var(--bg-1)" }}>
                <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 6 }}>
                  <Brain size={14} style={{ color: "var(--cyan)" }} />
                  <strong style={{ color: "var(--fg-0)" }}>{p.display_name}</strong>
                  <span style={{ marginLeft: "auto", fontSize: 10, padding: "2px 6px", borderRadius: 3, background: p.is_connected ? "var(--green)" : "var(--bg-0)", color: p.is_connected ? "var(--bg-0)" : "var(--fg-2)" }}>
                    {p.is_connected ? "✓ connected" : "○ disconnected"}
                  </span>
                </div>
                <div style={{ fontSize: 10, color: "var(--fg-2)", marginBottom: 6 }}>
                  {p.flow_type === "browser_redirect_pkce" ? "Browser PKCE" : "Device Code"}
                </div>
                {p.is_connected ? (
                  <Button label="disconnect" variant="danger" onClick={() => disconnectOAuth(p.provider_id)}><Link2Off size={11}/> disconnect</Button>
                ) : (
                  <Button label="connect" variant="primary" onClick={() => p.flow_type === "browser_redirect_pkce" ? startOAuthPKCE(p.provider_id) : startOAuthDeviceFlow(p.provider_id)}><Link2 size={11}/> connect</Button>
                )}
              </div>
            ))}
          </div>
        </Panel>
      )}

      {/* ── Provider Status Grid (streamlit-style) ── */}
      <Panel title={`// Provider Status (${filteredSchema.length}/${schema.length})`}>
        <input
          type="text"
          value={filter}
          onChange={e => setFilter(e.target.value)}
          placeholder="// filter providers..."
          style={{ width: "100%", marginBottom: 8, padding: "6px 10px", background: "var(--bg-0)", border: "1px solid var(--border)", color: "var(--fg-0)", fontFamily: "var(--font-mono)" }}
        />
        <DataTable
          rows={filteredSchema}
          rowKey={(s: any) => s.name}
          columns={[
            { key: "name", label: "Provider", width: "15%", render: (s: any) => <b style={{ color: "var(--cyan)" }}>{s.name}</b> },
            { key: "kind", label: "Kind", width: "10%", render: (s: any) => <span style={{ fontSize: 10, padding: "1px 5px", background: "var(--bg-1)", border: "1px solid var(--border)", borderRadius: 3 }}>{s.kind}</span> },
            { key: "description", label: "Description", width: "30%", render: (s: any) => <span style={{ fontSize: 11, color: "var(--fg-1)" }}>{PROVIDER_DESCRIPTIONS[s.name] || s.description || "—"}</span> },
            { key: "enabled", label: "Enabled", width: "8%", render: (s: any) => <span style={{ color: s.configured ? "var(--green)" : "var(--red)" }}>{s.configured ? "✅" : "❌"}</span> },
            { key: "auth", label: "Auth", width: "10%", render: (s: any) => {
                if (!s.oauth_capable) return <span style={{ color: "var(--fg-2)" }}>—</span>;
                if (s.oauth_valid) return <span style={{ color: "var(--green)" }}>🔐 OAuth</span>;
                if (s.oauth_configured) return <span style={{ color: "var(--amber)" }}>🔐⏰ expired</span>;
                return <span style={{ color: "var(--fg-2)" }}>🔐—</span>;
              }
            },
            { key: "configured", label: "Configured", width: "10%", render: (s: any) => s.configured ? <span style={{ color: "var(--green)" }}>✅</span> : <span style={{ color: "var(--amber)" }}>⚠️</span> },
            { key: "models", label: "Models", width: "8%", render: (s: any) => {
                const n = (catalog.catalog?.[s.name] || []).length;
                return <span style={{ color: n > 0 ? "var(--cyan)" : "var(--fg-2)", fontWeight: 600 }}>{n}</span>;
              }
            },
            { key: "actions", label: "", width: "9%", align: "right", render: (s: any) => (
                <Button label="select" variant="ghost" onClick={() => setSelectedProvider(s.name === selectedProvider ? null : s.name)}>
                  <Eye size={11}/> {selectedProvider === s.name ? "hide" : "select"}
                </Button>
              )
            },
          ]}
          onRowClick={(s: any) => setSelectedProvider(s.name === selectedProvider ? null : s.name)}
        />
      </Panel>

      {/* ── Selected Provider Detail (streamlit-style) ── */}
      {selectedSchema && (
        <Panel title={`// 🔧 ${selectedSchema.name} — Detail`}>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 2fr", gap: 12 }}>
            {/* Left column: API key + OAuth + Settings + Save */}
            <div>
              <div style={{ marginBottom: 12 }}>
                <span style={{ color: "var(--fg-2)", fontSize: 10 }}>API Key</span>
                {selectedSchema.token_env.length > 0 ? (
                  <div style={{ marginTop: 4 }}>
                    <input
                      type={showApiKey[selectedSchema.name] ? "text" : "password"}
                      placeholder={`Enter ${selectedSchema.name} API key…`}
                      value={editApiKey[selectedSchema.name] || ""}
                      onChange={e => setEditApiKey(prev => ({ ...prev, [selectedSchema.name]: e.target.value }))}
                      style={{ width: "100%", padding: "6px 10px", background: "var(--bg-0)", border: "1px solid var(--border)", color: "var(--fg-0)", fontFamily: "var(--font-mono)" }}
                    />
                    <div style={{ display: "flex", gap: 6, marginTop: 4 }}>
                      <Button label="toggle" variant="ghost" onClick={() => setShowApiKey(prev => ({ ...prev, [selectedSchema.name]: !prev[selectedSchema.name] }))}>
                        {showApiKey[selectedSchema.name] ? <EyeOff size={10}/> : <Eye size={10}/>}
                      </Button>
                      <span style={{ fontSize: 10, color: "var(--fg-2)" }}>
                        {selectedSchema.api_key_set ? `✅ Set (env: ${selectedSchema.token_env[0]})` : "⚠️ Not set"}
                      </span>
                    </div>
                  </div>
                ) : (
                  <div style={{ fontSize: 11, color: "var(--fg-2)", padding: 4 }}>No API key required (local provider)</div>
                )}
              </div>

              {selectedSchema.host_env.length > 0 && (
                <div style={{ marginBottom: 12 }}>
                  <span style={{ color: "var(--fg-2)", fontSize: 10 }}>Host</span>
                  <input
                    type="text"
                    value={editHost[selectedSchema.name] || selectedSchema.default_host || ""}
                    onChange={e => setEditHost(prev => ({ ...prev, [selectedSchema.name]: e.target.value }))}
                    placeholder={selectedSchema.default_host}
                    style={{ width: "100%", marginTop: 4, padding: "6px 10px", background: "var(--bg-0)", border: "1px solid var(--border)", color: "var(--fg-0)", fontFamily: "var(--font-mono)" }}
                  />
                  <div style={{ fontSize: 10, color: "var(--fg-2)", marginTop: 4 }}>
                    {selectedSchema.host_set ? "✅ Set" : "⚠️ Default"} ({selectedSchema.default_host})
                  </div>
                </div>
              )}

              {selectedSchema.oauth_capable && (
                <div style={{ marginBottom: 12 }}>
                  <span style={{ color: "var(--fg-2)", fontSize: 10 }}>OAuth</span>
                  <div style={{ marginTop: 4 }}>
                    {selectedSchema.oauth_valid ? (
                      <Button label="disconnect" variant="danger" onClick={() => disconnectOAuth(selectedSchema.oauth_id!)}>
                        <Link2Off size={11}/> Disconnect
                      </Button>
                    ) : (
                      <Button label="connect" variant="primary" onClick={() => oauthProviders.find(p => p.provider_id === selectedSchema.oauth_id)?.flow_type === "browser_redirect_pkce" ? startOAuthPKCE(selectedSchema.oauth_id!) : startOAuthDeviceFlow(selectedSchema.oauth_id!)}>
                        <Link2 size={11}/> Login with {selectedSchema.name}
                      </Button>
                    )}
                  </div>
                </div>
              )}

              <Button label="save" variant="primary" onClick={syncConfig}>
                <Save size={11}/> Save Config
              </Button>
            </div>

            {/* Right column: Models + Settings */}
            <div>
              <div style={{ marginBottom: 12 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 6 }}>
                  <strong style={{ color: "var(--fg-0)", fontSize: 12 }}>Models</strong>
                  <span style={{ color: "var(--fg-2)", fontSize: 11 }}>({(catalog.catalog?.[selectedSchema.name] || []).length} discovered)</span>
                </div>
                {(catalog.catalog?.[selectedSchema.name] || []).length > 0 ? (
                  <div style={{ maxHeight: 200, overflow: "auto", background: "var(--bg-0)", border: "1px solid var(--border)", padding: 6 }}>
                    {(catalog.catalog?.[selectedSchema.name] || []).map((m: string) => (
                      <div key={m} style={{ fontSize: 11, padding: "2px 4px", fontFamily: "var(--font-mono)" }}>• {m}</div>
                    ))}
                  </div>
                ) : selectedSchema.default_models.length > 0 ? (
                  <div style={{ fontSize: 11, color: "var(--fg-2)" }}>Default models: {selectedSchema.default_models.join(", ")}</div>
                ) : (
                  <div style={{ fontSize: 11, color: "var(--fg-2)" }}>No models discovered. Click "Refresh Models" to scan.</div>
                )}
              </div>

              <div>
                <strong style={{ color: "var(--fg-0)", fontSize: 12 }}>Settings</strong>
                <div style={{ fontSize: 11, color: "var(--fg-1)", marginTop: 4 }}>
                  <div>Default host: <code>{selectedSchema.default_host || "—"}</code></div>
                  {selectedSchema.token_env.length > 0 && (
                    <div>Token env vars: <code>{selectedSchema.token_env.join(", ")}</code></div>
                  )}
                  {selectedSchema.host_env.length > 0 && (
                    <div>Host env vars: <code>{selectedSchema.host_env.join(", ")}</code></div>
                  )}
                  {selectedSchema.auth_header && (
                    <div>Auth header: <code>{selectedSchema.auth_header}</code></div>
                  )}
                </div>
              </div>
            </div>
          </div>
        </Panel>
      )}

      {/* ── LLM Providers Table (current database) ── */}
      {providers.length > 0 && (
        <Panel title={`// Configured LLM Providers (${providers.length})`}>
          <DataTable
            rows={providers}
            rowKey={(p: any) => p.id}
            columns={[
              { key: "name", label: "Name", render: (p: any) => <b>{p.name}</b> },
              { key: "provider_type", label: "Provider Type", render: (p: any) => <code style={{ fontSize: 11 }}>{p.provider_type}</code> },
              { key: "model", label: "Model", render: (p: any) => <span style={{ fontFamily: "var(--font-mono)" }}>{p.model || p.default_model || "—"}</span> },
              { key: "api_base", label: "API Base", render: (p: any) => <code style={{ fontSize: 10, color: "var(--fg-2)" }}>{p.api_base || "—"}</code> },
              { key: "status", label: "Status", render: (p: any) => p.is_active ? <span style={{ color: "var(--green)" }}>enabled</span> : <span style={{ color: "var(--fg-2)" }}>disabled</span> },
              { key: "actions", label: "", align: "right", width: "20%", render: (p: any) => (
                  <div style={{ display: "flex", gap: 4, justifyContent: "flex-end" }}>
                    <Button label="test" variant="ghost" onClick={() => doTest(p)}><Wrench size={10}/> test</Button>
                    <Button label="edit" variant="ghost" onClick={() => openEdit(p)}><Pencil size={10}/> edit</Button>
                    <Button label="delete" variant="danger" onClick={() => setConfirmDelete(p)}><Trash2 size={10}/> delete</Button>
                  </div>
                )
              },
            ]}
            onRowClick={(p: any) => openEdit(p)}
          />
        </Panel>
      )}

      {/* ── Model Catalog (per-provider expanders) ── */}
      <Panel title={`// Model Catalog (${catalog.total_models} models from ${catalog.providers_with_models || sortedCatalogKeys.length} providers)`}>
        <select value={modelFilter} onChange={e => setModelFilter(e.target.value)} style={{ padding: "6px 10px", background: "var(--bg-0)", border: "1px solid var(--border)", color: "var(--fg-0)", fontFamily: "var(--font-mono)", marginBottom: 8 }}>
          <option value="All">All providers ({catalog.total_models} models)</option>
          {sortedCatalogKeys.map(p => <option key={p} value={p}>{p} ({(catalog.catalog[p] || []).length})</option>)}
        </select>
        {Object.keys(filteredCatalog).length > 0 ? (
          Object.entries(filteredCatalog).map(([pname, models]) => (
            <details key={pname} style={{ marginBottom: 8, border: "1px solid var(--border)" }} open={modelFilter !== "All"}>
              <summary style={{ padding: 8, cursor: "pointer", background: "var(--bg-1)", fontWeight: 600 }}>
                <FolderOpen size={12} style={{ display: "inline", verticalAlign: "middle" }}/> {pname} ({(models as string[]).length} models)
              </summary>
              <div style={{ padding: 8, maxHeight: 200, overflow: "auto" }}>
                <DataTable
                  rows={(models as string[]).sort().map(m => ({ model: m }))}
                  rowKey={(r: any) => r.model}
                  columns={[{ key: "model", label: "Model", render: (r: any) => <code style={{ fontSize: 11 }}>{r.model}</code> }]}
                  pageSize={20}
                  compact
                />
              </div>
            </details>
          ))
        ) : (
          <div style={{ color: "var(--fg-2)", fontSize: 11, padding: 8 }}>
            No models discovered yet. Click 'Refresh Models' to scan configured providers.
          </div>
        )}
      </Panel>

      {/* ── Create/Edit modal ── */}
      <Modal
        open={createOpen || editTarget !== null}
        onClose={() => { setCreateOpen(false); setEditTarget(null); }}
        title={editTarget ? `edit: ${editTarget.name}` : '+ new LLM provider'}
        size="md"
        actions={
          <Fragment>
            <button className="btn btn-ghost" onClick={() => { setCreateOpen(false); setEditTarget(null); }}>cancel</button>
            <button className="btn btn-primary" disabled={busy || !form.name} onClick={editTarget ? doSave : doCreate}>
              <Save size={12}/> {editTarget ? 'save' : 'create'}
            </button>
          </Fragment>
        }
      >
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <TextInput label="name *" value={form.name} onChange={v => setForm({ ...form, name: v })} required />
          <Selectbox label="kind" value={form.kind} onChange={v => setForm({ ...form, kind: v })} options={[
            { value: "openai", label: "OpenAI" },
            { value: "anthropic", label: "Anthropic" },
            { value: "ollama", label: "Ollama (local)" },
            { value: "ollama_cloud", label: "Ollama Cloud" },
            { value: "vllm", label: "vLLM" },
            { value: "unsloth", label: "Unsloth" },
            { value: "lmstudio", label: "LM Studio" },
            { value: "openrouter", label: "OpenRouter" },
            { value: "groq", label: "Groq" },
            { value: "deepseek", label: "DeepSeek" },
            { value: "xai", label: "xAI" },
            { value: "google", label: "Google" },
            { value: "vertex", label: "Vertex AI" },
            { value: "cursor", label: "Cursor" },
            { value: "custom", label: "Custom (OpenAI-compatible)" },
            { value: "oauth_device", label: "OAuth Device Flow" },
            { value: "oauth_pkce", label: "OAuth PKCE" },
          ]} />
          <TextInput label="model" value={form.model} onChange={v => setForm({ ...form, model: v })} placeholder="gpt-4o, claude-sonnet-4-5, etc." />
          <TextInput label="api key" type="password" value={form.api_key} onChange={v => setForm({ ...form, api_key: v })} placeholder={editTarget ? "(leave blank to keep existing)" : "sk-..."} />
          <TextInput label="base url" value={form.base_url} onChange={v => setForm({ ...form, base_url: v })} placeholder="https://api.openai.com/v1" />
          <TextArea label="extra config (JSON)" value={form.extra_config} onChange={v => setForm({ ...form, extra_config: v })} rows={4} />
        </div>
      </Modal>

      {/* ── Device flow dialog ── */}
      <Modal open={deviceFlow !== null} onClose={() => setDeviceFlow(null)} title={`device flow: ${deviceFlow?.provider ?? ''}`} size="md">
        {deviceFlow?.start && (
          <div>
            <p className="hint">// 1. Open this URL in your browser:</p>
            <div style={{ padding: 10, background: "var(--bg-0)", border: "1px solid var(--amber)", marginBottom: 12 }}>
              <a href={deviceFlow.start.verification_uri} target="_blank" rel="noreferrer" style={{ color: "var(--cyan)" }}>{deviceFlow.start.verification_uri}</a>
            </div>
            <p className="hint">// 2. Enter this code:</p>
            <div style={{ padding: 14, background: "var(--bg-0)", border: "1px solid var(--green)", textAlign: "center", fontFamily: "var(--font-mono)", fontSize: 20, fontWeight: 700, color: "var(--green)", letterSpacing: "0.2em" }}>
              {deviceFlow.start.user_code}
            </div>
            <p style={{ color: "var(--fg-2)", marginTop: 8 }}>// expires in {deviceFlow.start.expires_in}s</p>
          </div>
        )}
      </Modal>

      {/* ── PKCE dialog ── */}
      <Modal open={pkceFlow !== null} onClose={() => setPkceFlow(null)} title={`oauth pkce: ${pkceFlow?.provider ?? ''}`} size="md">
        {pkceFlow?.pkce && !pkceFlow.success && (
          <div>
            <p className="hint">// 1. Open this URL in your browser:</p>
            <div style={{ padding: 10, background: "var(--bg-0)", border: "1px solid var(--amber)", marginBottom: 12, wordBreak: "break-all" }}>
              <a href={pkceFlow.pkce.auth_url} target="_blank" rel="noreferrer" style={{ color: "var(--cyan)" }}>{pkceFlow.pkce.auth_url}</a>
            </div>
            <p className="hint">// 2. Paste the code from the callback page:</p>
            <input
              type="text"
              placeholder="paste authorization code"
              value={pkceFlow.pastedCode}
              onChange={e => setPkceFlow((prev: any) => prev ? { ...prev, pastedCode: e.target.value } : null)}
              style={{ width: "100%", padding: "8px 10px", background: "var(--bg-0)", border: "1px solid var(--border)", color: "var(--fg-0)", fontFamily: "var(--font-mono)" }}
            />
            {pkceFlow.error && <p style={{ color: "var(--red)", marginTop: 8 }}>✗ {pkceFlow.error}</p>}
            <div style={{ display: "flex", justifyContent: "flex-end", gap: 8, marginTop: 12 }}>
              <button className="btn btn-primary" onClick={submitPKCECode} disabled={!pkceFlow.pastedCode.trim()}>
                <Save size={12}/> exchange
              </button>
            </div>
          </div>
        )}
        {pkceFlow?.success && (
          <div style={{ padding: 16, textAlign: "center" }}>
            <Check size={32} style={{ color: "var(--green)", marginBottom: 8 }} />
            <p style={{ color: "var(--green)" }}>✓ {pkceFlow.provider} authorized</p>
            <button className="btn btn-primary" style={{ marginTop: 12 }} onClick={() => setPkceFlow(null)}>OK</button>
          </div>
        )}
      </Modal>

      {/* ── Confirm delete ── */}
      {confirmDelete && (
        <Modal open={!!confirmDelete} onClose={() => setConfirmDelete(null)} title="Delete LLM provider?" size="sm">
          <p>Permanently delete &apos;{confirmDelete.name}&apos;? This cannot be undone.</p>
          <div style={{ display: "flex", justifyContent: "flex-end", gap: 8, marginTop: 12 }}>
            <button className="btn btn-ghost" onClick={() => setConfirmDelete(null)}>cancel</button>
            <button className="btn btn-danger" onClick={doDelete}>delete</button>
          </div>
        </Modal>
      )}
    </Page>
  );
}


export default function LLMPage() {
  return (
    <ProtectedPage>
      <InnerLLMPage />
    </ProtectedPage>
  );
}