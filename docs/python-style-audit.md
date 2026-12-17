# Python style audit

Source commit `0ac1b739b014ba06ae72c89d226ecdd17b30465a` (2026-12-16).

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
| Python files | 127 |
| Lines over 80 | 19 |
| Public modules missing docstrings | 48 |
| Public classes missing docstrings | 140 |
| Public functions missing docstrings | 445 |
| Functions missing complete annotations | 218 |
| Broad Exception handlers | 66 |
| Bare except handlers | 0 |
| Application asserts | 2 |
| Functions over 40 lines | 69 |
| From imports | 1183 |
| Module imports | 215 |
| Mutable defaults | 0 |

## Longest functions

Lines from def to the final statement, including nested bodies.

| File | Function | Lines |
| --- | --- | ---: |
| `app/services/bio_pages.py` | `save_page` | 160 |
| `app/abuse/classifier.py` | `classify` | 141 |
| `scripts/check_readme.py` | `check` | 126 |
| `app/services/data_rights.py` | `purge_due` | 120 |
| `scripts/chaos/run.py` | `main` | 116 |
| `scripts/run_perf.py` | `main` | 113 |
| `app/cli.py` | `main` | 108 |
| `app/repositories/url_repository.py` | `list_recent` | 107 |
| `scripts/smoke_prod.py` | `smoke` | 105 |
| `app/services/user_auth.py` | `user_principal` | 104 |
| `app/services/usage.py` | `usage_snapshot` | 102 |
| `app/services/bulk_links.py` | `run_bulk` | 101 |
| `eval/abuse/run.py` | `evaluate` | 99 |
| `app/services/url_service.py` | `shorten` | 98 |
| `eval/abuse/report.py` | `main` | 97 |
