# 0054: Permission-gated member identity fields

## Context

The existing workspace member endpoint exposed identifiers, roles and dates. Owners
need recognizable names when confirming role changes or removals; admins need them
to interpret audit actors. Invitations are only pending records.

## Decision

Add nullable email and display_name using an outer join to User, after the existing
workspace boundary check. Return values only when Principal.allows("keys:manage")
is true. Member/viewer callers and insufficiently scoped API keys receive null.
Keep all existing permissions, fields, statuses, last-owner protection and removal
key revocation. The UI uses shared identity for controls and the server remains
authoritative. Preserve the existing members(id) client signature; typed response
interfaces describe the documented contract at its consumers.

## Consequences

Owners/admins can recognize members without introducing a user directory. Other
roles retain identifier-based labels. Email/display names are rendered as text.
Audit actor names resolve only against current membership; former users remain
explicitly unknown. No invitation acceptance, cancellation, sending, billing or
new membership lifecycle is implemented.
