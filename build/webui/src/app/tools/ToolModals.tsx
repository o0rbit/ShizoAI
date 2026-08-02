"use client";
import { Button, TextInput, TextArea, Selectbox, Modal, ConfirmDialog } from '@/lib/ui';

export type ToolForm = {
  name: string;
  description: string;
  code: string;
  category: string;
  parameters: string;
};

export type ToolModalProps = {
  form: ToolForm;
  setForm: (f: ToolForm | ((p: ToolForm) => ToolForm)) => void;
  toolCategories: { id: number; name: string }[];
};

export function CreateToolModal({
  open, onClose, onSubmit, form, setForm, toolCategories, busy,
}: ToolModalProps & { open: boolean; onClose: () => void; onSubmit: () => void; busy: boolean }) {
  if (!open) return null;
  return (
    <Modal open={open} onClose={onClose} title="create new tool" size="lg">
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
        <TextInput label="name *" value={form.name} onChange={(v) => setForm({ ...form, name: v })} required />
        <TextArea label="description" value={form.description} onChange={(v) => setForm({ ...form, description: v })} rows={2} />
        <Selectbox
          label="category"
          value={form.category || 'general'}
          onChange={(v) => setForm({ ...form, category: v })}
          options={[{ value: 'general', label: 'general' }, ...toolCategories.map((c) => ({ value: c.name, label: c.name }))]}
        />
        <TextArea label="python code" value={form.code} onChange={(v) => setForm({ ...form, code: v })} rows={6} />
        <TextArea label="parameters (JSON)" value={form.parameters} onChange={(v) => setForm({ ...form, parameters: v })} rows={3} />
      </div>
      <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8, marginTop: 12 }}>
        <Button label="cancel" variant="ghost" onClick={onClose}>cancel</Button>
        <Button label="create" variant="primary" onClick={onSubmit} disabled={!form.name || busy}>create</Button>
      </div>
    </Modal>
  );
}

export function EditToolModal({
  open, onClose, onSubmit, editTool, form, setForm, toolCategories, busy,
}: ToolModalProps & { open: boolean; onClose: () => void; onSubmit: () => void; editTool: any; busy: boolean }) {
  if (!open || !editTool) return null;
  return (
    <Modal open={open} onClose={onClose} title={`edit: ${editTool.name}`} size="lg">
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
        <TextInput label="name *" value={form.name} onChange={(v) => setForm({ ...form, name: v })} required />
        <TextArea label="description" value={form.description} onChange={(v) => setForm({ ...form, description: v })} rows={2} />
        <Selectbox
          label="category"
          value={form.category || 'general'}
          onChange={(v) => setForm({ ...form, category: v })}
          options={[{ value: 'general', label: 'general' }, ...toolCategories.map((c) => ({ value: c.name, label: c.name }))]}
        />
        <TextArea label="python code" value={form.code} onChange={(v) => setForm({ ...form, code: v })} rows={6} />
        <TextArea label="parameters (JSON)" value={form.parameters} onChange={(v) => setForm({ ...form, parameters: v })} rows={3} />
      </div>
      <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8, marginTop: 12 }}>
        <Button label="cancel" variant="ghost" onClick={onClose}>cancel</Button>
        <Button label="save" variant="primary" onClick={onSubmit} disabled={!form.name || busy}>save</Button>
      </div>
    </Modal>
  );
}

export function ToggleConfirmDialog({
  confirmToggle, onCancel, onConfirm,
}: { confirmToggle: any; onCancel: () => void; onConfirm: () => void }) {
  if (!confirmToggle) return null;
  return (
    <ConfirmDialog
      open={!!confirmToggle}
      onCancel={onCancel}
      onConfirm={onConfirm}
      title={confirmToggle.is_active ? 'disable tool' : 'enable tool'}
      message={`Are you sure you want to ${confirmToggle.is_active ? 'disable' : 'enable'} '${confirmToggle.name}'?`}
      variant={confirmToggle.is_active ? 'danger' : 'primary'}
    />
  );
}
