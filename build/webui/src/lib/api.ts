/* eslint-disable @typescript-eslint/no-explicit-any */
const API_BASE = process.env.NEXT_PUBLIC_API_URL || '';

export class ApiError extends Error {
  status: number;
  body: string;
  constructor(status: number, body: string) {
    super(`${status}: ${body}`);
    this.status = status;
    this.body = body;
  }
}

export async function fetchApi<T>(path: string, opts?: RequestInit): Promise<T> {
  const token = typeof window !== 'undefined' ? localStorage.getItem('shizoai.bearer') : null;
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
    ...((opts?.headers as Record<string, string>) ?? {}),
  };
  const res = await fetch(`${API_BASE}${path}`, { credentials: "include", ...opts, headers });
  if (!res.ok) {
    const body = await res.text().catch(() => 'Unknown error');
    // Auth failure: dispatch a global event so AuthProvider can clear state
    // and the user sees a clean re-login. Avoid redirect loop on /login itself.
    if (res.status === 401 && typeof window !== 'undefined' && !window.location.pathname.startsWith('/login')) {
      try {
        window.dispatchEvent(new CustomEvent('shizoai:auth-expired', { detail: { path, status: 401 } }));
      } catch { /* ignore */ }
    }
    throw new ApiError(res.status, body);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export async function fetchApiList<T>(path: string, opts?: RequestInit): Promise<T[]> {
  const data = await fetchApi<unknown>(path, opts);
  if (Array.isArray(data)) return data as T[];
  console.warn(`Expected array from ${path}, got`, data);
  return [];
}

export const apiGet = <T>(path: string) => fetchApi<T>(path);
export const apiPost = <T>(path: string, body?: unknown, method = 'POST') =>
  fetchApi<T>(path, { method, body: body !== undefined ? JSON.stringify(body) : undefined });
export const apiPatch = <T>(path: string, body?: unknown) =>
  fetchApi<T>(path, { method: 'PATCH', body: body !== undefined ? JSON.stringify(body) : undefined });
export const apiPut = async <T,>(url: string, body?: any): Promise<T> => {
  const res = await fetch(url, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: body ? JSON.stringify(body) : undefined, credentials: 'include' });
  if (!res.ok) {
    const errBody = await res.text().catch(() => 'Unknown error');
    throw new ApiError(res.status, errBody);
  }
  return res.json();
};

export const apiDelete = <T>(path: string) => fetchApi<T>(path, { method: 'DELETE' });

// =======================
// CREW
// =======================
export interface Crew {
  id: number | string;
  name: string;
  description?: string;
  agents?: any[];
  tasks?: any[];
  process?: string;
  verbose?: boolean;
  memory?: boolean;
  cache?: boolean;
  allow_delegation?: boolean;
  created_at?: string;
  updated_at?: string;
  is_active?: boolean;
  [key: string]: any;
}
export const listCrews = (params?: Record<string, any>) => {
  const q = params ? '?' + new URLSearchParams(params).toString() : '';
  return fetchApiList<Crew>(`/api/crews${q}`);
};
export const getCrew = (id: number | string) => apiGet<Crew>(`/api/crews/${id}`);
export const createCrew = (body: Partial<Crew>) => apiPost<Crew>('/api/crews', body);
export const updateCrew = (id: number | string, body: Partial<Crew>) => apiPatch<Crew>(`/api/crews/${id}`, body);
export const removeCrew = (id: number | string) => apiDelete(`/api/crews/${id}`);

// =======================
// AGENT
// =======================
export interface Agent {
  id: number | string;
  name?: string;
  role: string;
  goal: string;
  backstory?: string;
  allow_delegation?: boolean;
  verbose?: boolean;
  tools?: any[];
  llm?: string;
  created_at?: string;
  updated_at?: string;
  is_active?: boolean;
  [key: string]: any;
}
export const listAgents = (params?: Record<string, any>) => {
  const q = params ? '?' + new URLSearchParams(params).toString() : '';
  return fetchApiList<Agent>(`/api/agents${q}`);
};
export const getAgent = (id: number | string) => apiGet<Agent>(`/api/agents/${id}`);
export const createAgent = (body: Partial<Agent>) => apiPost<Agent>('/api/agents', body);
export const updateAgent = (id: number | string, body: Partial<Agent>) => apiPatch<Agent>(`/api/agents/${id}`, body);
export const removeAgent = (id: number | string) => apiDelete(`/api/agents/${id}`);

// =======================
// TASK
// =======================
export interface Task {
  id: number | string;
  name?: string;
  description: string;
  agent_id?: number;
  expected_output?: string;
  tools?: any[];
  async_execution?: boolean;
  context?: any[];
  output_file?: string;
  callback?: string;
  human_input?: boolean;
  created_at?: string;
  updated_at?: string;
  is_active?: boolean;
  [key: string]: any;
}
export const listTasks = (params?: Record<string, any>) => {
  const q = params ? '?' + new URLSearchParams(params).toString() : '';
  return fetchApiList<Task>(`/api/tasks${q}`);
};
export const getTask = (id: number | string) => apiGet<Task>(`/api/tasks/${id}`);
export const createTask = (body: Partial<Task>) => apiPost<Task>('/api/tasks', body);
export const updateTask = (id: number | string, body: Partial<Task>) => apiPatch<Task>(`/api/tasks/${id}`, body);
export const removeTask = (id: number | string) => apiDelete(`/api/tasks/${id}`);

// =======================
// TOOL
// =======================
export interface Tool {
  id: number | string;
  name: string;
  description?: string;
  config?: any;
  created_at?: string;
  updated_at?: string;
  is_active?: boolean;
  [key: string]: any;
}
export const listTools = () => fetchApiList<Tool>('/api/tools');
export const getTool = (id: number | string) => apiGet<Tool>(`/api/tools/${id}`);
export const deleteTool = (id: number | string) => apiDelete(`/api/tools/${id}`);

export const createTool = (body: Partial<Tool>) => apiPost<Tool>('/api/tools', body);
export const updateTool = (id: number | string, body: Partial<Tool>) => apiPatch<Tool>(`/api/tools/${id}`, body);
export const removeTool = (id: number | string) => apiDelete(`/api/tools/${id}`);
export const disableTool = (id: number | string) => apiPost(`/api/tools/${id}/disable`);
export const enableTool = (id: number | string) => apiPost(`/api/tools/${id}/enable`);

// =======================
// KICKOFF
// =======================
export interface Kickoff {
  id: string;
  crew_id: number;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';
  inputs: Record<string, any>;
  result?: any;
  started_at?: string;
  finished_at?: string;
  error?: string;
  [key: string]: any;
}
export const listKickoffs = (params?: Record<string, any>) => {
  const q = params ? '?' + new URLSearchParams(params).toString() : '';
  return fetchApiList<Kickoff>(`/api/kickoffs${q}`);
};
export const runKickoff = (crewId: number | string, inputs: Record<string, any> = {}) =>
  apiPost<Kickoff>(`/api/crews/${crewId}/kickoff`, { inputs });
export const stopKickoff = (id: string) => apiPost(`/api/kickoffs/${id}/stop`);
export const getKickoffStatus = (id: string) => apiGet<Kickoff>(`/api/kickoffs/${id}`);

// =======================
// RESULTS
// =======================
export interface Result {
  id: string;
  kickoff_id: string;
  crew_id: number;
  status: string;
  output?: any;
  tokens_used?: number;
  duration_ms?: number;
  created_at?: string;
  finished_at?: string;
  [key: string]: any;
}
export const listResults = (params?: Record<string, any>) => {
  const qs = params ? '?' + new URLSearchParams(params as Record<string, string>).toString() : '';
  return fetchApi<Result[]>(`/api/results${qs}`);
};
export const getResult = (id: string) => apiGet<Result>(`/api/results/${id}`);
export const deleteResult = (id: string) => apiDelete(`/api/results/${id}`);

// =======================
// KNOWLEDGE
// =======================
export interface KnowledgeSource {
  id: number;
  name: string;
  type: 'file' | 'url' | 'database' | 'api';
  source: string;
  metadata?: any;
  created_at?: string;
  [key: string]: any;
}

export interface KnowledgeCategory {
  id: number;
  name: string;
  slug?: string;
  source_count?: number;
}
export type { KnowledgeSource as KnowledgeItem } from './api';
export const listKnowledge = () => fetchApiList<KnowledgeSource>('/api/knowledge');
export const listKnowledgeCategories = () => fetchApiList<KnowledgeCategory>('/api/knowledge/categories');

// Bulk import one or more markdown files (same endpoint the auto-importer uses)
export const bulkImportKnowledge = async (files: File[]): Promise<{ imported_count: number; skipped_count: number; imported: any[]; skipped: any[] }> => {
  const form = new FormData();
  for (const f of files) form.append('files', f, f.name);
  const res = await fetch('/api/knowledge/upload', {
    method: 'POST', body: form,
    headers: (() => { const t = typeof window !== 'undefined' ? localStorage.getItem('shizoai.bearer') : null; return t ? { 'Authorization': `Bearer ${t}` } : { 'Authorization': '' }; })(),
  });
  if (!res.ok) throw new Error(await res.text().catch(() => `HTTP ${res.status}`));
  return res.json();
};

// Export ALL knowledge as a single Markdown bundle (one .md per source, concatenated)
export const bulkExportKnowledge = async (): Promise<{ markdown: string; count: number }> => {
  const res = await fetch('/api/knowledge/export-all', {
    headers: (() => { const t = typeof window !== 'undefined' ? localStorage.getItem('shizoai.bearer') : null; return t ? { 'Authorization': `Bearer ${t}` } : { 'Authorization': '' }; })(),
  });
  if (!res.ok) throw new Error(await res.text().catch(() => `HTTP ${res.status}`));
  return res.json();
};

export const createKnowledge = (body: Partial<KnowledgeSource>) => apiPost<KnowledgeSource>('/api/knowledge', body);
export const updateKnowledge = (id: number | string, body: Partial<KnowledgeSource>) =>
  apiPatch<KnowledgeSource>(`/api/knowledge/${id}`, body);

export const removeKnowledge = (id: number | string) => apiDelete(`/api/knowledge/${id}`);

// Re-run the auto-import from assets/knowledge/*.md (same idempotent path the
// Streamlit app uses on container start). Backend endpoint wraps import_knowledge.main().
export const reimportAutoKnowledge = async (): Promise<{ imported: number; skipped: number; total: number }> => {
  const res = await fetch('/api/knowledge/auto_reimport', { method: 'POST',
    headers: (() => { const t = typeof window !== 'undefined' ? localStorage.getItem('shizoai.bearer') : null; return t ? { 'Authorization': `Bearer ${t}` } : { 'Authorization': '' }; })(),
  });
  if (!res.ok) throw new Error(await res.text().catch(() => `HTTP ${res.status}`));
  return res.json();
};

// =======================
// LLM PROVIDERS
// =======================
export interface LLMProvider {
  id: number;
  name: string;
  type: string;
  model: string;
  api_key?: string;
  base_url?: string;
  config?: any;
  created_at?: string;
  [key: string]: any;
}
export const listLLMProviders = () => fetchApiList<LLMProvider>('/api/llm_providers');
export const createLLMProvider = (body: Partial<LLMProvider>) => apiPost<LLMProvider>('/api/llm_providers', body);
export const deleteLLMProvider = (id: number | string) => apiDelete(`/api/llm_providers/${id}`);

// =======================
// ENV
// =======================
export interface EnvVar {
  key: string;
  name?: string;
  value: string;
  description?: string;
  [key: string]: any;
}
export const listEnvVars = () => fetchApiList<EnvVar>('/api/env');
export const setEnvVar = (key: string, value: string) => apiPost<EnvVar>('/api/env', { key, value });
export const deleteEnvVar = (key: string) => apiDelete(`/api/env/${key}`);

// =======================
// SCHEDULES
// =======================
export interface ScheduledJob {
  id: number;
  name: string;
  crew_id: number;
  cron: string;
  inputs: Record<string, any>;
  enabled: boolean;
  last_run_at?: string;
  next_run_at?: string;
  created_at?: string;
  [key: string]: any;
}
export const listScheduledJobs = () => fetchApiList<ScheduledJob>('/api/schedules');
export const createScheduledJob = (body: Partial<ScheduledJob>) => apiPost<ScheduledJob>('/api/schedules', body);
export const deleteScheduledJob = (id: number | string) => apiDelete(`/api/schedules/${id}`);

// =======================
// USERS
// =======================
export interface User {
  id: number;
  username: string;
  email?: string;
  is_admin: boolean;
  created_at?: string;
  is_active?: boolean;
  [key: string]: any;
}
export const listUsers = () => fetchApiList<User>('/api/users');
export const createUser = (body: Partial<User>) => apiPost<User>('/api/users', body);
export const updateUser = (id: number | string, body: Partial<User>) => apiPatch<User>(`/api/users/${id}`, body);
export const deleteUser = (id: number | string) => apiDelete(`/api/users/${id}`);

// =======================
// TEMPLATES
// =======================
export interface CrewTemplate {
  id: number;
  name: string;
  description?: string;
  yaml?: string;
  crew_yaml?: string;
  created_at?: string;
  [key: string]: any;
}
export const listTemplates = () => fetchApiList<CrewTemplate>('/api/templates');
export const exportCrew = (id: number | string) => apiGet<{ yaml: string; filename?: string }>(`/api/crews/${id}/export`);
export const importCrew = (yaml: string) => apiPost<{ crew: Crew }>('/api/crews/import', { yaml });

// =======================
// CATEGORIES
// =======================
export interface Category {
  id: number;
  name: string;
  description?: string;
  [key: string]: any;
}

export interface ToolCategory {
  id: number;
  name: string;
  description?: string;
  created_at?: string;
}
export const listCategories = () => fetchApiList<Category>('/api/categories');
export const listToolCategories = () => fetchApiList<ToolCategory>('/api/tool-categories');
export const createCategory = (body: Partial<Category>) => apiPost<Category>('/api/categories', body);
export const updateCategory = (id: number | string, body: Partial<Category>) => apiPatch<Category>(`/api/categories/${id}`, body);
export const deleteCategory = (id: number | string) => apiDelete(`/api/categories/${id}`);

// =======================
// SCHEDULES — full CRUD + trigger
// =======================
export const updateScheduledJob = (id: number | string, body: Partial<ScheduledJob>) =>
  apiPatch<ScheduledJob>(`/api/schedules/${id}`, body);
export const triggerScheduledJob = (id: number | string) =>
  apiPost<{ ok: boolean }>(`/api/schedules/${id}/trigger`);

// =======================
// TEMPLATES — full CRUD + apply + import
// =======================
export const createTemplate = (body: Partial<CrewTemplate>) =>
  apiPost<CrewTemplate>('/api/templates', body);
export const updateTemplate = (id: number | string, body: Partial<CrewTemplate>) =>
  apiPatch<CrewTemplate>(`/api/templates/${id}`, body);
export const deleteTemplate = (id: number | string) => apiDelete(`/api/templates/${id}`);
export const applyTemplate = (id: number | string) =>
  apiPost<{ crew: Crew }>(`/api/templates/${id}/apply`);

// ── Template import/export (markdown) ────────────────────────────────────
//
// The auto-importer (assets/crews/**/*.md) and the UI import use the SAME
// markdown schema (Schema A legacy + Schema B MuM's). Sub-folder = category.

export interface TemplateImportFile {
  file: string;
  name: string;
  category: string;
  agents: number;
  tasks: number;
}
export interface TemplateImportResult {
  success: boolean;
  imported: TemplateImportFile[];
  skipped: { file: string; reason: string }[];
  totals: { imported_count: number; skipped_count: number };
}
export interface TemplateExportResult {
  success: boolean;
  template_id: number;
  name: string;
  category: string;
  markdown: string;
}

/**
 * Import one or more .md crew templates via the new markdown endpoint.
 * The endpoint is the same one the auto-importer uses internally, so manual
 * uploads and auto-imported files are guaranteed to be parseable round-trip.
 */
export const importTemplateMarkdown = async (
  files: File[],
  options: { category?: string; folderHints?: string[] } = {},
): Promise<TemplateImportResult> => {
  const form = new FormData();
  for (const f of files) form.append('files', f, f.name);
  if (options.category) form.append('category', options.category);
  if (options.folderHints && options.folderHints.length) {
    form.append('folder_hints', JSON.stringify(options.folderHints));
  }
  const res = await fetch('/api/templates/import_markdown', {
    method: 'POST',
    body: form,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res.json();
};

/**
 * Export a template as Markdown using the same schema.
 * Round-trip safe: export → import yields the same template.
 */
export const exportTemplateMarkdown = async (
  templateId: number,
): Promise<TemplateExportResult> => {
  const res = await fetch('/api/templates/export_markdown', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ template_id: templateId }),
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res.json();
};

// =======================
// LLM Providers — update + test
// =======================
export const updateLLMProvider = (id: number | string, body: Partial<LLMProvider>) =>
  apiPatch<LLMProvider>(`/api/llm_providers/${id}`, body);
export const testLLMProvider = (id: number | string) =>
  apiPost<{ ok: boolean; error?: string; latency_ms?: number }>(`/api/llm_providers/${id}/test`);
export const refreshLLMProviders = () =>
  apiPost<{ ok: boolean }>('/api/llm_providers/refresh');
export const syncLLMProviders = () =>
  apiPost<{ ok: boolean }>('/api/llm_providers/sync');
export const listLLMCatalog = (): Promise<{
  catalog: Record<string, string[]>;
  total_models: number;
  providers_with_models: number;
  error?: string;
}> => apiGet<{
  catalog: Record<string, string[]>;
  total_models: number;
  providers_with_models: number;
}>('/api/llm_providers/catalog').catch(() => ({ catalog: {}, total_models: 0, providers_with_models: 0 } as any));
export const getLLMCatalog = listLLMCatalog;

export const listProviderSchema = (): Promise<{
  providers: Array<{
    name: string;
    kind: string;
    default_host: string;
    default_models: string[];
    token_env: string[];
    host_env: string[];
    api_key_required: boolean;
    oauth_capable: boolean;
    oauth_id: string | null;
    api_key_set: boolean;
    host_set: boolean;
    oauth_configured: boolean;
    oauth_valid: boolean;
    configured: boolean;
    description?: string;
    auth_header?: string;
  }>;
}> => apiGet<{
  providers: any[];
}>('/api/llm_providers/provider-schema').catch(() => ({ providers: [] } as any));

export const getLLMUsage = (): Promise<{
  usage: Array<{
    provider: string;
    model: string;
    events: number;
    requests: number;
    prompt_tokens: number;
    completion_tokens: number;
    total_tokens: number;
  }>;
  totals: {
    requests: number;
    prompt_tokens: number;
    completion_tokens: number;
    total_tokens: number;
  };
}> => apiGet<{ usage: any[]; totals: any }>('/api/llm_providers/usage').catch(() => ({ usage: [], totals: { requests: 0, prompt_tokens: 0, completion_tokens: 0, total_tokens: 0 } } as any));

  apiPost<{ ok: boolean }>('/api/llm_providers/sync');

// =======================
// LLM Metrics / Usage (Phase 17 monitoring)
// =======================
export interface UsageSummary {
  requests: number;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  [key: string]: any;
}
export interface UsageEvent {
  id: number | string;
  crew_id?: number;
  task_id?: number;
  agent_id?: number;
  provider?: string;
  model?: string;
  requests?: number;
  prompt_tokens?: number;
  completion_tokens?: number;
  total_tokens?: number;
  created_at?: string;
  [key: string]: any;
}
export const getUsageSummary = () => apiGet<UsageSummary>('/monitoring/usage/summary');
export const listUsageEvents = (params?: Record<string, any>) =>
  fetchApi<UsageEvent[]>(`/monitoring/usage${params ? '?' + new URLSearchParams(params as Record<string, string>).toString() : ''}`);

// =======================
// Kickoff events (SSE — live streaming for crew run console)
// =======================
export function subscribeKickoffEvents(
  id: string,
  onEvent: (evt: { type: string; data: any }) => void,
  onError?: (e: Event) => void,
): EventSource {
  const es = new EventSource(`/api/kickoffs/${id}/events`, { withCredentials: true });
  es.onmessage = (e) => {
    try { onEvent({ type: 'message', data: JSON.parse(e.data) }); }
    catch { onEvent({ type: 'message', data: e.data }); }
  };
  es.addEventListener('status', (e: any) => onEvent({ type: 'status', data: e.data }));
  es.addEventListener('log',    (e: any) => onEvent({ type: 'log', data: e.data }));
  es.addEventListener('tool',   (e: any) => onEvent({ type: 'tool', data: e.data }));
  es.addEventListener('done',   (e: any) => { onEvent({ type: 'done', data: e.data }); es.close(); });
  es.onerror = (e) => { onError?.(e); es.close(); };
  return es;
}

// =======================
// Crew Export / Import (bulk)
// =======================
export const exportAllCrews = () => apiGet<{ crews: Crew[]; exported_at: string }>('/api/crews/export');
export const importAllCrews = (crews: Crew[]) =>
  apiPost<{ imported: number; errors?: string[] }>('/api/crews/import', { crews });
export const exportCrewAppZip = (id: number | string) =>
  apiGet<{ zip: string; filename: string }>(`/api/crews/${id}/export-app`);

// =======================
// MCP Servers
// =======================
export interface MCPServer {
  id: number | string;
  name: string;
  url?: string;
  command?: string;
  status?: 'connected' | 'disconnected' | 'error';
  tools?: { name: string; description?: string }[];
  [key: string]: any;
}
export const listMCPServers = () => fetchApiList<MCPServer>('/api/mcp/servers');
export const connectMCPServer = (id: number | string) =>
  apiPost<{ ok: boolean; tools?: MCPServer['tools'] }>(`/api/mcp/servers/${id}/connect`);
export const disconnectMCPServer = (id: number | string) =>
  apiPost<{ ok: boolean }>(`/api/mcp/servers/${id}/disconnect`);

// =======================
// Monitoring
// =======================
export interface MonitoringStatus {
  uptime_sec?: number;
  requests_total?: number;
  errors_total?: number;
  avg_latency_ms?: number;
  [key: string]: any;
}
export const getMonitoringStatus = () => apiGet<MonitoringStatus>('/monitoring');
export const getPrometheusMetrics = async (): Promise<string> => {
  const res = await fetch('/metrics/prometheus', { credentials: 'include' });
  if (!res.ok) throw new Error(`Prometheus: ${res.status}`);
  return res.text();
};

// =======================
// OAuth Device Flow
// =======================
export interface DeviceFlowStart {
  provider: string;
  device_code: string;
  user_code: string;
  verification_uri: string;
  verification_uri_complete?: string;
  qr_code_png?: string;
  expires_in: number;
  interval: number;
}
export interface DeviceFlowPoll {
  status: 'pending' | 'authorized' | 'denied' | 'expired';
  access_token?: string;
  refresh_token?: string;
  expires_in?: number;
  error?: string;
}
// OAuth providers (P28)
export interface OAuthProviderConfig {
  provider_id: string;
  display_name: string;
  flow_type: 'device_code' | 'chatgpt_codex_device' | 'browser_redirect_pkce';
  auth_server: string;
  api_base_url: string;
  default_scopes: string[];
  has_client_id: boolean;
  notes: string;
  is_connected: boolean;
  token_expires_at?: string | null;
  saved_at?: string | null;
}

export interface PKCEStart {
  provider_id: string;
  client_id: string;
  auth_url: string;
  state: string;
  code_verifier: string;
  expires_in: number;
  flow_type: string;
  scopes: string[];
  redirect_uri: string;
}

export const listOAuthProviders = () =>
  apiGet<{ providers: OAuthProviderConfig[] }>('/api/oauth/config');

export const getOAuthProvider = (provider_id: string) =>
  apiGet<OAuthProviderConfig>(`/api/oauth/config/${provider_id}`);

export const startPKCEFlow = (provider: string, client_id?: string) =>
  apiPost<PKCEStart>('/api/oauth/pkce/start', { provider, client_id });

export const startDeviceFlow = (provider: string, client_id?: string) =>
  apiPost<any>('/api/oauth/device/start', { provider, client_id });

export const pollDeviceFlow = (provider: string, device_code: string) =>
  apiPost<any>('/api/oauth/device/poll', { provider, device_code });

export const cancelDeviceFlow = (provider: string) =>
  apiPost<{ ok: boolean }>('/api/oauth/device/cancel', { provider });

// Auth status + user preferences
export const getAuthStatus = () => apiGet<{
  native_enabled: boolean;
  oidc_enabled: boolean;
  dev_mode: boolean;
  oidc_login_url?: string;
}>('/api/auth/status');

export const getMe = () => apiGet<{
  id: number | string;
  username: string;
  email?: string;
  is_admin: boolean;
}>('/api/auth/me');

export interface UserPref {
  key: string;
  value: any;
}

export const getUserPref = (key: string) =>
  apiGet<UserPref>(`/api/user/prefs/${key}`);

export const setUserPref = (key: string, value: any) =>
  apiPost<UserPref>('/api/user/prefs', { key, value });

export const listUserPrefs = () =>
  apiGet<{ prefs: UserPref[] }>('/api/user/prefs');

export const clearAllUserPrefs = () =>
  apiDelete<{ count: number }>('/api/user/prefs');
// OAuth provider tokens (P28)
export const deleteOAuthToken = (provider: string) =>
  apiDelete<{ ok: boolean }>(`/api/oauth/tokens/${provider}`);

export const exchangePKCECode = (
  provider: string, code: string,
  expected_state: string, code_verifier: string,
  state_from_flow?: string
) => apiPost<{ ok: boolean; error?: string }>('/api/oauth/pkce/exchange', {
  provider, code, expected_state, code_verifier, state_from_flow,
});

// OIDC discovery
export const getOIDCDiscovery = () =>
  apiGet<Record<string, any>>('/api/auth/oidc-discovery');

export const listOAuthTokens = () => apiGet<{ tokens: Record<string, any> }>('/api/oauth/tokens');

export const getUserPrefs = listUserPrefs;

export type UserPrefs = { prefs: UserPref[] };


// ────────────────────────────  Kanban (Phase 28, 2026-07-20)  ────────────────────────────

export interface KanbanBoard {
  id: number;
  title: string;
  description: string | null;
  color: string;
  is_default: boolean;
  user_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface KanbanColumn {
  id: number;
  board_id: number;
  title: string;
  color: string;
  position: number;
  wip_limit: number | null;
  created_at: string;
  updated_at: string;
  cards?: KanbanCard[];
}

export interface KanbanCard {
  id: number;
  board_id: number;
  column_id: number;
  title: string;
  description: string | null;
  assignee: string | null;
  assignee_id: string | null;
  due_date: string | null;
  priority: string;
  color: string | null;
  position: number;
  tags: string[];
  metadata: Record<string, any>;
  created_at: string;
  updated_at: string;
}

export interface KanbanBoardFull extends KanbanBoard {
  columns: KanbanColumn[];
}

// Boards
export const listKanbanBoards = (limit = 100, offset = 0) =>
  apiGet<KanbanBoard[]>(`/api/boards?limit=${limit}&offset=${offset}`);

export const getKanbanBoard = (id: number) =>
  apiGet<KanbanBoardFull>(`/api/boards/${id}`);

export const createKanbanBoard = (data: {
  title: string;
  description?: string;
  color?: string;
  is_default?: boolean;
}) => apiPost<KanbanBoardFull>('/api/boards', data);

export const updateKanbanBoard = (
  id: number,
  data: Partial<{
    title: string;
    description: string | null;
    color: string;
    is_default: boolean;
  }>,
) => apiPatch<KanbanBoard>(`/api/boards/${id}`, data);

export const deleteKanbanBoard = (id: number) =>
  apiDelete<{ count: number }>(`/api/boards/${id}`);

// Columns
export const createKanbanColumn = (data: {
  board_id: number;
  title: string;
  color?: string;
  position?: number;
  wip_limit?: number | null;
}) => apiPost<KanbanColumn>('/api/columns', data);

export const updateKanbanColumn = (
  id: number,
  data: Partial<{
    title: string;
    color: string;
    position: number;
    wip_limit: number | null;
  }>,
) => apiPatch<KanbanColumn>(`/api/columns/${id}`, data);

export const deleteKanbanColumn = (id: number) =>
  apiDelete<{ count: number }>(`/api/columns/${id}`);

// Cards
export const getKanbanCard = (id: number) =>
  apiGet<KanbanCard>(`/api/cards/${id}`);

export const createKanbanCard = (data: {
  board_id: number;
  column_id: number;
  title: string;
  description?: string;
  assignee?: string;
  assignee_id?: string;
  due_date?: string;
  priority?: string;
  color?: string;
  position?: number;
  tags?: string[];
  metadata?: Record<string, any>;
}) => apiPost<KanbanCard>('/api/cards', data);

export const updateKanbanCard = (
  id: number,
  data: Partial<{
    title: string;
    description: string | null;
    assignee: string | null;
    assignee_id: string | null;
    due_date: string | null;
    priority: string;
    color: string | null;
    position: number;
    tags: string[];
    metadata: Record<string, any>;
  }>,
) => apiPatch<KanbanCard>(`/api/cards/${id}`, data);

export const deleteKanbanCard = (id: number) =>
  apiDelete<{ count: number }>(`/api/cards/${id}`);

export const moveKanbanCard = (
  id: number,
  target_column_id: number,
  target_position: number,
) => apiPost<KanbanCard>(`/api/cards/${id}/move`, {
  target_column_id,
  target_position,
});
