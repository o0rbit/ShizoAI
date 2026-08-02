'use client';
import { useEffect, useState } from 'react';
import { Page, ErrBanner, Empty, Panel } from '@/components/Page';
import { Button, TextInput, TextArea, Columns, DataFrame, Expander, Form, EmptyState, ConfirmButton, useToast, ToastContainer } from '@/lib/ui';
import { listCategories, createCategory, updateCategory, deleteCategory } from '@/lib/api';
import { t, useT } from '@/lib/i18n';
import { ProtectedPage } from "@/components/ProtectedPage";

function InnerCategoriesPage() {
  const [categories, setCategories] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const { toasts, push, pause, resume, dismiss } = useToast();
  const t = useT();

  async function refresh() {
    setBusy(true);
    setErr(null);
    try {
      const c = await listCategories();
      setCategories(c || []);
    } catch (e: any) {
      // 401 is handled globally by fetchApi via shizoai:auth-expired event
      if (e?.status !== 401) setErr(String(e?.message || e));
    }
    setBusy(false);
  }
  useEffect(() => { refresh(); }, []);

  async function doCreate() {
    if (!newName.trim()) { setErr('please enter a category name'); return; }
    setBusy(true);
    try {
      await createCategory({ name: newName, description: newDesc });
      push(`Category "${newName}" created`, 'success');
      setNewName(''); setNewDesc('');
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Create failed', 'error'); }
    setBusy(false);
  }

  async function doSave(c: any) {
    setBusy(true);
    try {
      await updateCategory(c.id, { name: c._name, description: c._desc });
      push(`Category saved`, 'success');
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Save failed', 'error'); }
    setBusy(false);
  }

  async function doDelete(c: any) {
    setBusy(true);
    try {
      await deleteCategory(c.id);
      push(`Category "${c.name}" deleted`, 'success');
      await refresh();
    } catch (e: any) { setErr(String(e?.message || e)); push('Delete failed', 'error'); }
    setBusy(false);
  }

  return (
    <Page
      title="categories"
      subtitle={t('page.categories')}
      status={err ? 'err' : 'ok'}
      statusText={err ? 'error' : `${categories.length} categories`}
    >
      <ToastContainer toasts={toasts} onPause={pause} onResume={resume} onDismiss={dismiss} />
      {err && <ErrBanner>{err}</ErrBanner>}

      <Panel title="// create category">
        <Form onSubmit={(e) => { e.preventDefault(); doCreate(); }}>
          <TextInput label={t('common.create')} value={newName} onChange={setNewName} placeholder="category name" required />
          <TextInput label="description" value={newDesc} onChange={setNewDesc} placeholder="optional description" />
          <Button label={t('common.create')} onClick={doCreate} type="submit" loading={busy} />
        </Form>
      </Panel>

      {categories.length === 0 ? (
        <EmptyState
          title="// no categories yet"
          message={t('common.empty')}
        />
      ) : (
        <DataFrame
          rows={categories.map(c => ({ ID: c.id, Name: c.name, Description: c.description || '—' }))}
          columns={['ID', 'Name', 'Description']}
          onRowClick={(row: any) => {
            const cat = categories.find(c => c.id === row.ID);
            if (cat) {
              setNewName(cat.name);
              setNewDesc(cat.description || '');
            }
          }}
        />
      )}

      {categories.map(c => (
        <Expander key={c.id} title={`// ${c.name}`} body={
          <>
            <TextInput label="name" value={c._name ?? c.name} onChange={(v) => { c._name = v; }} />
            <TextInput label="description" value={c._desc ?? c.description ?? ''} onChange={(v) => { c._desc = v; }} />
            <Columns sizes={[1, 1, 4]}>
              <Button label="💾 save" onClick={() => doSave(c)} loading={busy} />
              <ConfirmButton label="🗑 delete" confirmLabel="delete?" danger="danger" onConfirm={() => doDelete(c)} />
              <div />
            </Columns>
          </>
        } />
      ))}
    </Page>
  );
}

export default function CategoriesPage() {
  return (
    <ProtectedPage>
      <InnerCategoriesPage />
    </ProtectedPage>
  );
}