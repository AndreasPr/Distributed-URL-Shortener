# 0055: Safe proxy error pages and page-owned 404 handling

## Context

The frontend short-link proxy returned empty bodies for blocked, expired, missing
and unavailable links. Browsers displayed blank pages. Unknown Next routes also
entered the signed-in shell, which could start workspace requests and redirect an
anonymous visitor away from the actual 404 page.

## Decision

For 404/410/451/503 only, proxyShort returns a fixed semantic HTML document when
Accept includes text/html (case-insensitive). Other callers keep an empty body.
The optional Request argument preserves existing proxyShort(code) callers.
Status, Location and Retry-After pass through, with Cache-Control: no-store.
HTML never reflects the short code, upstream body, credentials or exception text.
It contains no script, inline style or third-party resource; nonce CSP is unchanged.

Use Next's not-found and error boundaries, not cosmetic /404 or /500 routes.
Only not-found.tsx emits data-relaymark-not-found. This DOM marker disappears on
unmount/navigation; no storage, URL parameter or path guessing controls it.
AppShell observes the marker and bypasses the workspace provider while it exists.
Initial WorkspaceIdentity and WorkspaceSwitcher effects check the same marker to
avoid starting requests before AppShell's observer runs. Without the marker their
existing request paths are unchanged. Leaving 404 remounts the ordinary provider
with empty initial context, so authenticated workspace requests resume normally.
The public path list, proxy auth checks, switching and refresh functions do not change.

Authorized additive shell changes (line numbers in this change):
- frontend/components/AppShell.tsx: line 45 imports the marker helper; lines 58–65
  observe its DOM lifetime; line 68 bypasses the shell/provider only while present.
- frontend/components/WorkspaceIdentity.tsx: line 2 imports the helper; line 26
  skips only the initial effect while the actual marker exists.
- frontend/components/WorkspaceSwitcher.tsx: line 2 imports the helper; line 21
  skips only the initial effect under that same condition.

## Consequences

Browser users receive a useful explanation without changing HTTP semantics.
Headless/non-HTML consumers and redirects retain their existing behavior.
Missing pages do not fake identity, and authenticated pages retain their guards.
Error UI receives only a retry callback and fixed copy, not error details.

The direct API/Render origin retains its existing JSON responses. No API policy,
CSP, provider, storage, retry policy, invitation flow or backend feature is added.
Runtime errors may still be logged by Next itself; this decision concerns what the
page displays, not suppression of framework diagnostics.
