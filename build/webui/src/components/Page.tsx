'use client';
import * as React from 'react';
import { EmptyState } from '@/lib/ui';

interface PageShellProps {
  title: React.ReactNode;
  subtitle?: React.ReactNode;
  actions?: React.ReactNode;
  children?: React.ReactNode;
  status?: 'ok' | 'err' | 'warn' | 'info' | 'busy';
  statusText?: string;
}

export function Page({ title, subtitle, actions, children, status, statusText }: PageShellProps) {
  return (
    <div className="page">
      <div className="page-head">
        <div>
          <span className="page-title">{title}</span>
          {subtitle && <span className="page-subtitle">// {subtitle}</span>}
          {status && <span className={`status status-${status}`} style={{ marginLeft: 12 }}>{statusText ?? status}</span>}
        </div>
        {actions && <div className="page-actions">{actions}</div>}
      </div>
      <div className="page-body">{children}</div>
    </div>
  );
}

export function Panel({ title, children, actions }: { title: React.ReactNode; children?: React.ReactNode; actions?: React.ReactNode }) {
  return (
    <div className="panel">
      {(title || actions) && (
        <div className="panel-head" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span>{title}</span>
          {actions}
        </div>
      )}
      <div className="panel-body">{children}</div>
    </div>
  );
}

export function Empty({ children }: { children?: React.ReactNode }) {
  // Delegate to EmptyState for consistency across the UI.
  // If children is a string, use it as the title; otherwise use a default.
  const title = typeof children === 'string' ? `// ${children}` : '// no data';
  return <EmptyState title={title}>{children}</EmptyState>;
}

export function Loading({ children }: { children?: React.ReactNode }) {
  return <div className="loading">{children ?? 'loading...'}</div>;
}

export function ErrBanner({ children }: { children?: React.ReactNode }) {
  return <div className="err-banner">{children}</div>;
}

// ── Re-export UI primitives from @/lib/ui ──
export { Button, TextInput, TextArea, Selectbox, Multiselect, Checkbox, NumberInput, Metric, Expander, CodeBlock, Tabs, DataFrame, Columns, InfoBox, FileUploader, Progress, Spinner, DateInput, JSONView, Form } from '@/lib/ui';
export type { ButtonProps, TextInputProps, TextAreaProps, SelectboxProps, MultiselectProps, CheckboxProps, NumberInputProps } from '@/lib/ui';
