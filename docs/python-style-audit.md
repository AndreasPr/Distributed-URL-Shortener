# Python style audit

Source commit `bd206eb60de1ea20e537af2b750fa7652dbce596` (2026-12-17).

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
| Public modules missing docstrings | 22 |
| Public classes missing docstrings | 97 |
| Public functions missing docstrings | 321 |
| Functions missing complete annotations | 128 |
| Broad Exception handlers | 66 |
| Bare except handlers | 0 |
| Application asserts | 2 |
| Functions over 40 lines | 87 |
| From imports | 1198 |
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
| `app/cli.py` | `main` | 119 |
| `scripts/chaos/run.py` | `main` | 116 |
| `scripts/run_perf.py` | `main` | 113 |
| `app/middleware/rate_limiter.py` | `rate_limit_middleware` | 107 |
| `scripts/smoke_prod.py` | `smoke` | 105 |
| `app/middleware/hardening.py` | `install_error_handlers` | 104 |
| `app/services/user_auth.py` | `user_principal` | 104 |
| `app/services/url_service.py` | `shorten` | 102 |
| `app/services/usage.py` | `usage_snapshot` | 102 |
| `app/services/bulk_links.py` | `run_bulk` | 101 |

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

## Group B verification

The same inventory visited app/api, app/middleware, app/main.py,
app/hosted.py and app/cli.py on master `4b71939` and at `bd206eb`.
All public definitions have documentation without exemptions. The
40-line measurement includes the new docstrings.

| Measure | Before | After |
| --- | ---: | ---: |
| Python files | 12 | 12 |
| Lines over 80 | 0 | 0 |
| Public modules missing docstrings | 4 | 0 |
| Public classes missing docstrings | 13 | 0 |
| Public functions missing docstrings | 78 | 0 |
| Functions missing complete annotations | 57 | 0 |
| Broad Exception handlers | 22 | 22 |
| Bare except handlers | 0 | 0 |
| Application asserts | 0 | 0 |
| Functions over 40 lines | 13 | 27 |
| From imports | 262 | 268 |
| Module imports | 24 | 24 |
| Mutable defaults | 0 | 0 |

### Source comparison

The first comparison ignores only docstrings and annotations after
the decorator commit. The second includes the two opt-in exceptions
against the tooling commit, whose application code matches master.
The third applies just the 12 application diffs to a clean master tree
and uses the updated checker. Tooling and tests are reviewed separately.

```text
ae472ae5c240: 12 Python files checked, 0 differences
80886a1b7415: 12 Python files checked, 0 differences
4b719396e27b: 12 Python files checked, 0 differences
```

Reproduce from the branch using the unchanged default comparison first.

```bash
python scripts/verify_ast_equal.py ae472ae --ignore-docstrings --ignore-annotations
python scripts/verify_ast_equal.py 80886a1 --ignore-docstrings --ignore-annotations \
  --allow-annotation-imports --allow-response-model-none
```

Both API trust and workspace modules use datetime for timestamps. The
lifespan uses AsyncIterator. Rate limiting uses Callable for the fallback
clock, RequestResponseEndpoint for dispatch and Response for its result.

### HTTP contracts

FastAPI infers validation and a response schema from a return annotation.
These previously unmodeled operations now specify `response_model=None`
explicitly to preserve the original behavior.

```text
POST /shorten/anonymous
POST /urls/bulk/validate
POST /urls/bulk
GET /analytics/{short_code}
GET /urls
GET /health
GET /livez
GET /health/redis
GET /urls/{code}
PATCH /urls/{code}
POST /api-keys
GET /api-keys
GET /admin/keys
GET /admin/flagged
GET /urls/{code}/status
GET /admin/activity/{code}
GET /admin/flags
PATCH /admin/flags/{name}
GET /warnings/{code}
POST /warnings/{code}/continue
POST /reports
GET /admin/denylist
POST /admin/denylist
GET /admin/reports/{code}
GET /workspaces/{workspace_id}/audit
GET /me/export
GET /me
GET /workspaces
POST /workspaces
GET /workspaces/{workspace_id}/members
POST /workspaces/{workspace_id}/members
GET /workspaces/{workspace_id}/bio
PUT /workspaces/{workspace_id}/bio
```

The baseline and branch produced identical response snapshots for all
55 FastAPI method/path pairs, including the metrics route. The regression
test in `tests/test_group_b_contract.py` covers the response model, field
representation, status, class, model options and OpenAPI responses.

Use `python scripts/openapi_diff.py before.json after.json --allow-operation-descriptions`
with ordered exports from `app.main.app.openapi()`. The flag permits
operation-level prose in addition to schema descriptions. Without it the
original schema-only check applies. Response descriptions remain protected.
The form feed separates the public paragraph from implementation details.

```text
AccountDeletion: Confirm account deletion by entering DELETE exactly.
DevLogin: Select the local owner or viewer account. The owner is the default.
DomainInput: Provide a domain of up to 253 characters without a scheme or path.
InviteCreate: Invite an email address to a workspace. The default role is member.
KeyCreate: Name a key and choose one to three scopes from read, write and admin.
MemberPatch: Identify the member and the replacement workspace role.
ReportCreate: Report a short code for phishing, malware, spam or another concern.
Include the challenge response.
RolePatch: Choose the new role for the member named in the path.
WorkspaceCreate: Name a workspace and choose a slug of lowercase letters, digits and
single separating hyphens.
GET /auth/dev-users
POST /auth/dev-login
GET /me
DELETE /me
GET /workspaces
POST /workspaces
GET /workspaces/{workspace_id}/members
POST /workspaces/{workspace_id}/members
PATCH /workspaces/{workspace_id}/members
DELETE /workspaces/{workspace_id}/members
PATCH /workspaces/{workspace_id}/members/{user_id}
DELETE /workspaces/{workspace_id}/members/{user_id}
GET /workspaces/{workspace_id}/usage
GET /workspaces/{workspace_id}/bio
PUT /workspaces/{workspace_id}/bio
GET /warnings/{code}
POST /warnings/{code}/continue
POST /reports
GET /admin/denylist
POST /admin/denylist
DELETE /admin/denylist/{domain}
GET /admin/reports/{code}
POST /admin/links/{code}/disable
POST /admin/users/{user_id}/suspend
GET /workspaces/{workspace_id}/audit
GET /me/export
POST /unlock/{code}
POST /shorten
POST /shorten/anonymous
POST /urls/bulk/validate
POST /urls/bulk
GET /analytics/{short_code}
GET /urls
GET /health
GET /admin/usage
GET /status
GET /livez
GET /health/redis
GET /urls/{code}
PATCH /urls/{code}
DELETE /urls/{code}
POST /api-keys
GET /api-keys
GET /admin/keys
DELETE /admin/keys/{key_id}
DELETE /api-keys/{key_id}
GET /admin/flagged
POST /admin/flagged/{code}/review
GET /urls/{code}/status
GET /admin/activity/{code}
GET /{code}
GET /admin/flags
PATCH /admin/flags/{name}
GET /bio/{handle}
PASS: 9 schema descriptions changed, 54 operation descriptions changed, no other changes
```

The generated MCP manifest matched the committed copy. The existing API
contract fixture and API change log required no edits.

### Local checks

All 12 Group B modules imported in separate interpreters. Black, isort,
Flake8, mypy and pre-commit passed. The clean master unit run passed 993
tests at 94.81% coverage. The branch passed 1,020 at 94.82%, including 27
contract checks. The separate MCP suite passed 51 tests.

Docker did not start the new Prometheus, Ryuk and Valkey containers.
The full check timed out during Prometheus validation (exit 124).
Integration ended with 1 failure and 42 errors (make exit 2), including
Docker socket read timeouts. Neither Docker-backed gate is verified.
