"use client";
/**
 * ProtectedPage — Phase 26 (2026-07-24)
 *
 * Wraps every authenticated webui page so that NO page content renders
 * before we have a confirmed authenticated user from AuthProvider.
 *
 * Behaviour:
 *   - Loading state (auth still resolving /api/auth/me) → render <Loading />
 *   - No user (401 / not authenticated) → render <LoginScreen /> and
 *     DO NOT render the children. This is the protection guarantee.
 *   - User is authenticated → render the children.
 *
 * Usage:
 *   import { ProtectedPage } from "@/components/ProtectedPage";
 *
 *   export default function SomeToolPage() {
 *     return (
 *       <ProtectedPage>
 *         <Page title="tool">…</Page>
 *       </ProtectedPage>
 *     );
 *   }
 *
 * IMPORTANT: this wrapper exists because the previous setup only protected
 * the root "/" route (via Shell in app/page.tsx). Every direct URL access
 * to /crews, /agents, /tools, /knowledge, /llm, /kanban, etc. used to
 * render the full page UI even when the user was not authenticated
 * (they just saw "401 Not authenticated" errors from the API calls).
 * This is the same hardening pattern the other o0rb apps have: except for
 * the /login page, NO other page should leak its UI to anonymous users.
 */
import { useAuth } from "@/lib/auth";
import { LoginScreen } from "@/components/LoginScreen";
import { Loading } from "@/components/Page";
import type { ReactNode } from "react";

export function ProtectedPage({ children }: { children: ReactNode }) {
  const auth = useAuth();

  // Render children ALWAYS — the fiber tree stays stable across all auth
  // state transitions (loading→authed, etc.) which prevents React error
  // #310 ("Rendered more hooks than during the previous render").
  // We just hide the children with CSS while we don't know yet whether
  // the user is authenticated.
  return (
    <div style={{ position: 'relative', minHeight: '100vh' }}>
      {!auth.loading && auth.user ? (
        <div className="protected-page-children">{children}</div>
      ) : auth.loading ? (
        <Loading>authenticating...</Loading>
      ) : (
        <LoginScreen />
      )}
    </div>
  );
}
