# Python style audit

Source commit `4b3ec7b227d4fd444287320f9470fc9f11680fd9` (2026-12-16).

Tracked Python in app, eval, mcp-server/mcp_server and
scripts, recursively. Counts use working files and the HEAD
commit date. Run on a clean tree. Public excludes private
paths (except package initializers), private names and local
definitions. Annotations include returns and omit method
receivers. Asserts cover app and MCP. Imports count names.
Mutable defaults include collection literals, comprehensions,
nested tuples and direct calls to list, dict, set or
bytearray. Exception counts use syntax without alias
resolution.

| Measure | Count |
| --- | ---: |
| Python files | 128 |
| Lines over 80 | 19 |
| Public modules missing docstrings | 26 |
| Public classes missing docstrings | 110 |
| Public functions missing docstrings | 399 |
| Functions missing complete annotations | 185 |
| Broad Exception handlers | 66 |
| Bare except handlers | 0 |
| Application asserts | 2 |
| Functions over 40 lines | 73 |
| From imports | 1192 |
| Module imports | 217 |
| Mutable defaults | 0 |

## Longest functions

Lines from def to the final statement, including nested bodies.

| File | Function | Lines |
| --- | --- | ---: |
| `app/services/bio_pages.py` | `save_page` | 160 |
| `app/abuse/classifier.py` | `classify` | 141 |
| `scripts/check_readme.py` | `check` | 126 |
| `app/repositories/url_repository.py` | `list_recent` | 125 |
| `app/services/data_rights.py` | `purge_due` | 120 |
| `scripts/chaos/run.py` | `main` | 116 |
| `scripts/run_perf.py` | `main` | 113 |
| `app/cli.py` | `main` | 108 |
| `scripts/smoke_prod.py` | `smoke` | 105 |
| `app/services/user_auth.py` | `user_principal` | 104 |
| `app/services/url_service.py` | `shorten` | 102 |
| `app/services/usage.py` | `usage_snapshot` | 102 |
| `app/services/bulk_links.py` | `run_bulk` | 101 |
| `eval/abuse/run.py` | `evaluate` | 99 |
| `eval/abuse/report.py` | `main` | 97 |

## Group A verification

The audit's Inventory scanned 28 tracked Python files under app/core,
app/db, app/models, app/schemas, app/repositories, app/utils, app/cache and
app/kafka at master `5a16800` and after the changes. No exemptions were
needed. The length metric includes docstrings.

| Measure | Before | After |
| --- | ---: | ---: |
| Lines over 80 | 0 | 0 |
| Public modules missing docstrings | 22 | 0 |
| Public classes missing docstrings | 30 | 0 |
| Public functions missing docstrings | 46 | 0 |
| Functions missing complete annotations | 33 | 0 |
| Broad Exception handlers | 7 | 7 |
| Bare except handlers | 0 | 0 |
| Application asserts | 0 | 0 |
| Functions over 40 lines | 3 | 6 |
| From imports | 164 | 170 |
| Module imports | 13 | 13 |
| Mutable defaults | 0 | 0 |

At `91b446a`, ignoring only annotations and docstrings produced zero
differences against the corrected imports at `2b30ea5`. Against master,
the four differing modules contained six additional type imports. The
annotation-only check found no other changes in Group A.

TODO(Q3): In `app/services/url_service.py`, handle a missing row explicitly
after insertion or provide a repository variant with a non-null contract.
The cast in `043c81a` records the existing assumption and adds no runtime
check.

### OpenAPI

Compared ordered exports of `app.main.app.openapi()` from master and the
updated application with `python scripts/openapi_diff.py before.json
after.json`. All five descriptions were additions. The generated MCP
manifest, API contract fixture and API change log stayed unchanged.

```text
BulkRequest: Submit a nonempty list of link records within the import size limit.

Each record is validated separately.
PasswordInput: Supply a password of 6 to 128 characters and at most 512 UTF-8 bytes.
URLCreate: Shorten a public HTTP or HTTPS URL of up to 2048 characters.

An optional alias is case-sensitive. Expiry must include a time zone and
lie in the future.
URLPatch: Change at least one link field without replacing the destination.

Titles may contain up to 120 characters. A link accepts up to 10 distinct
tags.
URLResponse: Return the short code and, when available, its origin and agent label.
PASS: 5 schema descriptions changed, no other changes
```
