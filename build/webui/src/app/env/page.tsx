'use client';
import { useEffect, useMemo, useState } from 'react';
import { Page, ErrBanner, Empty, Panel, Loading } from '@/components/Page';
import {
  Button, TextInput, Columns, DataFrame, Modal, ConfirmDialog,
  useToast, ToastContainer, Expander,
  DataTable, FilterBar, StatusPill, CopyButton, ConfirmButton, EmptyState, RelativeTime,
} from '@/lib/ui';
import { t, useT } from '@/lib/i18n';
import { listEnvVars, setEnvVar, deleteEnvVar, type EnvVar } from '@/lib/api';
import { Plus, Trash2, Save, Key, Eye, EyeOff, FileUp, Lock, Unlock } from 'lucide-react';
import { ProtectedPage } from "@/components/ProtectedPage";

function InnerEnvPage() {
  const [vars, setVars] = useState<EnvVar[]>([]);
  const [search, setSearch] = useState('');
  const [editTarget, setEditTarget] = useState<EnvVar | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState<EnvVar | null>(null);
  const [showSecrets, setShowSecrets] = useState(false);
  const [form, setForm] = useState<{ name: string; value: string }>({ name: '', value: '' });
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  async function refresh() {
    setBusy(true); setErr(null);
    try {
      const v = await listEnvVars();
      setVars(v || []);
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }
  useEffect(() => { refresh(); }, []);

  async function doCreate() {
    if (!form.name.trim()) return;
    setBusy(true);
    try {
      await setEnvVar(form.name.trim(), form.value);
      push(`Env var ${form.name} created`, 'success');
      setCreateOpen(false);
      setForm({ name: '', value: '' });
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Create failed', 'error'); }
    setBusy(false);
  }

  async function doSave() {
    if (!editTarget) return;
    const name = editTarget.name!;
    setBusy(true);
    try {
      await setEnvVar(name, form.value);
      push(`${name} updated`, 'success');
      setEditTarget(null);
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Save failed', 'error'); }
    setBusy(false);
  }

  async function doDelete() {
    if (!confirmDelete) return;
    const name = confirmDelete.name!;
    setBusy(true);
    try {
      await deleteEnvVar(name);
      push(`${name} deleted`, 'success');
      setConfirmDelete(null);
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Delete failed', 'error'); }
    setBusy(false);
  }

  async function loadFromDotenv() {
    setBusy(true);
    try {
      const res = await fetch('/api/env/load-from-dotenv', { method: 'POST', credentials: 'include' });
      if (!res.ok) throw new Error(await res.text());
      push('Loaded from .env', 'success');
      await refresh();
    } catch (e: any) {
      push('Load from .env failed', 'error');
    }
    setBusy(false);
  }

  const filtered = useMemo(() => {
    if (!search.trim()) return vars;
    const s = search.toLowerCase();
    return vars.filter((v: any) =>
      String(v.name || '').toLowerCase().includes(s) ||
      String(v.description || '').toLowerCase().includes(s),
    );
  }, [vars, search]);

  function isSecret(name: string): boolean {
    return /KEY|TOKEN|SECRET|PASSWORD|PASS|API/i.test(name);
  }

  return (
    <Page
      title="environment"
      subtitle="encrypted env vars (DB-stored)"
      status={busy ? 'busy' : 'ok'}
      statusText={busy ? 'syncing' : `${filtered.length} vars`}
      actions={
        <>
          <Button label="+ new var" variant="primary" onClick={() => { setCreateOpen(true); setForm({ name: '', value: '' }); }}>
            <Plus size={12} /> new
          </Button>
          <Button
            label={showSecrets ? 'hide' : 'show'}
            variant="ghost"
            onClick={() => setShowSecrets(s => !s)}
          >
            {showSecrets ? <EyeOff size={12} /> : <Eye size={12} />}
            {showSecrets ? 'hide' : 'show'}
          </Button>
          <Button label="load .env" variant="ghost" onClick={loadFromDotenv}>
            <FileUp size={12} /> load .env
          </Button>
        </>
      }
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      <FilterBar
        search={search}
        onSearchChange={setSearch}
        searchPlaceholder="search env var name…"
        chips={[
          { key: 'show-secrets', label: 'show secrets', value: showSecrets ? true : null, color: 'var(--amber)' },
        ]}
        onChipToggle={(chip) => {
          if (chip.key === 'show-secrets') setShowSecrets(s => !s);
        }}
        onClearAll={() => { setSearch(''); setShowSecrets(false); }}
        resultCount={filtered.length}
        totalCount={vars.length}
      />

      {filtered.length === 0 ? (
        <EmptyState
          variant={search ? 'filter' : 'default'}
          title={search ? '// no env vars match the filter' : '// no env vars configured'}
          action={search ? { label: '✕ clear search', onClick: () => setSearch('') } : { label: '+ new var', onClick: () => { setCreateOpen(true); setForm({ name: '', value: '' }); } }}
        />
      ) : (
        <DataTable<any>
          rows={filtered}
          rowKey={(v) => String(v.name)}
          maxHeight={520}
          pageSize={20}
          compact
          caption={`${filtered.length} env vars · click row to edit`}
          columns={[
            {
              key: 'name', label: 'Name', sortable: true, width: '24%',
              render: (v) => (
                <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  {isSecret(v.name) ? <Lock size={11} style={{ color: 'var(--amber)' }} /> : <Unlock size={11} style={{ color: 'var(--fg-1)' }} />}
                  <code style={{ color: 'var(--amber)', fontWeight: 600 }}>{v.name}</code>
                  <CopyButton value={v.name} label="" showToast={push} title="copy name" />
                </div>
              ),
              sortFn: (a, b) => String(a.name).localeCompare(String(b.name)),
            },
            {
              key: 'type', label: 'Type', width: '14%',
              render: (v) => <StatusPill status={isSecret(v.name) ? 'failed' : 'enabled'} label={isSecret(v.name) ? 'secret' : 'plain'} />,
            },
            {
              key: 'value', label: 'Value', width: '46%',
              render: (v) => {
                const isSecretVar = isSecret(v.name);
                const display = isSecretVar && !showSecrets
                  ? '•'.repeat(Math.min((v.value?.length || 16), 40))
                  : String(v.value || '—');
                return (
                  <code style={{
                    fontSize: 11, color: isSecretVar && !showSecrets ? 'var(--fg-2)' : 'var(--fg-0)',
                    fontFamily: 'var(--font-mono)',
                    display: 'block', maxWidth: 360, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
                  }} title={String(v.value || '')}>
                    {display}
                  </code>
                );
              },
            },
            {
              key: 'actions', label: 'Actions', width: '16%', align: 'right',
              render: (v) => (
                <div className="dt-actions">
                  <button className="btn btn-sm btn-ghost" onClick={(e) => { e.stopPropagation(); setEditTarget(v); setForm({ name: v.name, value: '' }); }} title="edit">
                    <Save size={11} />
                  </button>
                  <ConfirmButton label="🗑" confirmLabel="delete?" danger="danger" onConfirm={() => { setConfirmDelete(v); doDelete(); }} />
                </div>
              ),
            },
          ]}
          onRowClick={(row) => { setEditTarget(row); setForm({ name: row.name, value: '' }); }}
        />
      )}

      {/* ── Create dialog ── */}
      <Modal
        open={createOpen || (editTarget !== null && !confirmDelete)}
        onClose={() => { setCreateOpen(false); setEditTarget(null); }}
        title={editTarget ? `edit: ${editTarget.name}` : '+ new env var'}
        size="md"
        actions={
          <>
            <button className="btn btn-ghost" onClick={() => { setCreateOpen(false); setEditTarget(null); }}>cancel</button>
            <button
              className="btn btn-primary"
              disabled={busy || !form.name}
              onClick={editTarget ? doSave : doCreate}
            >
              <Save size={12} /> {editTarget ? 'save' : 'create'}
            </button>
          </>
        }
      >
        {createOpen && (
          <TextInput
            label="name *"
            value={form.name}
            onChange={(v) => setForm({ ...form, name: v.toUpperCase().replace(/[^A-Z0-9_]/g, '_') })}
            placeholder="MY_API_KEY"
            required
          />
        )}
        <TextInput
          label="value"
          type={isSecret(form.name) ? 'password' : 'text'}
          value={form.value}
          onChange={(v) => setForm({ ...form, value: v })}
          placeholder={editTarget ? '(leave blank to keep existing)' : 'value...'}
        />
        {isSecret(form.name) && (
          <div className="hint" style={{ color: 'var(--amber)' }}>
            // this value will be encrypted at rest in the database
          </div>
        )}
      </Modal>

      {/* ── Confirm delete ── */}
      <ConfirmDialog
        open={confirmDelete !== null}
        onConfirm={doDelete}
        onCancel={() => setConfirmDelete(null)}
        title="Delete env var?"
        message={`Permanently delete '${confirmDelete?.name ?? ''}'? This cannot be undone.`}
      />
    </Page>
  );
}

export default function EnvPage() {
  return (
    <ProtectedPage>
      <InnerEnvPage />
    </ProtectedPage>
  );
}