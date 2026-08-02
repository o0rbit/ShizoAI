'use client';
import { useEffect, useMemo, useState } from 'react';
import { Page, ErrBanner, Empty } from '@/components/Page';
import {
  Button, TextInput, Columns, DataFrame, Modal, ConfirmDialog,
  useToast, ToastContainer, Checkbox, Selectbox,
  DataTable, FilterBar, StatusPill, CopyButton, ConfirmButton, EmptyState, RelativeTime,
} from '@/lib/ui';
import { t, useT } from '@/lib/i18n';
import { listUsers, createUser, updateUser, deleteUser, type User } from '@/lib/api';
import { Plus, Trash2, Save, User as UserIcon, Shield, Key, Mail, Clock, Edit3 } from 'lucide-react';
import { ProtectedPage } from "@/components/ProtectedPage";

function InnerUsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState<string>('');
  const [activeFilter, setActiveFilter] = useState<string>('');
  const [sortBy, setSortBy] = useState<string>('username');
  const [editTarget, setEditTarget] = useState<User | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState<User | null>(null);
  const [selectedKeys, setSelectedKeys] = useState<(string | number)[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [form, setForm] = useState<any>(defaultForm());
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  function defaultForm() {
    return {
      username: '',
      email: '',
      password: '',
      display_name: '',
      is_admin: false,
      is_active: true,
    };
  }

  async function refresh() {
    setBusy(true); setErr(null);
    try {
      const u = await listUsers();
      setUsers(u || []);
    } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(false);
  }
  useEffect(() => { refresh(); }, []);

  const filtered = useMemo(() => {
    let arr = users as any[];
    if (roleFilter === 'admin') arr = arr.filter(u => u.is_admin);
    else if (roleFilter === 'user') arr = arr.filter(u => !u.is_admin);
    if (activeFilter === 'active') arr = arr.filter(u => u.is_active);
    else if (activeFilter === 'inactive') arr = arr.filter(u => !u.is_active);
    if (search.trim()) {
      const s = search.toLowerCase();
      arr = arr.filter(u =>
        String(u.username || '').toLowerCase().includes(s) ||
        String(u.email || '').toLowerCase().includes(s) ||
        String(u.display_name || '').toLowerCase().includes(s),
      );
    }
    arr = [...arr].sort((a, b) => {
      switch (sortBy) {
        case 'username': return String(a.username || '').localeCompare(String(b.username || ''));
        case 'role':     return Number(b.is_admin) - Number(a.is_admin);
        case 'active':   return Number(b.is_active) - Number(a.is_active);
        case 'last_login': return new Date(b.last_login_at || 0).getTime() - new Date(a.last_login_at || 0).getTime();
        default: return 0;
      }
    });
    return arr;
  }, [users, search, roleFilter, activeFilter, sortBy]);

  async function doCreate() {
    setBusy(true);
    try {
      await createUser({
        username: form.username,
        email: form.email || null,
        password: form.password,
        display_name: form.display_name || form.username,
        is_admin: form.is_admin,
        is_active: form.is_active,
      } as any);
      push(`User ${form.username} created`, 'success');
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
      const body: any = {
        email: form.email || null,
        display_name: form.display_name,
        is_admin: form.is_admin,
        is_active: form.is_active,
      };
      if (form.password) body.password = form.password;
      await updateUser(editTarget.id, body);
      push(`User ${editTarget.username} updated`, 'success');
      setEditTarget(null);
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Save failed', 'error'); }
    setBusy(false);
  }

  async function doDelete(u: User) {
    setBusy(true);
    try {
      await deleteUser(u.id);
      push(`User ${u.username} deleted`, 'success');
      setConfirmDelete(null);
      setSelectedKeys(prev => prev.filter(k => String(k) !== String(u.id)));
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Delete failed', 'error'); }
    setBusy(false);
  }

  async function doToggleActive(u: User) {
    setBusy(true);
    try {
      await updateUser(u.id, { is_active: !u.is_active } as any);
      push(`User ${u.username} ${u.is_active ? 'deactivated' : 'activated'}`, 'success');
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Toggle failed', 'error'); }
    setBusy(false);
  }

  async function doBulkDelete() {
    if (selectedKeys.length === 0) return;
    setBusy(true);
    let ok = 0, fail = 0;
    for (const k of selectedKeys) {
      try { await deleteUser(k); ok++; } catch { fail++; }
    }
    push(`Deleted ${ok} users${fail ? `, ${fail} failed` : ''}`, fail ? 'warning' : 'success');
    setSelectedKeys([]);
    await refresh();
    setBusy(false);
  }

  function openEdit(u: any) {
    setEditTarget(u);
    setForm({
      username: u.username || '',
      email: u.email || '',
      password: '',
      display_name: u.display_name || '',
      is_admin: Boolean(u.is_admin),
      is_active: Boolean(u.is_active),
    });
  }

  return (
    <Page
      title="users"
      subtitle="manage user accounts · admin role / active state"
      status={busy ? 'busy' : 'ok'}
      statusText={busy ? 'syncing' : `${filtered.length} / ${users.length}`}
      actions={
        <>
          <Button label="↻ refresh" variant="ghost" onClick={refresh} />
          <Button label="+ new user" variant="primary" onClick={() => { setCreateOpen(true); setForm(defaultForm()); }} />
        </>
      }
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      <FilterBar
        search={search}
        onSearchChange={setSearch}
        searchPlaceholder="search username, email, display name…"
        chips={[
          { key: 'role-admin',    label: 'admin',    value: roleFilter === 'admin'    ? true : null, color: 'var(--amber)' },
          { key: 'role-user',     label: 'user',     value: roleFilter === 'user'     ? true : null, color: 'var(--cyan)' },
          { key: 'active-yes',    label: 'active',   value: activeFilter === 'active' ? true : null, color: 'var(--green)' },
          { key: 'active-no',     label: 'inactive', value: activeFilter === 'inactive' ? true : null, color: 'var(--fg-2)' },
        ]}
        onChipToggle={(chip) => {
          if (chip.key === 'role-admin')    setRoleFilter(roleFilter === 'admin'    ? '' : 'admin');
          if (chip.key === 'role-user')     setRoleFilter(roleFilter === 'user'     ? '' : 'user');
          if (chip.key === 'active-yes')    setActiveFilter(activeFilter === 'active'   ? '' : 'active');
          if (chip.key === 'active-no')     setActiveFilter(activeFilter === 'inactive' ? '' : 'inactive');
        }}
        onClearAll={() => { setSearch(''); setRoleFilter(''); setActiveFilter(''); }}
        sortOptions={[
          { value: 'username',   label: 'sort: username' },
          { value: 'role',       label: 'sort: role' },
          { value: 'active',     label: 'sort: active' },
          { value: 'last_login', label: 'sort: last login' },
        ]}
        sortValue={sortBy}
        onSortChange={setSortBy}
        resultCount={filtered.length}
        totalCount={users.length}
      />

      {selectedKeys.length > 0 && (
        <div style={{
          display: 'flex', alignItems: 'center', gap: 8,
          padding: '6px 10px', border: '1px solid var(--amber)',
          background: 'rgba(255,176,0,0.06)', marginBottom: 10,
        }}>
          <span style={{ fontSize: 11, color: 'var(--amber)' }}>⚡ {selectedKeys.length} selected</span>
          <div style={{ flex: 1 }} />
          <ConfirmButton label="delete all" confirmLabel={`delete ${selectedKeys.length}`} danger="danger" onConfirm={doBulkDelete} />
          <button className="btn btn-sm btn-ghost" onClick={() => setSelectedKeys([])}>✕ clear</button>
        </div>
      )}

      {filtered.length === 0 ? (
        <EmptyState
          variant={search || roleFilter || activeFilter ? 'filter' : 'default'}
          title={search || roleFilter || activeFilter ? '// no users match the filter' : '// no users yet'}
          message={!search && !roleFilter && !activeFilter ? 'Create the first user account.' : undefined}
          action={(!search && !roleFilter && !activeFilter) ? { label: '+ new user', onClick: () => setCreateOpen(true) } : { label: '✕ clear filters', onClick: () => { setSearch(''); setRoleFilter(''); setActiveFilter(''); } }}
        />
      ) : (
        <DataTable<any>
          rows={filtered}
          rowKey={(r) => String(r.id)}
          selectable
          selectedKeys={selectedKeys}
          onSelectionChange={setSelectedKeys}
          maxHeight={680}
          pageSize={25}
          compact
          caption={`${filtered.length} users · click row to edit`}
          columns={[
            {
              key: 'username', label: 'Username', sortable: true, width: '16%',
              render: (u) => (
                <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  <UserIcon size={11} style={{ color: u.is_admin ? 'var(--amber)' : 'var(--cyan)' }} />
                  <span style={{ color: 'var(--fg-0)', fontWeight: 600 }}>{u.username}</span>
                  <CopyButton value={u.username} label="" showToast={push} title="copy username" />
                </div>
              ),
            },
            {
              key: 'display_name', label: 'Display Name', sortable: true, width: '18%',
              render: (u) => <span style={{ color: 'var(--fg-1)' }}>{u.display_name || '—'}</span>,
            },
            {
              key: 'email', label: 'Email', width: '22%',
              render: (u) => u.email ? (
                <span style={{ color: 'var(--cyan)', fontSize: 11, display: 'flex', alignItems: 'center', gap: 4 }}>
                  <Mail size={10} /> {u.email}
                </span>
              ) : <span style={{ color: 'var(--fg-2)', fontSize: 10 }}>—</span>,
            },
            {
              key: 'role', label: 'Role', sortable: true, width: '10%',
              render: (u) => <StatusPill status={u.is_admin ? 'admin' : 'editor'} />,
              sortFn: (a, b) => Number(b.is_admin) - Number(a.is_admin),
            },
            {
              key: 'active', label: 'Status', sortable: true, width: '10%',
              render: (u) => <StatusPill status={u.is_active ? 'enabled' : 'disabled'} />,
              sortFn: (a, b) => Number(b.is_active) - Number(a.is_active),
            },
            {
              key: 'last_login', label: 'Last Login', sortable: true, width: '14%',
              render: (u) => <RelativeTime iso={u.last_login_at} refreshMs={30000} />,
              sortFn: (a, b) => new Date(b.last_login_at || 0).getTime() - new Date(a.last_login_at || 0).getTime(),
            },
            {
              key: 'actions', label: 'Actions', width: '10%', align: 'right',
              render: (u) => (
                <div className="dt-actions">
                  <button className="btn btn-sm btn-ghost" onClick={(e) => { e.stopPropagation(); doToggleActive(u); }} title={u.is_active ? 'deactivate' : 'activate'}>
                    {u.is_active ? '○' : '●'}
                  </button>
                  <button className="btn btn-sm btn-ghost" onClick={(e) => { e.stopPropagation(); openEdit(u); }} title="edit">
                    <Edit3 size={11} />
                  </button>
                  <ConfirmButton label="🗑" confirmLabel="delete?" danger="danger" onConfirm={() => doDelete(u)} />
                </div>
              ),
            },
          ]}
          onRowClick={(row) => openEdit(row)}
        />
      )}

      {/* Create Modal */}
      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="+ new user"
        size="md"
        actions={
          <>
            <button className="btn btn-ghost" onClick={() => setCreateOpen(false)}>cancel</button>
            <button className="btn btn-primary" disabled={busy || !form.username || !form.password} onClick={doCreate}>
              <Save size={12} /> create
            </button>
          </>
        }
      >
        <Columns sizes={[1, 1]}>
          <TextInput label="username *" value={form.username} onChange={(v) => setForm({ ...form, username: v.toLowerCase().replace(/[^a-z0-9_]/g, '_') })} placeholder="newuser" required />
          <TextInput label="display name" value={form.display_name} onChange={(v) => setForm({ ...form, display_name: v })} placeholder="New User" />
        </Columns>
        <TextInput label="email" type="email" value={form.email} onChange={(v) => setForm({ ...form, email: v })} placeholder="user@example.com" />
        <TextInput label="password *" type="password" value={form.password} onChange={(v) => setForm({ ...form, password: v })} placeholder="initial password" required />
        <Columns sizes={[1, 1]}>
          <Checkbox label="admin role" value={form.is_admin} onChange={(v) => setForm({ ...form, is_admin: v })} hint="full access" />
          <Checkbox label="active" value={form.is_active} onChange={(v) => setForm({ ...form, is_active: v })} />
        </Columns>
      </Modal>

      {/* Edit Modal */}
      <Modal
        open={editTarget !== null && !confirmDelete}
        onClose={() => setEditTarget(null)}
        title={`edit: ${editTarget?.username ?? ''}`}
        size="md"
        actions={
          <>
            <button className="btn btn-ghost" onClick={() => setEditTarget(null)}>cancel</button>
            <button className="btn btn-primary" disabled={busy} onClick={doSave}>
              <Save size={12} /> save
            </button>
          </>
        }
      >
        <TextInput label="username" value={form.username} onChange={() => {}} disabled hint="username cannot be changed" />
        <TextInput label="display name" value={form.display_name} onChange={(v) => setForm({ ...form, display_name: v })} />
        <TextInput label="email" type="email" value={form.email} onChange={(v) => setForm({ ...form, email: v })} />
        <TextInput label="new password" type="password" value={form.password} onChange={(v) => setForm({ ...form, password: v })} placeholder="leave blank to keep current" />
        <Columns sizes={[1, 1]}>
          <Checkbox label="admin role" value={form.is_admin} onChange={(v) => setForm({ ...form, is_admin: v })} />
          <Checkbox label="active" value={form.is_active} onChange={(v) => setForm({ ...form, is_active: v })} />
        </Columns>
      </Modal>

      <ConfirmDialog
        open={confirmDelete !== null}
        onConfirm={() => confirmDelete && doDelete(confirmDelete)}
        onCancel={() => setConfirmDelete(null)}
        title="Delete user?"
        message={`Permanently delete '${confirmDelete?.username ?? ''}'? This cannot be undone.`}
      />
    </Page>
  );
}

export default function UsersPage() {
  return (
    <ProtectedPage>
      <InnerUsersPage />
    </ProtectedPage>
  );
}