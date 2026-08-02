'use client';
/* eslint-disable @typescript-eslint/no-explicit-any */
import * as React from 'react';

// =============================================================================
// RETRO UI COMPONENTS — streamlit-inspired primitives
// =============================================================================

// ── Button ──
export interface ButtonProps {
  key?: any;
  label: any;
  onClick?: any;
  variant?: any;
  disabled?: any;
  title?: any;
  type?: any;
  fullWidth?: any;
  loading?: any;
  children?: any;
}
export function Button({ label, onClick, variant = 'primary', disabled, title, type = 'button', fullWidth, loading }: ButtonProps) {
  const cls = `btn ${variant === 'primary' ? 'btn-primary' : variant === 'ghost' ? 'btn-ghost' : variant === 'danger' ? 'btn-danger' : variant === 'sm' ? 'btn-sm' : ''} ${fullWidth ? 'btn-full' : ''}`;
  return (
    <button className={cls} onClick={onClick} disabled={disabled || loading} title={title} type={type} style={fullWidth ? { width: '100%', justifyContent: 'center' } : undefined}>
      {loading ? '... ' : ''}{label}
    </button>
  );
}

// ── TextInput ──
export interface TextInputProps {
  key?: any;
  label?: any;
  value: any;
  onChange: (v: string) => any;
  placeholder?: string;
  type?: any;
  required?: boolean;
  disabled?: any;
  hint?: string;
  fullWidth?: boolean;
}
export function TextInput({ label, value, onChange, placeholder, type = 'text', required, disabled, hint, fullWidth }: TextInputProps) {
  return (
    <div className="form-row" style={fullWidth ? { width: '100%' } : undefined}>
      {label && <label>// {label}</label>}
      <input
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        required={required}
        disabled={disabled}
        autoComplete="off"
      />
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}

// ── TextArea ──
export interface TextAreaProps {
  label?: string;
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
  rows?: number;
  disabled?: boolean;
  hint?: string;
  required?: boolean;
}
export function TextArea({ label, value, onChange, placeholder, rows = 4, disabled, hint, required }: TextAreaProps) {
  return (
    <div className="form-row">
      {label && <label>// {label}{required ? ' *' : ''}</label>}
      <textarea
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        rows={rows}
        disabled={disabled}
        required={required}
      />
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}

// ── Selectbox ──
export interface SelectboxProps<T = string> {
  label?: string;
  value: T;
  onChange: (v: T) => void;
  options: Array<{ value: T; label: string }>;
  disabled?: boolean;
  hint?: string;
}
export function Selectbox<T = string>({ label, value, onChange, options, disabled, hint }: SelectboxProps<T>) {
  return (
    <div className="form-row">
      {label && <label>// {label}</label>}
      <select
        value={value as any}
        onChange={(e) => onChange(e.target.value as any)}
        disabled={disabled}
      >
        {options.map((o, i) => (
          <option key={i} value={o.value as any}>{o.label}</option>
        ))}
      </select>
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}

// ── Multiselect ──
export interface MultiselectProps<T = string> {
  label?: string;
  values: T[];
  onChange: (v: T[]) => void;
  options: Array<{ value: T; label: string }>;
  hint?: string;
}
export function Multiselect<T = string>({ label, values, onChange, options, hint }: MultiselectProps<T>) {
  function toggle(v: T) {
    if (values.includes(v)) onChange(values.filter(x => x !== v));
    else onChange([...values, v]);
  }
  const selected = options.filter(o => values.includes(o.value));
  return (
    <div className="form-row">
      {label && <label>// {label}</label>}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4, padding: '6px', border: '1px solid var(--border)', background: 'var(--bg-0)', minHeight: 32 }}>
        {selected.length === 0 ? (
          <span className="hint">— none —</span>
        ) : (
          selected.map(o => (
            <span
              key={o.value as any}
              onClick={() => toggle(o.value)}
              style={{ background: 'var(--amber-dim)', color: 'var(--fg-bright)', padding: '1px 6px', fontSize: 11, cursor: 'pointer' }}
            >{o.label} ×</span>
          ))
        )}
      </div>
      <details style={{ marginTop: 4 }}>
        <summary className="hint" style={{ cursor: 'pointer' }}>+ options</summary>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4, marginTop: 4 }}>
          {options.map(o => (
            <label key={o.value as any} style={{ fontSize: 11, color: 'var(--fg-1)', display: 'flex', alignItems: 'center', gap: 4 }}>
              <input type="checkbox" checked={values.includes(o.value)} onChange={() => toggle(o.value)} />
              {o.label}
            </label>
          ))}
        </div>
      </details>
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}

// ── Checkbox ──
export interface CheckboxProps {
  label?: string;
  value: boolean;
  onChange: (v: boolean) => void;
  disabled?: boolean;
  hint?: string;
}
export function Checkbox({ label, value, onChange, disabled }: CheckboxProps) {
  return (
    <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12, color: 'var(--fg-0)', cursor: disabled ? 'not-allowed' : 'pointer', opacity: disabled ? 0.5 : 1 }}>
      <input type="checkbox" checked={value} onChange={(e) => onChange(e.target.checked)} disabled={disabled} />
      <span>{label}</span>
    </label>
  );
}

// ── NumberInput ──
export interface NumberInputProps {
  label?: string;
  value: number;
  onChange: (v: number) => void;
  min?: number;
  max?: number;
  step?: number;
  disabled?: boolean;
  hint?: string;
}
// ── NumberInput ──
export function NumberInput({ label, value, onChange, min, max, step = 1, disabled, hint }: NumberInputProps) {
  return (
    <div className="form-row">
      {label && <label>// {label}</label>}
      <input
        type="number"
        value={value}
        min={min}
        max={max}
        step={step}
        disabled={disabled}
        onChange={(e) => onChange(Number(e.target.value))}
      />
      {hint && <div className="hint">{hint}</div>}
    </div>
  );
}

// ── Metric ──
export function Metric({ label, value, delta }: { label: string; value: string | number; delta?: string }) {
  return (
    <div className="panel" style={{ padding: 8 }}>
      <div className="panel-head" style={{ borderBottom: 'none', padding: 0, marginBottom: 4 }}>// {label}</div>
      <div style={{ fontSize: 24, fontWeight: 700, color: 'var(--amber)' }}>{value}</div>
      {delta && <div className="hint" style={{ marginTop: 2 }}>{delta}</div>}
    </div>
  );
}

// ── Expander ──
export function Expander({ title, defaultOpen, children, body, key }: { title: string; defaultOpen?: boolean; children?: any; body?: any; key?: any }) {
  // body: explicit-content prop (workaround for TS children-inference quirk with
  // multi-line JSX containing template literals + conditional expressions).
  // Pass as <Expander title="..." body={<><Component/></>} /> if children is rejected.
  const _body = body ?? children;
  return (
    <details open={defaultOpen} style={{ marginTop: 8, marginBottom: 8 }}>
      <summary className="hint" style={{ cursor: 'pointer', padding: 4, color: 'var(--amber-dim)' }}>▸ {title}</summary>
      <div style={{ padding: 8, border: '1px dashed var(--border)', marginTop: 4 }}>
        {_body}
      </div>
    </details>
  );
}

// ── Code block ──
export function CodeBlock({ value, language }: { value: string; language?: string }) {
  return (
    <pre className="kv" style={{ background: 'var(--bg-0)', border: '1px solid var(--border)', padding: 10, fontSize: 11, overflow: 'auto', maxHeight: 400, whiteSpace: 'pre-wrap' }}>
      {value}
    </pre>
  );
}

// ── Tabs ──
export function Tabs({ tabs, active, onChange, children }: { tabs: string[]; active: number; onChange: (i: number) => void; children?: React.ReactNode }) {
  // Normalize children — accept single child or array
  const arr = React.Children.toArray(children);
  return (
    <div>
      <div style={{ display: 'flex', borderBottom: '1px solid var(--border-bright)' }}>
        {tabs.map((t, i) => (
          <button
            key={i}
            onClick={() => onChange(i)}
            className={`hdr-button`}
            style={{
              background: i === active ? 'var(--amber-dim)' : 'transparent',
              color: i === active ? 'var(--amber)' : 'var(--fg-1)',
              border: 'none',
              borderBottom: i === active ? '2px solid var(--amber)' : '2px solid transparent',
              borderRadius: 0,
              padding: '6px 14px',
              fontSize: 12,
            }}
          >
            {t}
          </button>
        ))}
      </div>
      <div style={{ padding: 12 }}>{arr[active] ?? null}</div>
    </div>
  );
}

// ── DataFrame ──
export function DataFrame({ rows, columns, emptyText, onRowClick }: {
  rows: any[];
  columns?: string[];
  emptyText?: string;
  onRowClick?: (row: any, i: number) => void;
}) {
  if (rows.length === 0) {
    return <div className="empty">{emptyText ?? '// no data'}</div>;
  }
  const cols = columns ?? Object.keys(rows[0]);
  return (
    <div style={{ overflow: 'auto', maxHeight: 480, border: '1px solid var(--border)' }}>
      <table>
        <thead>
          <tr>
            {cols.map(c => <th key={c}>{c}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i} onClick={onRowClick ? () => onRowClick(row, i) : undefined} style={{ cursor: onRowClick ? 'pointer' : undefined }}>
              {cols.map(c => <td key={c}>{String(row[c] ?? '')}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ── Columns ──
export function Columns({ sizes, children }: { sizes?: number[]; children?: React.ReactNode[] }) {
  const safeChildren = children ?? [];
  const gridTemplate = (sizes ?? safeChildren.map(() => 1)).map(s => `${s}fr`).join(' ');
  return (
    <div style={{ display: 'grid', gridTemplateColumns: gridTemplate, gap: 12, marginBottom: 10 }}>
      {safeChildren.map((c, i) => <div key={i}>{c}</div>)}
    </div>
  );
}

// ── InfoBox / Notice ──
export function InfoBox({ kind, children }: { kind: 'info' | 'success' | 'warning' | 'error'; children?: React.ReactNode }) {
  const cls = kind === 'error' ? 'err-banner' : kind === 'success' ? 'status-ok' : kind === 'warning' ? 'status-warn' : 'status-info';
  return <div className={cls} style={{ padding: 8, margin: '6px 0' }}>{children}</div>;
}

// ── FileUploader (drag/drop area) ──
export function FileUploader({ onFile, accept }: { onFile: (f: File) => void; accept?: string }) {
  return (
    <input
      type="file"
      accept={accept}
      onChange={(e) => {
        const f = e.target.files?.[0];
        if (f) onFile(f);
      }}
      style={{ display: 'block', margin: '8px 0' }}
    />
  );
}

// ── Progress ──
export function Progress({ value, text }: { value: number; text?: string }) {
  const pct = Math.max(0, Math.min(100, value));
  return (
    <div style={{ margin: '8px 0' }}>
      <div style={{ height: 14, background: 'var(--bg-0)', border: '1px solid var(--border)', position: 'relative' }}>
        <div style={{ width: `${pct}%`, height: '100%', background: 'var(--green)' }} />
      </div>
      {text && <div className="hint" style={{ marginTop: 2 }}>{text}</div>}
    </div>
  );
}

// ── Spinner / Loading ──
export function Spinner({ text }: { text?: string }) {
  return <div className="loading">{text ?? "loading..."}</div>;
}

// ── DateInput ──
export function DateInput({ value, onChange, label }: { value: string; onChange: (v: string) => void; label?: string }) {
  return (
    <div className="form-row">
      {label && <label>// {label}</label>}
      <input type="date" value={value} onChange={(e) => onChange(e.target.value)} />
    </div>
  );
}

// ── JSON display ──
export function JSONView({ value }: { value: any }) {
  return <CodeBlock value={JSON.stringify(value, null, 2)} />;
}

// ── Form (form element wrapper) ──
export function Form({ onSubmit, children }: { onSubmit: (e: React.FormEvent) => void; children?: React.ReactNode }) {
  return <form onSubmit={onSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>{children}</form>;
}

// ═══════════════════════════════════════════════════════════════
//  Phase 1.2 — Additional components for streamlit parity
// ═══════════════════════════════════════════════════════════════

// ── Modal / Dialog ──
export function Modal({
  open, onClose, title, children, actions, size = 'md',
}: {
  open: boolean;
  onClose: () => void;
  title: React.ReactNode;
  children?: React.ReactNode;
  actions?: React.ReactNode;
  size?: 'sm' | 'md' | 'lg';
}) {
  React.useEffect(() => {
    if (!open) return;
    const onEsc = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose(); };
    window.addEventListener('keydown', onEsc);
    return () => window.removeEventListener('keydown', onEsc);
  }, [open, onClose]);
  if (!open) return null;
  const widthMap = { sm: 360, md: 560, lg: 820 };
  return (
    <div className="modal-overlay" onClick={onClose}>
      <div
        className="modal-box"
        style={{ width: widthMap[size] }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-head">
          <span className="modal-title">{title}</span>
          <button className="hdr-button" onClick={onClose} aria-label="Close">×</button>
        </div>
        <div className="modal-body">{children}</div>
        {actions && <div className="modal-actions">{actions}</div>}
      </div>
    </div>
  );
}

// ── Confirm dialog (delete-confirmation pattern) ──
export function ConfirmDialog({
  open, onConfirm, onCancel, title = 'Confirm', message, variant = 'danger',
}: {
  open: boolean;
  onConfirm: () => void;
  onCancel: () => void;
  title?: string;
  message: React.ReactNode;
  variant?: 'danger' | 'primary';
}) {
  return (
    <Modal
      open={open}
      onClose={onCancel}
      title={title}
      size="sm"
      actions={
        <>
          <button className="btn btn-ghost" onClick={onCancel}>cancel</button>
          <button className={`btn btn-${variant}`} onClick={onConfirm}>confirm</button>
        </>
      }
    >
      <p style={{ color: 'var(--fg-0)' }}>{message}</p>
    </Modal>
  );
}

// ── Slider / Range ──
export function Slider({
  label, value, onChange, min = 0, max = 100, step = 1, hint,
}: {
  label?: string;
  value: number;
  onChange: (v: number) => void;
  min?: number;
  max?: number;
  step?: number;
  hint?: string;
}) {
  return (
    <div className="form-row">
      {label && <label>// {label}</label>}
      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
        <input
          type="range"
          min={min}
          max={max}
          step={step}
          value={value}
          onChange={(e) => onChange(Number(e.target.value))}
          style={{ flex: 1, accentColor: 'var(--amber)' }}
        />
        <span style={{ minWidth: 48, textAlign: 'right', color: 'var(--amber)' }}>{value}</span>
      </div>
      {hint && <div className="hint">{hint}</div>}
    </div>
  );
}

// ── TagInput (comma-separated tags, like Streamlit text_input with split) ──
export function TagInput({
  label, value, onChange, placeholder, hint,
}: {
  label?: string;
  value: string[];
  onChange: (tags: string[]) => void;
  placeholder?: string;
  hint?: string;
}) {
  const [text, setText] = React.useState(value.join(', '));
  React.useEffect(() => { setText(value.join(', ')); }, [value]);
  const commit = () => {
    const tags = text.split(',').map((s) => s.trim()).filter(Boolean);
    onChange(Array.from(new Set(tags)));
  };
  return (
    <div className="form-row">
      {label && <label>// {label}</label>}
      <input
        type="text"
        value={text}
        placeholder={placeholder ?? 'tag1, tag2, tag3'}
        onChange={(e) => setText(e.target.value)}
        onBlur={commit}
        onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); commit(); } }}
      />
      {hint && <div className="hint">{hint}</div>}
    </div>
  );
}

// ── Markdown preview (textarea + live preview) ──
export function MarkdownEditor({
  value, onChange, rows = 12, label = 'Markdown',
}: {
  value: string;
  onChange: (v: string) => void;
  rows?: number;
  label?: string;
}) {
  return (
    <div className="form-row">
      <label>// {label}</label>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
        <TextArea
          value={value}
          onChange={onChange}
          rows={rows}
          placeholder="# Title\n\nMarkdown content..."
        />
        <div
          className="panel"
          style={{ minHeight: 240, maxHeight: 480, overflow: 'auto', padding: 12 }}
          dangerouslySetInnerHTML={{
            __html: renderSimpleMarkdown(value),
          }}
        />
      </div>
    </div>
  );
}

function renderSimpleMarkdown(md: string): string {
  if (!md) return '<span class="hint">// preview</span>';
  // Minimal markdown renderer — headings, lists, code, bold, italic, links.
  // Security: strip <script> and inline event handlers.
  const escape = (s: string) => s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
  let h = escape(md);
  h = h.replace(/```([\s\S]*?)```/g, (_, c) => `<pre class="kv" style="background:var(--bg-0);padding:8px;border:1px solid var(--border);white-space:pre-wrap;">${c}</pre>`);
  h = h.replace(/^### (.+)$/gm, '<h3 style="color:var(--amber);margin:8px 0;">$1</h3>');
  h = h.replace(/^## (.+)$/gm,  '<h2 style="color:var(--amber);margin:10px 0;">$1</h2>');
  h = h.replace(/^# (.+)$/gm,   '<h1 style="color:var(--amber);margin:12px 0;">$1</h1>');
  h = h.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  h = h.replace(/\*(.+?)\*/g, '<em>$1</em>');
  h = h.replace(/`([^`]+)`/g, '<code style="background:var(--bg-0);padding:1px 4px;">$1</code>');
  h = h.replace(/\[(.+?)\]\((.+?)\)/g, '<a href="$2" target="_blank" rel="noreferrer" style="color:var(--cyan);">$1</a>');
  h = h.replace(/^- (.+)$/gm, '<li style="margin-left:16px;">$1</li>');
  h = h.replace(/\n/g, '<br/>');
  return h;
}

// ── Download button (replacement for st.download_button) ──
export function DownloadButton({
  data, filename, mime = 'application/octet-stream', label, variant = 'primary',
}: {
  data: string | Blob;
  filename: string;
  mime?: string;
  label: string;
  variant?: 'primary' | 'ghost' | 'danger';
}) {
  const onClick = () => {
    const blob = data instanceof Blob ? data : new Blob([data], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };
  return <button className={`btn btn-${variant}`} onClick={onClick}>{label}</button>;
}

// ── QR Code display (uses inline SVG from data URI; no extra deps) ──
export function QRCodePlaceholder({ url, size = 160 }: { url: string; size?: number }) {
  // Minimal placeholder — real QR generation should happen server-side or via lib.
  // We render a clear "[ QR: <url> ]" hint instead.
  return (
    <div
      style={{
        width: size, height: size,
        border: '1px dashed var(--border)',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        background: 'var(--bg-0)', color: 'var(--fg-2)',
        fontSize: 10, padding: 8, textAlign: 'center',
      }}
    >
      [QR<br/>{url.slice(0, 32)}…]
    </div>
  );
}

// ── Toast notification (top-right) ──
export interface Toast {
  id: number;
  kind: 'info' | 'success' | 'warning' | 'error';
  message: string;
  /** ms remaining before auto-dismiss; -1 means paused (hovered) */
  remaining?: number;
}

export function useToast() {
  const [toasts, setToasts] = React.useState<Toast[]>([]);
  // Track mounted state to avoid setState-after-unmount warnings.
  const mountedRef = React.useRef(true);
  // Track timers per toast id so we can pause/resume on hover.
  const timersRef = React.useRef<Map<number, { remaining: number; startedAt: number; timer?: ReturnType<typeof setTimeout> }>>(new Map());

  React.useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      // Clear all pending timers
      for (const t of timersRef.current.values()) {
        if (t.timer) clearTimeout(t.timer);
      }
      timersRef.current.clear();
    };
  }, []);

  const push = (message: string, kind: 'info' | 'success' | 'warning' | 'error' = 'info', durationMs = 4500) => {
    if (!mountedRef.current) return;
    const id = Date.now() + Math.random();
    const entry: Toast = { id, kind, message };
    setToasts((t) => [...t, entry]);
    const startedAt = Date.now();
    const timer = setTimeout(() => {
      if (!mountedRef.current) return;
      setToasts((t) => t.filter((x) => x.id !== id));
      timersRef.current.delete(id);
    }, durationMs);
    timersRef.current.set(id, { remaining: durationMs, startedAt, timer });
  };

  const pause = (id: number) => {
    const t = timersRef.current.get(id);
    if (t?.timer) {
      clearTimeout(t.timer);
      t.timer = undefined;
      t.remaining = Math.max(0, t.remaining - (Date.now() - t.startedAt));
    }
  };
  const resume = (id: number) => {
    const t = timersRef.current.get(id);
    if (t && !t.timer && t.remaining > 0) {
      t.startedAt = Date.now();
      t.timer = setTimeout(() => {
        if (!mountedRef.current) return;
        setToasts((cur) => cur.filter((x) => x.id !== id));
        timersRef.current.delete(id);
      }, t.remaining);
    }
  };
  const dismiss = (id: number) => {
    const t = timersRef.current.get(id);
    if (t?.timer) clearTimeout(t.timer);
    timersRef.current.delete(id);
    setToasts((cur) => cur.filter((x) => x.id !== id));
  };

  return { toasts, push, pause, resume, dismiss };
}
export function ToastContainer({
  toasts, onPause, onResume, onDismiss,
}: {
  toasts: Toast[];
  onPause?: (id: number) => void;
  onResume?: (id: number) => void;
  onDismiss?: (id: number) => void;
}) {
  return (
    <div className="toast-stack">
      {toasts.map((t) => (
        <div
          key={t.id}
          className={`toast toast-${t.kind}`}
          onMouseEnter={() => onPause?.(t.id)}
          onMouseLeave={() => onResume?.(t.id)}
          onClick={() => onDismiss?.(t.id)}
          style={{ cursor: onDismiss ? 'pointer' : undefined }}
        >
          {t.message}
        </div>
      ))}
    </div>
  );
}

// ── useLocalStorage hook (SSR-safe, reactive) ──
export function useLocalStorage<T>(key: string, initial: T): [T, (v: T | ((prev: T) => T)) => void] {
  const [value, setValue] = React.useState<T>(() => {
    if (typeof window === 'undefined') return initial;
    try {
      const raw = localStorage.getItem(key);
      return raw === null ? initial : (JSON.parse(raw) as T);
    } catch {
      return initial;
    }
  });

  // Re-read on storage events from other tabs
  React.useEffect(() => {
    if (typeof window === 'undefined') return;
    const handler = (e: StorageEvent) => {
      if (e.key !== key || e.newValue === null) return;
      try { setValue(JSON.parse(e.newValue) as T); } catch {}
    };
    window.addEventListener('storage', handler);
    return () => window.removeEventListener('storage', handler);
  }, [key]);

  const setValueAndStore = React.useCallback((v: T | ((prev: T) => T)) => {
    setValue((prev) => {
      const next = typeof v === 'function' ? (v as (prev: T) => T)(prev) : v;
      try { localStorage.setItem(key, JSON.stringify(next)); } catch {}
      // Dispatch event so other hooks in this tab update too
      if (typeof window !== 'undefined') {
        window.dispatchEvent(new StorageEvent('storage', { key, newValue: JSON.stringify(next) }));
      }
      return next;
    });
  }, [key]);

  return [value, setValueAndStore];
}

// ── useTheme hook (wraps Sidebar theme logic) ──
export function useTheme() {
  const [theme, setTheme] = useLocalStorage<string>('shizoai.theme', 'default');

  React.useEffect(() => {
    if (typeof document === 'undefined') return;
    const themes: Record<string, string> = {
      default: '',
      solarized: ':root{--bg-0:#002b36;--bg-1:#073642;--bg-2:#0a4554;--bg-3:#0d5466;--amber:#b58900;--cyan:#268bd2;--green:#859900;--red:#dc322f;--fg-0:#eee8d5;--fg-1:#93a1a1;--fg-2:#586e75;--border:#0d5466;--border-bright:#268bd2}',
      monokai: ':root{--bg-0:#1e1f1c;--bg-1:#272822;--bg-2:#2e2f28;--bg-3:#3e3d32;--amber:#fd971f;--cyan:#66d9ef;--green:#a6e22e;--red:#f92672;--fg-0:#f8f8f2;--fg-1:#cfcfc2;--fg-2:#75715e;--border:#3e3d32;--border-bright:#fd971f}',
      light: ':root{--bg-0:#ffffff;--bg-1:#f6f6f6;--bg-2:#ececec;--bg-3:#e0e0e0;--amber:#cc7a00;--cyan:#0088cc;--green:#228b22;--red:#cc2222;--fg-0:#222;--fg-1:#444;--fg-2:#888;--border:#d0d0d0;--border-bright:#888}',
    };
    const css = themes[theme] ?? '';
    let styleEl = document.getElementById('shizoai-theme-style') as HTMLStyleElement | null;
    if (!styleEl) {
      styleEl = document.createElement('style');
      styleEl.id = 'shizoai-theme-style';
      document.head.appendChild(styleEl);
    }
    styleEl.textContent = css;
  }, [theme]);

  return { theme, setTheme, THEMES: Object.keys({ default: 1, solarized: 1, monokai: 1, light: 1 }) };
}

// ── Skeleton (loading placeholder) ──
export function Skeleton({ width = '100%', height = 14 }: { width?: string | number; height?: string | number }) {
  return <div className="skeleton" style={{ width, height }} />;
}

// ═══════════════════════════════════════════════════════════════
//  Phase 4 UI-Tuning — Power Components for Data Display
// ═══════════════════════════════════════════════════════════════

// ── DataTable: full-featured sortable, filterable, selectable table ──
export interface DataTableColumn<T = any> {
  key: string;
  label: React.ReactNode;
  /** accessor; if omitted, row[key] is used */
  accessor?: (row: T) => any;
  /** render cell content */
  render?: (row: T, value: any) => React.ReactNode;
  /** enable sorting on this column */
  sortable?: boolean;
  /** custom sort comparator */
  sortFn?: (a: T, b: T) => number;
  /** fixed width, e.g. '120px' */
  width?: string | number;
  /** alignment */
  align?: 'left' | 'center' | 'right';
  /** CSS className on the cells */
  className?: string;
  /** show header tooltip */
  hint?: string;
}
export interface DataTableProps<T = any> {
  rows: T[];
  columns: DataTableColumn<T>[];
  /** row key extractor */
  rowKey?: (row: T, i: number) => string | number;
  /** empty state */
  emptyText?: React.ReactNode;
  /** row click */
  onRowClick?: (row: T) => void;
  /** selection */
  selectable?: boolean;
  selectedKeys?: (string | number)[];
  onSelectionChange?: (keys: (string | number)[]) => void;
  /** row class for visual variants */
  rowClassName?: (row: T) => string | undefined;
  /** sticky thead */
  stickyHeader?: boolean;
  /** max body height for scroll */
  maxHeight?: number | string;
  /** pagination */
  pageSize?: number;
  /** caption shown above */
  caption?: React.ReactNode;
  /** compact mode — tighter rows */
  compact?: boolean;
}
export function DataTable<T = any>({
  rows, columns, rowKey, emptyText, onRowClick,
  selectable, selectedKeys = [], onSelectionChange, rowClassName,
  stickyHeader = true, maxHeight = 540, pageSize, caption, compact = false,
}: DataTableProps<T>) {
  const [sortKey, setSortKey] = React.useState<string | null>(null);
  const [sortDir, setSortDir] = React.useState<'asc' | 'desc'>('asc');
  const [page, setPage] = React.useState(0);

  const keyOf = React.useCallback((row: T, i: number) => {
    if (rowKey) return rowKey(row, i);
    if (typeof row === 'object' && row !== null && 'id' in (row as any)) return (row as any).id;
    return i;
  }, [rowKey]);

  const sorted = React.useMemo(() => {
    if (!sortKey) return rows;
    const col = columns.find(c => c.key === sortKey);
    if (!col) return rows;
    const dir = sortDir === 'asc' ? 1 : -1;
    const cmp = col.sortFn ?? ((a: T, b: T) => {
      const av = col.accessor ? col.accessor(a) : (a as any)[sortKey];
      const bv = col.accessor ? col.accessor(b) : (b as any)[sortKey];
      if (av == null && bv == null) return 0;
      if (av == null) return -1 * dir;
      if (bv == null) return 1 * dir;
      if (typeof av === 'number' && typeof bv === 'number') return (av - bv) * dir;
      return String(av).localeCompare(String(bv)) * dir;
    });
    return [...rows].sort(cmp);
  }, [rows, columns, sortKey, sortDir]);

  const pageRows = React.useMemo(() => {
    if (!pageSize) return sorted;
    const start = page * pageSize;
    return sorted.slice(start, start + pageSize);
  }, [sorted, page, pageSize]);

  const totalPages = pageSize ? Math.max(1, Math.ceil(sorted.length / pageSize)) : 1;
  const visibleRows = pageSize ? pageRows : sorted;

  const toggleSort = (col: DataTableColumn<T>) => {
    if (!col.sortable) return;
    if (sortKey === col.key) {
      setSortDir(d => d === 'asc' ? 'desc' : 'asc');
    } else {
      setSortKey(col.key);
      setSortDir('asc');
    }
    setPage(0);
  };

  const selectedSet = new Set(selectedKeys);
  const allVisibleSelected = visibleRows.length > 0 && visibleRows.every((r, i) => selectedSet.has(keyOf(r, i)));
  const someVisibleSelected = visibleRows.some((r, i) => selectedSet.has(keyOf(r, i)));

  const toggleAll = () => {
    if (!onSelectionChange) return;
    if (allVisibleSelected) {
      const visibleKeys = new Set(visibleRows.map((r, i) => keyOf(r, i)));
      onSelectionChange(selectedKeys.filter(k => !visibleKeys.has(k)));
    } else {
      const newKeys = visibleRows.map((r, i) => keyOf(r, i));
      const merged = Array.from(new Set([...selectedKeys, ...newKeys]));
      onSelectionChange(merged);
    }
  };

  const toggleOne = (k: string | number) => {
    if (!onSelectionChange) return;
    if (selectedSet.has(k)) onSelectionChange(selectedKeys.filter(x => x !== k));
    else onSelectionChange([...selectedKeys, k]);
  };

  if (rows.length === 0) {
    return <div className="empty">{emptyText ?? '// no data'}</div>;
  }

  const tableStyle: React.CSSProperties = {
    width: '100%',
    borderCollapse: 'collapse',
    fontSize: compact ? 11 : 12,
  };
  const wrapStyle: React.CSSProperties = {
    overflow: 'auto',
    maxHeight,
    border: '1px solid var(--border)',
    background: 'var(--bg-0)',
  };
  if (stickyHeader) {
    // ensure sticky works inside scroll container
    wrapStyle.position = 'relative';
  }

  return (
    <div>
      {caption && <div className="caption" style={{ marginBottom: 6 }}>{caption}</div>}
      <div style={wrapStyle}>
        <table style={tableStyle}>
          <thead>
            <tr>
              {selectable && (
                <th style={{ width: 32, textAlign: 'center', position: stickyHeader ? 'sticky' : undefined, top: 0, background: 'var(--bg-2)', zIndex: 2 }}>
                  <input type="checkbox" checked={allVisibleSelected} ref={(el) => { if (el) el.indeterminate = !allVisibleSelected && someVisibleSelected; }} onChange={toggleAll} />
                </th>
              )}
              {columns.map(col => {
                const isSorted = sortKey === col.key;
                const arrow = isSorted ? (sortDir === 'asc' ? ' ▲' : ' ▼') : '';
                return (
                  <th
                    key={col.key}
                    style={{
                      width: col.width,
                      textAlign: col.align ?? 'left',
                      cursor: col.sortable ? 'pointer' : 'default',
                      userSelect: 'none',
                      position: stickyHeader ? 'sticky' : undefined,
                      top: 0,
                      background: 'var(--bg-2)',
                      zIndex: 1,
                    }}
                    onClick={() => toggleSort(col)}
                    title={col.hint}
                  >
                    {col.label}{arrow}
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {visibleRows.map((row, i) => {
              const k = keyOf(row, i);
              const isSel = selectedSet.has(k);
              const cls = rowClassName ? rowClassName(row) : undefined;
              return (
                <tr
                  key={k}
                  className={cls}
                  onClick={onRowClick ? () => onRowClick(row) : undefined}
                  style={{
                    cursor: onRowClick ? 'pointer' : 'default',
                    background: isSel ? 'rgba(255,176,0,0.08)' : undefined,
                  }}
                >
                  {selectable && (
                    <td style={{ width: 32, textAlign: 'center' }} onClick={(e) => { e.stopPropagation(); toggleOne(k); }}>
                      <input type="checkbox" checked={isSel} onChange={() => toggleOne(k)} />
                    </td>
                  )}
                  {columns.map(col => {
                    const raw = col.accessor ? col.accessor(row) : (row as any)[col.key];
                    return (
                      <td
                        key={col.key}
                        style={{ textAlign: col.align ?? 'left' }}
                        className={col.className}
                      >
                        {col.render ? col.render(row, raw) : (raw === null || raw === undefined ? <span style={{ color: 'var(--fg-2)' }}>—</span> : String(raw))}
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {pageSize && totalPages > 1 && (
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 8, fontSize: 11 }}>
          <span className="hint">{sorted.length} rows · page {page + 1} / {totalPages}</span>
          <div style={{ display: 'flex', gap: 4 }}>
            <button className="btn btn-sm" disabled={page === 0} onClick={() => setPage(p => Math.max(0, p - 1))}>‹ prev</button>
            <button className="btn btn-sm" disabled={page >= totalPages - 1} onClick={() => setPage(p => Math.min(totalPages - 1, p + 1))}>next ›</button>
          </div>
        </div>
      )}
    </div>
  );
}

// ── StatusPill: coloured pill with optional pulse ──
export interface StatusPillProps {
  status: string;
  /** explicit color, otherwise map known statuses */
  color?: string;
  pulse?: boolean;
  icon?: React.ReactNode;
  label?: string; // override displayed text
}
const STATUS_COLOR_MAP: Record<string, string> = {
  // generic
  active: 'var(--green)',
  enabled: 'var(--green)',
  running: 'var(--amber)',
  pending: 'var(--cyan)',
  paused: 'var(--fg-2)',
  disabled: 'var(--fg-2)',
  completed: 'var(--green)',
  done: 'var(--green)',
  success: 'var(--green)',
  failed: 'var(--red)',
  error: 'var(--red)',
  cancelled: 'var(--fg-1)',
  canceled: 'var(--fg-1)',
  // kanban
  backlog: 'var(--fg-2)',
  todo: '#3b82f6',
  'in_progress': 'var(--amber)',
  inprogress: 'var(--amber)',
  review: '#8b5cf6',
  // roles
  admin: 'var(--amber)',
  editor: 'var(--cyan)',
  viewer: 'var(--green)',
};
export function StatusPill({ status, color, pulse = false, icon, label }: StatusPillProps) {
  const safeStatus = status ?? 'unknown';
  const c = color ?? STATUS_COLOR_MAP[safeStatus.toLowerCase()] ?? 'var(--fg-1)';
  const shouldPulse = pulse || ['running', 'in_progress', 'pending', 'active'].includes(safeStatus.toLowerCase());
  return (
    <span
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 4,
        padding: '1px 8px',
        border: `1px solid ${c}`,
        color: c,
        background: `${c}14`,
        fontSize: 10,
        fontWeight: 600,
        letterSpacing: '0.05em',
        textTransform: 'uppercase',
        whiteSpace: 'nowrap',
        fontFamily: 'var(--font-mono)',
      }}
    >
      {icon ?? (
        <span
          style={{
            width: 6, height: 6, borderRadius: '50%',
            background: c,
            boxShadow: shouldPulse ? `0 0 6px ${c}` : undefined,
            animation: shouldPulse ? 'pulse-dot 1.4s ease-in-out infinite' : undefined,
          }}
        />
      )}
      {label ?? status}
    </span>
  );
}

// ── CopyButton ──
export interface CopyButtonProps {
  value: string;
  label?: string;
  /** show toast on copy */
  showToast?: (msg: string, kind?: 'info' | 'success' | 'warning' | 'error') => void;
  /** mask value (e.g. for secrets) */
  masked?: boolean;
  title?: string;
}
export function CopyButton({ value, label = 'copy', showToast, masked, title }: CopyButtonProps) {
  const [copied, setCopied] = React.useState(false);
  const doCopy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      showToast?.(`copied: ${masked ? '***' : value.length > 40 ? value.slice(0, 36) + '…' : value}`, 'success');
      setTimeout(() => setCopied(false), 1500);
    } catch (e) {
      showToast?.('copy failed', 'error');
    }
  };
  return (
    <button
      className={`btn btn-sm ${copied ? 'btn-primary' : 'btn-ghost'}`}
      onClick={doCopy}
      title={title ?? `Copy: ${masked ? '***' : value}`}
      style={{ padding: '0 6px', fontSize: 10 }}
    >
      {copied ? '✓ copied' : label}
    </button>
  );
}

// ── ConfirmButton: button with built-in confirm step ──
export interface ConfirmButtonProps {
  label: string;
  confirmLabel?: string;
  onConfirm: () => void | Promise<void>;
  variant?: 'primary' | 'ghost' | 'danger';
  /** 'danger' (red) or 'warning' (amber) confirm style */
  danger?: 'danger' | 'warning' | 'safe';
  /** message to show in confirm step */
  message?: React.ReactNode;
  disabled?: boolean;
  title?: string;
  fullWidth?: boolean;
}
export function ConfirmButton({
  label, confirmLabel = 'confirm', onConfirm, variant = 'ghost',
  danger = 'danger', message, disabled, title, fullWidth,
}: ConfirmButtonProps) {
  const [step, setStep] = React.useState<'idle' | 'confirm' | 'busy'>('idle');
  const btnRef = React.useRef<HTMLButtonElement>(null);
  const doClick = async () => {
    if (step === 'idle') {
      setStep('confirm');
      setTimeout(() => setStep(s => s === 'confirm' ? 'idle' : s), 4000);
      return;
    }
    if (step === 'confirm') {
      setStep('busy');
      try { await onConfirm(); } finally { setStep('idle'); }
    }
  };
  // Keyboard: Enter triggers confirm-step (then Enter again → fire onConfirm).
  // Power-user shortcut: first focus the button, hit Enter twice.
  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      doClick();
    }
    if (e.key === 'Escape' && step === 'confirm') {
      // Cancel pending confirm-step
      e.preventDefault();
      setStep('idle');
    }
  };
  const color = danger === 'danger' ? 'var(--red)' : danger === 'warning' ? 'var(--amber)' : 'var(--cyan)';
  const cls = step === 'confirm'
    ? (danger === 'danger' ? 'btn-danger' : danger === 'warning' ? 'btn-primary' : 'btn-primary')
    : (variant === 'danger' ? 'btn-danger' : variant === 'primary' ? 'btn-primary' : 'btn-ghost');
  return (
    <button
      ref={btnRef}
      className={`btn ${cls}`}
      onClick={doClick}
      onKeyDown={onKeyDown}
      disabled={disabled || step === 'busy'}
      title={title ?? (step === 'confirm' ? 'click again (or press Enter) to confirm' : label)}
      style={{
        ...(step === 'confirm' ? { borderColor: color, color, background: `${color}22` } : {}),
        ...(fullWidth ? { width: '100%', justifyContent: 'center' } : {}),
      }}
    >
      {step === 'busy' ? '... ' : ''}
      {step === 'confirm' ? `⚠ ${confirmLabel}?` : label}
    </button>
  );
}

// ── EmptyState: rich empty placeholder with optional CTA ──
export interface EmptyStateProps {
  title?: string;
  message?: React.ReactNode;
  /** Optional fallback — rendered inside the box below title/message */
  children?: React.ReactNode;
  action?: { label: string; onClick: () => void };
  icon?: React.ReactNode;
  variant?: 'default' | 'search' | 'filter' | 'success';
}
export function EmptyState({ title = '// nothing here yet', message, children, action, icon, variant = 'default' }: EmptyStateProps) {
  const iconMap: Record<string, string> = {
    default: '[ ∅ ]',
    search: '[ ⌕ ]',
    filter: '[ ⊘ ]',
    success: '[ ✓ ]',
  };
  return (
    <div
      style={{
        padding: '32px 16px',
        textAlign: 'center',
        border: '1px dashed var(--border)',
        background: 'var(--bg-1)',
        color: 'var(--fg-1)',
        fontFamily: 'var(--font-mono)',
      }}
    >
      <div style={{ fontSize: 22, color: 'var(--amber)', marginBottom: 8 }}>
        {icon ?? iconMap[variant]}
      </div>
      <div style={{ color: 'var(--fg-0)', fontSize: 13, marginBottom: 4 }}>{title}</div>
      {message && <div style={{ fontSize: 11, color: 'var(--fg-1)', marginBottom: action ? 12 : 0 }}>{message}</div>}
      {children && <div style={{ marginTop: 8 }}>{children}</div>}
      {action && (
        <button className="btn btn-primary btn-sm" onClick={action.onClick} style={{ marginTop: 4 }}>
          {action.label}
        </button>
      )}
    </div>
  );
}

// ── FilterBar: composable search + chips + sort ──
export interface FilterChip {
  key: string;
  label: string;
  value: string | number | boolean | null;
  group?: string; // group chips together visually
  color?: string;
}
export interface FilterBarProps {
  search?: string;
  onSearchChange?: (v: string) => void;
  searchPlaceholder?: string;
  chips?: FilterChip[];
  onChipToggle?: (chip: FilterChip) => void;
  onClearAll?: () => void;
  sortOptions?: Array<{ value: string; label: string }>;
  sortValue?: string;
  onSortChange?: (v: string) => void;
  /** extra controls (e.g. selectbox) */
  children?: React.ReactNode;
  /** result count */
  resultCount?: number;
  totalCount?: number;
}
export function FilterBar({
  search, onSearchChange, searchPlaceholder = 'search…',
  chips = [], onChipToggle, onClearAll,
  sortOptions, sortValue, onSortChange,
  children, resultCount, totalCount,
}: FilterBarProps) {
  const hasActiveChips = chips.some(c => c.value === true || (c.value !== false && c.value != null && c.value !== '__all__'));
  const hasActiveSearch = search && search.trim().length > 0;
  const hasAnything = hasActiveChips || hasActiveSearch || (sortValue && sortValue !== sortOptions?.[0]?.value);
  return (
    <div
      className="filter-bar"
      style={{
        display: 'flex',
        flexWrap: 'wrap',
        gap: 8,
        alignItems: 'center',
        padding: '8px 10px',
        border: '1px solid var(--border)',
        background: 'var(--bg-1)',
        marginBottom: 10,
      }}
    >
      {onSearchChange && (
        <input
          type="text"
          placeholder={`// ${searchPlaceholder}`}
          value={search ?? ''}
          onChange={(e) => onSearchChange(e.target.value)}
          style={{ minWidth: 180, flex: '0 1 240px' }}
        />
      )}
      {chips.map(chip => {
        const active = chip.value === true || (chip.value !== false && chip.value != null && chip.value !== '__all__');
        return (
          <button
            key={chip.key}
            className={`btn btn-sm ${active ? 'btn-primary' : 'btn-ghost'}`}
            onClick={() => onChipToggle?.(chip)}
            style={{
              padding: '2px 8px',
              fontSize: 10,
              ...(chip.color && active ? { borderColor: chip.color, color: chip.color, background: `${chip.color}22` } : {}),
            }}
            title={chip.group ? `group: ${chip.group}` : undefined}
          >
            {chip.label}
          </button>
        );
      })}
      {children}
      <div style={{ flex: 1 }} />
      {sortOptions && onSortChange && (
        <select value={sortValue ?? sortOptions[0]?.value} onChange={(e) => onSortChange(e.target.value)} style={{ minWidth: 120 }}>
          {sortOptions.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>
      )}
      {resultCount != null && totalCount != null && (
        <span className="hint" style={{ fontSize: 10 }}>
          {resultCount} / {totalCount}
        </span>
      )}
      {onClearAll && hasAnything && (
        <button className="btn btn-sm btn-ghost" onClick={onClearAll} title="clear all filters" style={{ fontSize: 10 }}>
          ✕ clear
        </button>
      )}
    </div>
  );
}

// ── KeyValueList: vertical list of key-value pairs ──
export interface KeyValueItem {
  key: string;
  label?: string;
  value: React.ReactNode;
  /** render value as plain string, enables copy + mask */
  rawValue?: string;
  masked?: boolean;
  mono?: boolean;
  /** max length before ellipsis-truncate (full shown in tooltip) */
  truncate?: number;
}
export interface KeyValueListProps {
  items: KeyValueItem[];
  /** 1 or 2 columns layout */
  columns?: 1 | 2;
  showToast?: (msg: string, kind?: 'info' | 'success' | 'warning' | 'error') => void;
}
export function KeyValueList({ items, columns = 2, showToast }: KeyValueListProps) {
  const layoutCols = columns === 2 ? 'repeat(2, 1fr)' : '1fr';
  return (
    <div style={{ display: 'grid', gridTemplateColumns: layoutCols, gap: 8 }}>
      {items.map((item, i) => {
        const display = item.rawValue
          ? (item.masked ? '••••••••' : item.truncate && item.rawValue.length > item.truncate
              ? item.rawValue.slice(0, item.truncate) + '…'
              : item.rawValue)
          : null;
        return (
          <div key={i} style={{ padding: '6px 8px', border: '1px solid var(--border)', background: 'var(--bg-0)', minWidth: 0 }}>
            <div style={{ color: 'var(--fg-2)', fontSize: 9, textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 2 }}>
              {item.label ?? item.key}
            </div>
            <div style={{
              display: 'flex', alignItems: 'center', gap: 6, minWidth: 0,
              fontFamily: item.mono === false ? undefined : 'var(--font-mono)',
              fontSize: 12, color: 'var(--fg-0)',
            }}>
              <span
                style={{
                  flex: 1, minWidth: 0,
                  overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
                }}
                title={item.rawValue ?? (typeof item.value === 'string' ? item.value : undefined)}
              >
                {item.value ?? display ?? <span style={{ color: 'var(--fg-2)' }}>—</span>}
              </span>
              {item.rawValue && (
                <CopyButton value={item.rawValue} masked={item.masked} showToast={showToast} />
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}

// ── RelativeTime: human-readable "3m ago" / "in 2h" ──
export function RelativeTime({ iso, future = false, refreshMs = 30000 }: { iso?: string | number | null; future?: boolean; refreshMs?: number }) {
  const [, setTick] = React.useState(0);
  React.useEffect(() => {
    const i = setInterval(() => setTick(t => t + 1), refreshMs);
    return () => clearInterval(i);
  }, [refreshMs]);
  if (!iso) return <span style={{ color: 'var(--fg-2)' }}>—</span>;
  const ts = typeof iso === 'number' ? iso : new Date(iso).getTime();
  if (isNaN(ts)) return <span style={{ color: 'var(--fg-2)' }}>—</span>;
  const diff = Date.now() - ts;
  const abs = Math.abs(diff);
  const future_ = diff < 0;
  const past = !future && !future_;
  let value: string;
  if (abs < 60_000) value = `${Math.round(abs / 1000)}s`;
  else if (abs < 3_600_000) value = `${Math.round(abs / 60_000)}m`;
  else if (abs < 86_400_000) value = `${Math.round(abs / 3_600_000)}h`;
  else if (abs < 30 * 86_400_000) value = `${Math.round(abs / 86_400_000)}d`;
  else value = new Date(ts).toISOString().slice(0, 10);
  let prefix: string;
  let color: string;
  if (future_) { prefix = 'in '; color = 'var(--cyan)'; }
  else if (past) { prefix = ''; color = 'var(--fg-1)'; }
  else { prefix = ''; color = 'var(--amber)'; }
  return (
    <span style={{ color, fontSize: 11 }} title={new Date(ts).toISOString()}>
      {prefix}{value}{past ? ' ago' : ''}
    </span>
  );
}

// ── Sparkline: tiny inline SVG trend chart ──
export function Sparkline({ values, width = 80, height = 24, color }: { values: number[]; width?: number; height?: number; color?: string }) {
  if (!values || values.length === 0) return null;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const stepX = values.length > 1 ? width / (values.length - 1) : 0;
  const points = values.map((v, i) => {
    const x = i * stepX;
    const y = height - ((v - min) / range) * height;
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(' ');
  const stroke = color ?? 'var(--cyan)';
  return (
    <svg width={width} height={height} style={{ verticalAlign: 'middle' }}>
      <polyline points={points} fill="none" stroke={stroke} strokeWidth={1.2} strokeLinejoin="round" strokeLinecap="round" />
    </svg>
  );
}

// ── GroupBy: utility component for grouping lists ──
export interface GroupSection<T> {
  key: string;
  label: React.ReactNode;
  rows: T[];
}
export function GroupList<T>({
  groups, renderRow, emptyText, defaultOpen = true,
}: {
  groups: GroupSection<T>[];
  renderRow: (row: T, groupKey: string) => React.ReactNode;
  emptyText?: React.ReactNode;
  defaultOpen?: boolean;
}) {
  const [openMap, setOpenMap] = React.useState<Record<string, boolean>>(() => {
    const m: Record<string, boolean> = {};
    groups.forEach(g => { m[g.key] = defaultOpen; });
    return m;
  });
  if (groups.length === 0) return <EmptyState title="// no groups" message={emptyText} />;
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
      {groups.map(g => {
        const isOpen = openMap[g.key];
        return (
          <div key={g.key} style={{ border: '1px solid var(--border)', background: 'var(--bg-0)' }}>
            <button
              className="btn btn-ghost"
              onClick={() => setOpenMap(m => ({ ...m, [g.key]: !m[g.key] }))}
              style={{
                width: '100%', justifyContent: 'space-between', padding: '6px 10px',
                borderRadius: 0, border: 'none', borderBottom: isOpen ? '1px solid var(--border)' : 'none',
              }}
            >
              <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <span style={{ color: 'var(--amber)' }}>{isOpen ? '▼' : '▶'}</span>
                <span style={{ color: 'var(--fg-0)' }}>{g.label}</span>
              </span>
              <span className="hint">{g.rows.length}</span>
            </button>
            {isOpen && (
              <div style={{ padding: 4 }}>
                {g.rows.length === 0 ? <div className="hint" style={{ padding: 8 }}>// empty</div> : g.rows.map((r, i) => renderRow(r, g.key))}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
