# 0069. Console navigation and workspace controls

Accepted

## Context

The console had two brand marks and a native workspace selector in the top
bar. The reference groups workspace and profile controls in one sidebar.

## Decision

Use one sidebar layout, fixed at 256 px from 1024 px and presented as a
modal drawer below it. Keep workspace loading above the responsive branch
so opening the drawer does not reload the list. The owner chose **Console**
as the marketing action at every width.

| Reference | Adaptation and reason |
| --- | --- |
| Version, anycast and monthly usage | Omit unsupported claims and use Console under the brand. |
| Workspace picker | Radix keyboard menu for accessibility. Owners use the existing slug dialog. |
| Workspace figures | Only show supplied plans and explicitly scoped loaded counts. |
| Profile | Session identity and sign-out menu, with a local silhouette for privacy. |
| Navigation | Existing routes and role gates only. Keep creation in page headers and the palette. |

## Consequences

Desktop collapse is gone. Mobile users open the drawer to change workspace
or account. The comparison and browser checks are in the
[app fidelity report](../design-fidelity-app-report.md).
