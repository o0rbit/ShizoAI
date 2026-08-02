import type { Metadata } from 'next';
import * as React from 'react';
import './globals.css';
import { AuthProvider } from '@/lib/auth';
import { CommandPalette } from '@/components/CommandPalette';
import { KeyboardShortcuts } from '@/components/KeyboardShortcuts';
import { ErrorBoundary } from '@/components/ErrorBoundary';

export const metadata: Metadata = {
  title: 'shizoai',
  description: 'shizoai crew orchestration',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <AuthProvider>
          <ErrorBoundary>
            {children}
            <CommandPalette />
            <KeyboardShortcuts />
          </ErrorBoundary>
        </AuthProvider>
      </body>
    </html>
  );
}