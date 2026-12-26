# Python style audit

Source commit `d7da02a9fb038a0cf225a2647fdd40e902697afe` (2026-12-18).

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
| Provider schema exceptions | 12 |
| Python files | 128 |
| Lines over 80 | 1 |
| Public modules missing docstrings | 0 |
| Public classes missing docstrings | 0 |
| Public functions missing docstrings | 0 |
| Functions missing complete annotations | 0 |
| Broad Exception handlers | 66 |
| Bare except handlers | 0 |
| Application asserts | 2 |
| Functions over 40 lines | 124 |
| From imports | 1244 |
| Module imports | 217 |
| Mutable defaults | 0 |

## Longest functions

Lines from def to the final statement, including nested bodies.

| File | Function | Lines |
| --- | --- | ---: |
| `app/services/bio_pages.py` | `save_page` | 199 |
| `app/abuse/classifier.py` | `classify` | 165 |
| `scripts/chaos/run.py` | `main` | 139 |
| `app/services/data_rights.py` | `purge_due` | 138 |
| `app/services/bulk_links.py` | `run_bulk` | 137 |
| `scripts/check_readme.py` | `check` | 135 |
| `app/services/user_auth.py` | `user_principal` | 132 |
| `app/services/url_service.py` | `shorten` | 131 |
| `scripts/run_perf.py` | `main` | 128 |
| `app/services/entitlements.py` | `workspace_usage` | 127 |
| `scripts/smoke_prod.py` | `smoke` | 127 |
| `app/repositories/url_repository.py` | `list_recent` | 125 |
| `eval/abuse/run.py` | `evaluate` | 125 |
| `app/cli.py` | `main` | 119 |
| `app/services/usage.py` | `usage_snapshot` | 116 |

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

Resolved in Q3a. URLService now raises RuntimeError if the newly inserted
password-protected link cannot be reloaded before its hash is stored.
The caller remains responsible for rollback.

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

## Group C verification

The baseline is master `c3b816b`. The service inventory uses
`scripts/style_audit.py` and its `Inventory.scan` on the same 12 files at
both revisions. The table excludes the approved route edit and verifier.
All public definitions count, including overrides and short helpers.

| Measure | Before | After |
| --- | ---: | ---: |
| Python files | 12 | 12 |
| Public modules missing docstrings | 2 | 0 |
| Public classes missing docstrings | 13 | 0 |
| Public functions missing docstrings | 60 | 0 |
| Functions missing complete annotations | 25 | 0 |
| Lines over 80 | 0 | 0 |
| Broad Exception handlers | 8 | 8 |
| Bare except handlers | 0 | 0 |
| Application asserts | 1 | 1 |
| Functions over 40 lines | 9 | 13 |
| From imports | 163 | 182 |
| Module imports | 16 | 16 |
| Mutable defaults | 0 | 0 |

The length measure includes documentation and multiline annotations.
The existing broad handlers, assertion and control flow remain intact.

### Imports and type boundaries

The imports in `c63872f` and `6233e6b` precede the service documentation
commit `bc5bb33`. All are direct imports. The two service cast imports
arrived with their uses in `d23de99`.

| File under app/services | Added imports and use |
| --- | --- |
| analytics_service.py | `datetime.datetime` for recorded click times |
| bio_pages.py | `collections.abc.Callable` for the validation constructor, `Mapping` for headers, `Sequence` for joined results, `datetime.date` for counter days, `typing.Self` for the validated entry, `sqlalchemy.engine.Row` for the outer join, `sqlalchemy.orm.Session` for persistence, `app.api.principal.Principal` for the editor and `typing.cast` for constructor calls |
| bulk_links.py | `collections.abc.Callable` for validation, `Mapping` for raw cells and headers, `Sequence` for ordered submissions, `sqlalchemy.orm.Session` for reads and writes, `app.api.principal.Principal` for the caller, `app.models.identity.User` for the quota owner and `typing.cast` for constructors and the inserted row |
| entitlements.py | `sqlalchemy.sql.ColumnElement` for boolean stock predicates and `typing.Any` for heterogeneous values in the serialized plan and declaration dictionaries unpacked into Pydantic |

The optional verdict is expressed as a union of joined row shapes.
An explicit local result annotation allows both the null page and the
saved editor view. No function exemptions or type ignores were added.

### Casts

| File and line | Expression and guarantee |
| --- | --- |
| bio_pages.py:547 | `cast(Callable[..., URLCreate], URLCreate)` parses destination text before the denylist check. |
| bio_pages.py:593 | The same constructor accepts raw text when creating the link. |
| bulk_links.py:141 | `cast(Callable[..., URLCreate], URLCreate)` invokes Pydantic on raw URL and expiry cells. |
| bulk_links.py:149 | The same constructor validates the alias against the parsed destination. |
| bulk_links.py:262–263 | `cast(URL, db.scalar(...))` reads the same workspace and code immediately after `URLRepository.create_with_code` returned from a successful `INSERT … RETURNING` in this transaction. |

The constructor casts describe the callable that accepts unparsed input.
They leave input values untouched and do not guarantee validation succeeds.
Invalid cells still follow the existing validation path.

### Changes outside the group

The isolated route commit `2ab06a8` adds `from typing import cast` in
`app/api/routes.py` and wraps only the result at lines 276–279 in the
existing return type `dict[str, list[dict[str, str | int | None]]]`.
The only call in `bulk_create` passes `commit=True`. In
`app/services/bulk_links.py:233–237`, only `if not commit` returns the
preview. Invalid creation requests raise HTTP 422. Success returns the
created rows at lines 317–327. The route decorator and signature are intact.

The exact mypy override in `pyproject.toml` covers the package initializer
and eleven named modules. Tooling commit `16d03ef` adds an opt-in
`--allow-typing-cast` check to `scripts/verify_ast_equal.py` and 12 tests
in `tests/test_group_c_casts.py`. It recognizes a narrow set of type
expressions and checks the wrapped expression against the original AST.
It cannot establish database or validation guarantees on its own.

### Exceptions left for Q3

- TODO(Q3): Split `run_bulk` into separate preview and create functions,
  or give it a typed result per mode, then remove the route cast.
- No nullable database lookup was exempted. Revisit the heterogeneous
  catalog with separate typed records when structural changes are allowed.

### AST comparisons

Documentation and annotation commit against the final import commit,
using only `--ignore-docstrings --ignore-annotations`:

```text
6233e6b6c271: 12 Python files checked, 0 differences
```

Service casts against the documentation commit, then the route cast
against the service casts, using only `--allow-typing-cast`:

```text
bc5bb330f31b: 2 Python files checked, 0 differences
app/api/routes.py: from typing import cast
app/api/routes.py:277: cast to dict[str, list[dict[str, str | int | None]]]
d23de99d7c43: 1 Python files checked, 0 differences
```

Full application comparison using both ignore flags plus
`--allow-annotation-imports --allow-typing-cast`. The first comparison
starts after the tooling changes. The second uses a temporary copy with
only the application diff against master, excluding the verifier and its
new test file. Neither comparison exempts changes to route decorators.

```text
16d03ef8e3bf: 13 Python files checked, 0 differences
c3b816b0e882: 13 Python files checked, 0 differences
```

### Ordered OpenAPI comparison

Default `scripts/openapi_diff.py` output, with no operation exception:

```text
AttributionCounts: Link counts grouped by creation source, including unknown origins.
DeclaredView: A feature and whether its limit is currently enforced.
Input: A destination and security check token for a new short link.
Meter: Usage and limit for one resource. Usage may be unavailable.
PlanView: A plan identifier and whether the plan is active or planned.
WorkspaceUsage: The workspace plan, usage limits and link counts by creation source.
PASS: 6 schema descriptions changed, no other changes
```

All six descriptions were absent on master. The generated frontend MCP
manifest matched byte for byte. The tracked API contract fixture is
`mcp-server/tests/fixtures/api-contract.json`. No separate frontend
API contract fixture was found. No fixture or API change log edits
were needed.

### Local checks

Clean master passed 1,020 unit tests at 94.80%. At `2ab06a8`,
`make check` passed 1,032 tests at 94.82% with 297 uncovered statements
in both runs. Prometheus validated 24 rules. The combined integration run
passed 1,075 tests at 95.05% against the unchanged 93.6% floor. The
separately gated concurrent PostgreSQL reservation test also passed.
MCP passed 51 tests. The focused bulk, attribution and contract run passed
115 tests, including all 27 Group B contract checks.

All 12 modules imported in separate interpreters. Black, isort, Flake8,
mypy (100 application and evaluation files, 14 MCP files) and all five
pre-commit checks passed on the completed changes. Intermediate commits
deferred unused-import lint or mypy until the dependent annotations and
casts landed. No hook configuration changed.

## Group D verification

Master `aa9ab03` is the baseline. The inventory uses the same ten service
paths with `scripts/style_audit.py` and its `Inventory.scan` before and after
the change. No public definitions were exempted.

| Measure | Before | After |
| --- | ---: | ---: |
| Python files | 10 | 10 |
| Public modules missing docstrings | 1 | 0 |
| Public classes missing docstrings | 10 | 0 |
| Public functions missing docstrings | 47 | 0 |
| Functions missing complete annotations | 13 | 0 |
| Lines over 80 | 0 | 0 |
| Broad Exception handlers | 8 | 8 |
| Bare except handlers | 0 | 0 |
| Application asserts | 1 | 1 |
| Functions over 40 lines | 11 | 16 |
| From imports | 159 | 161 |
| Module imports | 21 | 21 |
| Mutable defaults | 0 | 0 |

The length measure includes docstrings and multiline annotations. No
handler or function was refactored. The two strict definition checks in
`pyproject.toml` cover exactly the ten Group D module names.

### Imports and casts

Import commit `2a6ba93` adds only two names in
`app/services/link_passwords.py`. `collections.abc.Callable` describes the
clock and Redis operation. `collections.abc.Iterator` describes the
verification slot context manager's yield. The callback uses the existing
cache type variable to preserve its result type. No API imports, protocols,
dependencies or type ignores were added. The existing dynamic claim types
in JWT verification and account provisioning accommodate arbitrary provider
extensions.

No new casts were required. The existing `cast(URL, self.repo.get_for_edit(...))`
in `app/services/url_service.py:228` remains unchanged after reservation.

### AST and API checks

Documentation commit `21f6316` against the import commit using
`--ignore-docstrings --ignore-annotations`:

```text
2a6ba934160e: 10 Python files checked, 0 differences
```

Master comparison with the same options plus
`--allow-annotation-imports --allow-typing-cast`:

```text
app/services/link_passwords.py: from collections.abc import Callable
app/services/link_passwords.py: from collections.abc import Iterator
aa9ab039e865: 10 Python files checked, 0 differences
```

Ordered exports compared using the default `scripts/openapi_diff.py` mode:

```text
FlagChange: Enable or disable a feature with a reason of up to 200 characters.
PASS: 1 schema descriptions changed, no other changes
```

The description was absent on master. The handlers returning
`admin_view` and `list_recent_urls` already had explicit contracts.
No route, response schema or operation description changed. The generated
`frontend/lib/mcp-manifest.json` matched byte for byte. The tracked
`mcp-server/tests/fixtures/api-contract.json` and `docs/api-changes.md`
are unchanged. No separate frontend API contract fixture was found.

### Exceptions left for Q3

No new typing exceptions. Keep the Group A follow-up for the existing
post-insert lookup in `URLService.shorten`. The service still attempts
click publication before its final expiry check. A valid snapshot load
can return true even when a concurrent local write supersedes it. These
are observations about execution order, with no policy change inferred.

### Local checks

All ten modules imported in fresh interpreters. Black, isort, Flake8 at
80 columns, mypy (100 application and evaluation files) and all five
pre-commit checks passed on the completed Python changes. The import-only
commit deferred unused-import lint until the annotations landed.
The MCP gate passed 51 tests. Clean master passed 1,032 unit tests at
94.82%. The branch passed 1,032 at 94.84%. The coverage floor is unchanged.

Both Docker-backed gates remain unverified. Docker reported new Prometheus,
Ryuk and Valkey containers in Created state. After the unit suite passed,
the Prometheus client stalled and was stopped (137, make check exit 2).
A read-only attempt using the existing Prometheus container also stalled.
The integration run exited 2 with 1,032 passed, 14 deselected, 42 setup
errors and one failed Valkey compatibility test. All 43 errors and
failures included Docker socket read timeouts after 60 seconds. Rerun
`make check` and `make test-integration` once Docker can start containers.

## Group E1 verification

I compared master `af570176f635` with `aa3438a` using the audit inventory on
the same six abuse and four LLM modules. I kept the earlier groups' records.

| Measure | Master | After |
| --- | ---: | ---: |
| Missing public module documentation | 4 | 0 |
| Missing public class documentation, raw | 21 | 1 |
| Missing public class documentation, excluding the provider schema | 20 | 0 |
| Missing public function documentation | 25 | 0 |
| Incomplete function annotations | 9 | 0 |
| Functions over 40 physical lines including docstrings | 4 | 11 |
| From imports / module imports | 77 / 16 | 77 / 16 |

Lines over 80, broad Exception handlers, bare handlers, application asserts
and mutable defaults stayed at zero. Documentation increased physical lengths.
I left function bodies intact for Q3.

### Provider schema exception

`ModelVerdict` in `app/abuse/schemas.py` has a comment above the class because
a docstring would become part of the provider JSON schema. The audit reports
this one exception separately. No other E1 class supplies a provider schema.
The ordered fixture in `tests/fixtures/llm/model-verdict.json` came from
master and passed before and after the edits. I intercepted prepared HTTP
requests offline for one synthetic classification per adapter. SHA-256
digests matched master for the system prompt and the Gemini, Ollama and
Claude request bodies. This does not test provider responses over the network.

A deliberate schema description change requires rerunning the abuse
evaluation. Separately, `eval/abuse/recall.py` hashes scorer source bytes.
Documentation edits invalidate an earlier policy freeze even with identical
executable syntax. Regenerate the freeze before a new evaluation.

### Imports, casts and contracts

All ten modules imported in separate fresh interpreters. No application
imports, casts, ignores, caller edits or nullable exceptions for Q3 were
needed. The guard commit supplied the comparison base in place of an empty
import commit. The AST checker ignored docstrings and annotations in both
comparisons. For master I also enabled the annotation-import and cast modes.

```text
e5ce8f6b2afe: 10 Python files checked, 0 differences
af570176f635: 10 Python files checked, 0 differences
```

The second line isolates the application diff in a scratch checkout.
The full tree comparison correctly exited 1 for the two approved guard edits.

```text
scripts/style_audit.py: AST changed
tests/test_provider_schema.py: added
af570176f635: 12 Python files checked, 2 differences
```

The ordered OpenAPI comparison in default mode exited 0.

```text
ReviewRequest: Choose whether to allow or block a flagged link.
PASS: 1 schema descriptions changed, no other changes
```

GET /admin/flagged returns `flagged()` directly. Its existing route annotation
and explicit `response_model=None` remain unchanged. The generated frontend
MCP manifest matched byte for byte. The MCP API contract fixture and
`docs/api-changes.md` are unchanged. No existing fixture needed updating.

### Check results

All gates below exited 0 on CPython 3.11.14.

| Check | Result |
| --- | --- |
| Master unit tests | 1,032 passed, 94.82% |
| make check | 1,034 passed, 94.82%, 24 Prometheus rules, Black, isort, Flake8 and mypy passed |
| make test-integration | 1,077 passed, 14 deselected, 95.05% combined coverage |
| make mcp-test | 51 passed |
| Focused abuse, evaluation, provider and schema tests | 113 passed, 1 Docker case deselected |
| Separate PostgreSQL verdict, outbox and review case | 1 passed |
| pre-commit run --all-files | All hooks passed |

## Group E2 verification

The inventory covers seven event modules, four worker modules and eight
observability modules. There is no observability initializer. The baseline
uses master `29f33a43ae1c`. The application comparison ends at `ab609ef`.

| Measure | Before | After |
| --- | ---: | ---: |
| Missing public module docstrings | 6 | 0 |
| Missing public class docstrings, raw | 17 | 4 |
| Missing public class docstrings under the same four exceptions | 13 | 0 |
| Missing public function docstrings | 94 | 0 |
| Incomplete function annotations | 19 | 0 |
| From imports | 203 | 212 |
| Module imports | 26 | 26 |
| Broad Exception handlers | 12 | 12 |
| Functions over 40 physical lines including documentation | 7 | 11 |
| Lines over 80 | 1 | 1 |

Bare handlers, application assertions and mutable defaults stayed at zero.
The long line is the existing analytics timestamp gauge update with E501
suppression. Physical function lengths grew with documentation. Q3 retains
the existing handler and long-function review. No nullable exceptions,
new ignores, casts or caller edits were needed.

### Annotation imports and verification

Commit `538607d` adds nine annotation-only bindings in app/observability.

| File | Imports and use |
| --- | --- |
| context.py | collections.abc.Iterator for the event span context manager |
| export_health.py | collections.abc.Callable for the injectable clock |
| metrics.py | collections.abc.Iterator for latency timing and fastapi.FastAPI for registration |
| sampling.py | collections.abc.Sequence and opentelemetry.trace.Link for related spans, opentelemetry.trace.TraceState for vendor context, opentelemetry.util.types.Attributes for creation attributes and opentelemetry.sdk.trace.sampling.SamplingResult for the SDK decision |

The import-only commit deferred the Flake8 hook until the names were used.
All hooks ran on the completed tree. Each module imported in its own fresh
interpreter with thread starts and socket connections guarded. Neither
telemetry provider was initialized on import.

The unchanged AST checker ignored docstrings and annotations. The second
comparison enabled annotation imports and typing casts against master in a
scratch checkout containing only the application changes.

```text
538607d960cc: 19 Python files checked, 0 differences
29f33a43ae1c: 19 Python files checked, 0 differences
```

Both exited 0. With the approved audit list and new test included, the
full-tree comparison exited 1 and identified just those two differences.

```text
scripts/style_audit.py: AST changed
tests/test_event_schemas.py: added
29f33a43ae1c: 21 Python files checked, 2 differences
```

### Wire and telemetry contracts

No E2 model appears in OpenAPI. The default ordered comparison exited 0.

```text
PASS: 0 schema descriptions changed, no other changes
```

The hidden /metrics handler with a separate listener still has no response
model or field and remains excluded from OpenAPI. No newly typed helper
supplies an inferred route response model.

In app/events/models.py, Event is the shared envelope. ClickEvent,
URLCreatedEvent and DeadLetter are concrete broker messages. Each uses a
comment because a class docstring changes Pydantic's generated schema.
The publisher sends JSON instances. The schema guard also covers Event
itself without assuming it is published separately. The master fixture
tests/fixtures/event-schemas.json passed tests/test_event_schemas.py before
and after editing the models. With fixed IDs and timestamps, all four
model_dump_json samples matched master byte for byte.

Prometheus exports matched byte for byte after retaining HELP and TYPE
lines (62 HELP entries) plus registry names and declared label names in
registration order. Live sample values were excluded. The cardinality test
passed with the existing 2,000 ceiling. The implementation counts 48
templates plus the fallback, despite an older comment including the
fallback in 48. The formula reserves 1,992 series.

### Results on CPython 3.11.14

Each command in this table exited 0. The clean master archive replaces an
initial baseline run that overlapped edits. Both unit runs missed 297
statements. The denominator changed from 5,737 to 5,762 statements.

| Check | Result |
| --- | --- |
| Clean master make test | 1,034 passed, 57 deselected, 94.82% |
| make check | 1,035 passed, 57 deselected, 94.85%, 24 Prometheus rules |
| make test-integration including Redis Streams | 1,078 passed, 14 deselected, 95.07% |
| Separate slow tests/integration/test_kafka.py with --run-integration | 1 passed |
| make mcp-test | 51 passed |
| pre-commit run --all-files | Black, isort, Flake8, mypy and Gitleaks passed |

The broker checks used disposable local services. Exporter checks used test
fixtures. These results do not establish hosted delivery or collector uptime.

## Group F verification

Master `925e1bef2fbd` was current at branch creation. I ran the audit before
and after and restricted its Inventory to the same eight evaluation and
fourteen MCP modules for the following comparison.

| Measure | Master | Group F |
| --- | ---: | ---: |
| Public modules missing docstrings | 8 | 0 |
| Public classes missing docstrings, raw | 30 | 7 |
| Public classes missing docstrings under the same seven exceptions | 23 | 0 |
| Public functions missing docstrings | 43 | 0 |
| Incomplete function annotations | 23 | 0 |
| From imports | 106 | 112 |
| Module imports | 39 | 39 |
| Broad Exception handlers | 2 | 2 |
| Functions over 40 physical lines including docstrings | 11 | 18 |

Lines over 80, bare exception handlers, application asserts and mutable
defaults remained at zero. Physical lengths include the documentation.
No new ignore, dependency, cast or caller edit was needed.

### MCP discovery and schema exceptions

The in-process MCP client returned nine tools. Seven concrete input models
in `mcp-server/mcp_server/schemas.py` have comments above their declarations
because docstrings would alter their advertised JSON schemas. These are
CodeInput, CreateInput, ListInput, ReviewInput, SignalsInput, SlackInput and
EmptyInput. The audit counts each separately under provider schema exceptions.

No tool advertises an output schema. Internal classes received ordinary
docstrings. In schemas.py these are Input, Output, Created, AnalyticsResult,
StatusResult, FlaggedResult, SourceStates and SignalsResult. The internal
models are AnomalyMetrics, AnomalyResult, CommitSummary, ClickStats,
RateLimitSignals, CacheStats, SlackFlagReport and AbuseFlaggingResult.
MCPSettings is local configuration.

I generated `mcp-server/tests/tools-list.json` from an isolated master
archive. The new test in `mcp-server/tests/test_tools_list.py` passed both
before and after the module edits. The complete client result matched byte
for byte including order, descriptions, input schemas, null output schemas
and access hints. Existing files in `mcp-server/tests/fixtures` were unchanged.
The manifest generator produced the same bytes in both trees and matched
`frontend/lib/mcp-manifest.json`.

### Imports, typing and AST checks

The Make targets already run mypy from the root for both packages. The root
pyproject.toml now names all 22 modules explicitly. No CI scope changed.
All modules passed fresh-interpreter imports. Importing the MCP modules
did not load the API package.

| File | Added imports and use |
| --- | --- |
| eval/abuse/recall.py | typing.Any for heterogeneous scored metrics consumed by tuning |
| eval/abuse/report.py | collections.abc.Iterable for row cells and pathlib.Path for the report destination |
| eval/abuse/run.py | typing.Any for nested usage snapshots and saved report inputs |
| mcp-server/mcp_server/app.py | typing.Any for per-tool validated argument dictionaries |
| mcp-server/mcp_server/workflows/abuse_flagging.py | typing.Any for nested signal and assessment JSON |

Commit A deferred the Flake8 hook while the imports were unused. Commit B
passed all hooks. The unchanged checker covered both packages. Ignoring
docstrings and annotations against A, then enabling the annotation-import
and cast options against master for the isolated Group F diff, yielded exit 0.

```text
c91af3e6b826: 22 Python files checked, 0 differences
925e1bef2fbd: 22 Python files checked, 0 differences
```

The full-tree check against master exited 1 for exactly the two requested
Python guard changes outside the packages.

```text
mcp-server/tests/test_tools_list.py: added
scripts/style_audit.py: AST changed
925e1bef2fbd: 24 Python files checked, 2 differences
```

### Evaluation and API contracts

The default ordered OpenAPI comparison exited 0. The exports also matched
byte for byte.

```text
PASS: 0 schema descriptions changed, no other changes
```

The recall policy source hash matched master. Its inputs are features.py,
heuristics.py, classifier.py, schemas.py and suspicious_tlds.txt under
app/abuse. The general run.py report separately hashes evaluation sources,
so its provenance digest changes on a future run. No frozen policy, split
or result was regenerated. The run and recall commands use module docstrings
for argparse. I kept those texts unchanged and put scope notes in comments.
Help output for run, recall and report matched master.

### Exceptions left for Q3

No nullable typing exceptions were required. Two existing broad handlers
and long functions remain for review. The current service requires a human
platform administrator for flagged links, reviews and activity despite the
MCP descriptions referring to admin scope. A project API key alone cannot
satisfy that check. Mocked tool tests establish the client contract only.
The GitHub path_filter argument is currently ignored. Neither behavior
changed here.

### Check results

All commands below exited 0. The coverage target measures app/ only.

| Gate | Result |
| --- | --- |
| Clean master make test | 1,035 passed, 57 deselected, 94.85% |
| make check | 1,035 passed, 57 deselected, 94.85%, 24 Prometheus rules |
| make mcp-test | 52 passed, mypy clean on 14 sources |
| Focused abuse evaluation and recall tests | 21 passed |
| make test-integration | 1,078 passed, 14 deselected, 95.07% |
| pre-commit run --all-files | Black, isort, Flake8, mypy and Gitleaks passed |

## Group G verification

At master `900d284`, 29 of 31 tracked scripts and Alembic files had gaps.
The selection included env.py, all sixteen revisions, and every Python
script except openapi_diff.py and verify_ast_equal.py. The repository sweep
also found the empty app/__init__.py at line 1. Its separate docstring-only
commit is d7da02a. The generated table above retains the historical scope.
The expanded inventory below uses the same Inventory.scan on tracked
implementation files plus Alembic. Tests and the design reference are excluded.

| Measure | G before → after | Expanded before → after |
| --- | ---: | ---: |
| Python files | 29 → 29 | 145 → 145 |
| Provider schema exceptions | 0 → 0 | 12 → 12 |
| Lines over 80 | 18 → 0 | 19 → 1 |
| Public modules missing docstrings | 1 → 0 | 2 → 0 |
| Public classes missing docstrings after exceptions | 6 → 0 | 6 → 0 |
| Public functions missing docstrings | 88 → 0 | 88 → 0 |
| Functions missing complete annotations | 75 → 0 | 75 → 0 |
| Broad Exception handlers | 7 → 7 | 66 → 66 |
| Bare except handlers | 0 → 0 | 0 → 0 |
| Application asserts | 0 → 0 | 2 → 2 |
| Functions over 40 lines | 16 → 26 | 120 → 130 |
| From imports | 77 → 87 | 1261 → 1271 |
| Module imports | 69 → 69 | 231 → 231 |
| Mutable defaults | 0 → 0 | 0 → 0 |

Physical function spans include documentation. No long function was
refactored. Commit A (5cbf4cb) added only the following annotation imports.

| File | Import and purpose |
| --- | --- |
| alembic/env.py | sqlalchemy.engine.Connection for online migration execution |
| scripts/check_supabase_hardening.py | sqlalchemy.engine.Connection for catalog reads |
| scripts/chaos/run.py | types.FrameType for signals and typing.Any for heterogeneous samples |
| scripts/demo.py | collections.abc.Callable for readiness probes |
| scripts/hosted_monitor.py | collections.abc.Callable and typing.Any for the request callback and JSON payloads |
| scripts/run_perf.py | typing.Any for nested benchmark results |
| scripts/smoke_prod.py | collections.abc.Callable for clock and sleep, typing.Any for forwarded options |

Commit B (ef76e20) against A ignored docstrings and annotations. The
master comparison additionally enabled --allow-annotation-imports and
--allow-typing-cast. No casts, new ignores or checker edits were needed.

```text
5cbf4cb7d330: 29 Python files checked, 0 differences
ef76e2004d98: 1 Python files checked, 0 differences
900d28483c07: 30 Python files checked, 0 differences
PASS: 0 schema descriptions changed, no other changes
```

All 31 scripts and Alembic files compiled with py_compile, avoiding
import-time writes and Alembic context requirements. Ordered OpenAPI,
the generated MCP manifest, monitoring YAML and README checks matched
byte for byte. The hardening check without a DSN failed identically
(exit 1) without contacting a hosted database. The audit exited 0 on
both runs with changed counts. The AST self-check exited 0 with only
the expected HEAD identifier differing.

Help stdout matched byte for byte for backup, hosted_monitor, demo,
openapi_diff and verify_ast_equal. The last three use __doc__ and retained
their text. Demo safety details are comments. No help interface exists
for chaos/run, check_readme, check_supabase_hardening, demo_seed,
generate_mcp_manifest, run_perf, smoke_prod, style_audit or sync-monitoring.
Operator scripts with side effects were not exercised against live systems.

Revision 0016 lacked a module docstring. Alembic now prints its first
paragraph in history. The only changed line was the previously empty
description after `0015 -> 0016 (head),` which now reads
“Allow anonymous link origins and create their system workspace.”
Both offline SQL diffs were empty, including comments (22,505 bytes for
head and 443 for 0015:0016). No history or SQL-comment expectation was
found in tests, scripts, docs or CI. Heads printed 0016 (head), branches
was empty and current on separate fresh PostgreSQL instances was empty
before upgrade and 0016 (head) afterwards on both revisions.

The Group G code passed make check (1,035 passed, 94.85% coverage,
24 Prometheus rules), make mcp-test (52 passed), pre-commit and
make test-integration (1,078 passed, 95.07% coverage). Integration ran
on an isolated archive of ef76e20 before the empty package documentation
follow-up. Black and Flake8 passed on all 31 scripts and Alembic files.

### Exceptions left for Q3

Strict Group G mypy dropped from 84 to 9 errors. No CI widening.
Q3a follow-up. The manifest registry is now checked before accessing AST
fields. A single cast covers the four concrete SQLAlchemy tables. Recursive
isort now covers the chaos runner. The remaining strict-check issue is
the missing PyYAML stubs for scripts/sync-monitoring.py.

## Q2 summary

| Historical audit scope | Q1 | End of Q2 |
| --- | ---: | ---: |
| Files | 127 | 128 |
| Missing module docstrings | 48 | 0 |
| Missing class docstrings after exceptions | 140 | 0 |
| Missing function docstrings | 445 | 0 |
| Incomplete function annotations | 218 | 0 |

The 12 raw class omissions preserve serialized schemas. They are
ModelVerdict, Event, ClickEvent, URLCreatedEvent, DeadLetter, CodeInput,
CreateInput, ListInput, ReviewInput, SignalsInput, SlackInput and EmptyInput.
No new exception was registered.

## Q3a exception decisions

The baseline contained 66 Exception handlers and one BaseException handler
(single-flight propagation). All 67 stay. The line column points to the
handler after Q3a. The risk column marks availability or degraded results
that could be lost by narrowing. Other boundaries preserve cleanup,
redaction or error contracts. Retained redacted responses and process exits
do not gain traceback logging. The chaos runner is report-only.

Test names identify related suites, not proof of every possible failure.
The four new injections in tests/test_suppressed_errors.py cover the named
local counter sites. No cloud labels or alert rules changed.

| File | Line | Protected operation and rationale | Decision | Availability risk | Related test |
| --- | ---: | --- | --- | --- | --- |
| `app/api/stripe_webhook.py` | 141 | Roll back a failed delivery and suppress provider and SQL exception contents at the public boundary. | Fixed error log, local error counter and HTTP 500 | Retry | `tests/test_stripe_webhook.py` |
| `app/api/routes.py` | 198 | Keep failed screening closed and count the redacted refusal. | KEEP | Contract | `tests/test_anonymous.py` |
| `app/api/routes.py` | 313 | Keep the analytics 503 contract on unexpected read failures. | KEEP | Yes | `tests/test_routes.py` |
| `app/api/routes.py` | 376 | Keep listing failures distinct from an empty workspace. | KEEP | Yes | `tests/test_routes.py` |
| `app/api/routes.py` | 394 | Report degraded health even if session acquisition fails. | KEEP | Yes | `tests/test_health_route.py` |
| `app/api/routes.py` | 428 | Expose database failure without losing other health checks. | KEEP | Yes | `tests/test_health_route.py` |
| `app/api/routes.py` | 436 | Keep the health payload available on a failed Redis probe. | KEEP | Yes | `tests/test_health_route.py` |
| `app/api/routes.py` | 551 | Map unexpected Redis probe failures to the existing 503. | KEEP | Yes | `tests/test_health_route.py` |
| `app/api/routes.py` | 1009 | Roll back failed flag reads without disclosing storage details. | KEEP | Contract | `tests/test_feature_flags.py` |
| `app/api/routes.py` | 1052 | Keep override failures private and clear the transaction. | KEEP | Contract | `tests/test_feature_flags.py` |
| `app/api/routes.py` | 1107 | A failed global bio cap must not block profile reads. | KEEP | Yes | `tests/test_bio_pages.py` |
| `app/api/routes.py` | 1122 | Avoid exposing failed public profile queries to visitors. | KEEP | Yes | `tests/test_bio_pages.py` |
| `app/api/trust.py` | 80 | Fail closed when public rate limits cannot be checked. | KEEP | Contract | `tests/test_trust_controls.py` |
| `app/api/workspaces.py` | 750 | Hide workspace lookup failures behind the bio 503. | KEEP | Contract | `tests/test_bio_pages.py` |
| `app/api/workspaces.py` | 767 | Preserve generic write failures and discard partial changes. | KEEP | Contract | `tests/test_bio_pages.py` |
| `app/cache/redis_client.py` | 23 | Keep the fallback client usable if Redis initialization fails. | KEEP | Yes | `tests/test_redis_client.py` |
| `app/cache/redis_client.py` | 74 | Keep startup available when constructing the Redis client fails. | KEEP | Yes | `tests/test_redis_client.py` |
| `app/cache/redis_client.py` | 149 | Release half-open probes even for unexpected client errors. | KEEP | Yes | `tests/test_redis_client.py` |
| `app/cache/redis_client.py` | 237 | A cache fill failure must not discard a resolved redirect. | KEEP | Yes | `tests/test_redis_client.py` |
| `app/cache/redis_client.py` | 251 | Keep committed link changes independent of cache invalidation. | KEEP | Yes | `tests/test_redis_client.py` |
| `app/cache/redis_client.py` | 264 | Eviction errors must not turn cache misses into request failures. | KEEP | Yes | `tests/test_redis_client.py` |
| `app/cache/singleflight.py` | 71 | Wake waiters even on cancellation and re-raise the same failure. | KEEP | Contract | `tests/test_cache_strategy.py` |
| `app/cli.py` | 144 | Keep database details out of operator bio errors. | KEEP | Contract | `tests/test_bio_pages.py` |
| `app/cli.py` | 161 | Keep database details out of plan command errors. | KEEP | Contract | `tests/test_entitlements.py` |
| `app/db/database.py` | 62 | Keep import possible when engine construction fails. | KEEP | Yes | `tests/test_app_assembly.py` |
| `app/events/publisher.py` | 163 | Count an exhausted publish without stopping the publisher. | KEEP | Yes | `tests/test_event_bus.py` |
| `app/events/publisher.py` | 156 | Retry transport faults within the existing delivery budget. | KEEP | Yes | `tests/test_event_bus.py` |
| `app/main.py` | 125 | Metrics setup must not prevent API startup. | KEEP | Yes | `tests/test_observability.py` |
| `app/main.py` | 144 | Tracing setup must not block startup or expose credentials. | KEEP | Yes | `tests/test_cloud_observability.py` |
| `app/main.py` | 152 | Keep startup independent of trace log enrichment. | KEEP | Yes | `tests/test_observability.py` |
| `app/middleware/rate_limiter.py` | 271 | Deny writes when the principal bucket cannot be evaluated. | KEEP | Contract | `tests/test_rate_limiter.py` |
| `app/middleware/rate_limiter.py` | 342 | Preserve the auth limiter's retryable failure response. | KEEP | Contract | `tests/test_rate_limiter.py` |
| `app/middleware/rate_limiter.py` | 369 | Redirect availability wins over limiting during Redis outages. `redirect_limits` | KEEP | Yes | `tests/test_suppressed_errors.py` |
| `app/services/activity_signals.py` | 49 | Telemetry must never change the limiter's response. `activity_signals` | KEEP | Yes | `tests/test_suppressed_errors.py` |
| `app/services/activity_signals.py` | 107 | Expose missing analytics separately from missing rejections. | KEEP | Yes | `tests/test_trust_controls.py` |
| `app/services/activity_signals.py` | 120 | Keep other activity signals when Redis counters fail. | KEEP | Yes | `tests/test_trust_controls.py` |
| `app/services/anonymous.py` | 134 | Refuse creation if the global reservation cannot be verified. | KEEP | Contract | `tests/test_anonymous.py` |
| `app/services/bio_pages.py` | 344 | A lost view must not break a public profile response. `bio_views` | KEEP | Yes | `tests/test_suppressed_errors.py` |
| `app/services/bio_pages.py` | 368 | Distinguish unavailable view data from genuine zero counts. | KEEP | Yes | `tests/test_bio_pages.py` |
| `app/services/bio_pages.py` | 647 | Release transaction locks on any failed page mutation. | KEEP | Contract | `tests/test_bio_pages.py` |
| `app/services/bulk_links.py` | 302 | Roll back the whole import and hide failed row contents. | KEEP | Contract | `tests/test_bulk_links.py` |
| `app/services/feature_flags.py` | 252 | Keep the last good snapshot after a failed refresh. | KEEP | Yes | `tests/test_feature_flags.py` |
| `app/services/feature_flags.py` | 288 | Retain environment defaults if the refresh thread cannot start. | KEEP | Yes | `tests/test_feature_flags.py` |
| `app/services/feature_flags.py` | 306 | Do not let thread cleanup interrupt application shutdown. | KEEP | Yes | `tests/test_feature_flags.py` |
| `app/services/feature_flags.py` | 415 | Keep the override and its audit event atomic on any failure. | KEEP | Contract | `tests/test_feature_flags.py` |
| `app/services/link_passwords.py` | 272 | Deny unlock when the attempt store cannot enforce limits. | KEEP | Contract | `tests/test_link_passwords.py` |
| `app/services/url_service.py` | 650 | A lost click must not prevent a redirect. | KEEP | Yes | `tests/test_url_service.py` |
| `app/services/usage.py` | 163 | Return partial usage if database introspection fails. | KEEP | Yes | `tests/test_free_tier_reliability.py` |
| `app/services/usage.py` | 169 | Retain database usage if Redis statistics are unavailable. `redis_usage` | KEEP | Yes | `tests/test_suppressed_errors.py` |
| `app/workers/abuse_worker.py` | 120 | Roll back outbox state so failed publication remains retryable. | KEEP | Contract | `tests/test_abuse.py` |
| `app/workers/abuse_worker.py` | 189 | Discard partial verdicts before propagating processing errors. | KEEP | Contract | `tests/test_abuse.py` |
| `app/workers/abuse_worker.py` | 245 | Keep the consumer running with failed events unacknowledged. | KEEP | Yes | `tests/test_abuse.py` |
| `app/workers/analytics_worker.py` | 169 | Discard a failed batch before the worker retries it. | KEEP | Contract | `tests/test_event_bus.py` |
| `app/workers/analytics_worker.py` | 132 | Retain failed click processing diagnostics without payloads. | KEEP | Yes | `tests/test_event_bus.py` |
| `app/workers/analytics_worker.py` | 165 | Count failed commits before propagating the batch failure. | KEEP | Contract | `tests/test_event_bus.py` |
| `app/workers/analytics_worker.py` | 255 | Keep unacknowledged work available for recovery. | KEEP | Yes | `tests/test_event_bus.py` |
| `app/workers/supervisor.py` | 104 | Retry migration startup without terminating the supervisor. | KEEP | Yes | `tests/test_hosted_profile.py` |
| `app/workers/supervisor.py` | 149 | Restart a crashed consumer independently of redirect traffic. | KEEP | Yes | `tests/test_hosted_profile.py` |
| `app/workers/supervisor.py` | 267 | Release both resources if worker construction fails. | KEEP | Contract | `tests/test_hosted_profile.py` |
| `mcp-server/mcp_server/app.py` | 211 | Missing GitHub context must not imply a clean verdict. | KEEP | Yes | `mcp-server/tests/test_abuse_flagging.py` |
| `mcp-server/mcp_server/app.py` | 302 | Preserve the tool error envelope without leaking source data. | KEEP | Contract | `mcp-server/tests/test_protocol.py` |
| `scripts/backup.py` | 262 | Avoid printing database connection or encryption details. | KEEP | Contract | `tests/test_free_tier_reliability.py` |
| `scripts/chaos/run.py` | 459 | Record only the failure type in the experiment report. | KEEP | Contract | `tests/test_chaos.py` |
| `scripts/chaos/run.py` | 470 | Record recovery failure without losing experiment evidence. | KEEP | Contract | `tests/test_chaos.py` |
| `scripts/check_supabase_hardening.py` | 94 | Avoid exposing the private catalog connection on failure. | KEEP | Contract | `tests/test_deploy_pipeline.py` |
| `scripts/hosted_monitor.py` | 268 | Keep monitor credentials out of scheduled job output. | KEEP | Contract | `tests/test_free_tier_reliability.py` |
| `scripts/smoke_prod.py` | 242 | Preserve cleanup and redact malformed upstream responses. | KEEP | Contract | `tests/test_deploy_pipeline.py` |
| `scripts/smoke_prod.py` | 304 | Keep unexpected verification details out of CI logs. | KEEP | Contract | `tests/test_deploy_pipeline.py` |

### Local metric contract

Comparing the default registry after importing app.observability.metrics
in fresh interpreters showed one added family. Its four pre-bound counter
children start at zero. With the default Python client configuration each
also exposes a creation timestamp under the same family. Neither is in
the cloud export.

```diff
+# HELP suppressed_errors_total Best-effort operations that failed without interrupting a request
+# TYPE suppressed_errors_total counter
+suppressed_errors_total{site="redirect_limits"} 0.0
+suppressed_errors_total{site="activity_signals"} 0.0
+suppressed_errors_total{site="bio_views"} 0.0
+suppressed_errors_total{site="redis_usage"} 0.0
```

The new tests check the labels, handler outcomes, increments and redaction.
The activity-signal test also compares every registered counter and captures
logs. Existing error translations, rollback and re-raise boundaries retain
their handling. Adding unrestricted tracebacks could disclose request or
connection details. No handler gained traceback logging.
