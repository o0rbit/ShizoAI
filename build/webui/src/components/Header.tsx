'use client';
import * as React from 'react';

interface HeaderUser {
  username: string;
  is_admin: boolean;
}

interface HeaderProps {
  user: HeaderUser | null;
  onSignOut: () => void;
  pageName?: string;
  buildLabel?: string;
}

export function Header({ user, onSignOut, pageName, buildLabel }: HeaderProps) {
  return (
    <header className="app-header">
      <div className="hdr-brand"><img src="/shizoai-logo.png" alt="ShizoAI" style={{ height: 32, width: 'auto', marginRight: 8, verticalAlign: 'middle' }} /><span style={{ color: 'var(--amber)' }}>SHIZOAI</span></div>
      <div className="hdr-meta">
        {pageName && <span>// {pageName}</span>}
        {buildLabel && <span>[{buildLabel}]</span>}
      </div>
      <div className="hdr-meta">
        {user ? (
          <div className="hdr-user">
            <span className="user-name">{user.username}</span>
            <span className={`user-role ${user.is_admin ? '' : 'guest'}`}>
              {user.is_admin ? 'ADMIN' : 'USER'}
            </span>
            <button className="hdr-button" onClick={onSignOut}>sign out</button>
          </div>
        ) : (
          <div className="hdr-user">
            <span className="hint">not signed in</span>
          </div>
        )}
      </div>
    </header>
  );
}
