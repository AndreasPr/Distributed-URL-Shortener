# 0068 — Google Python style

**Status** Accepted

## Context

Different formatting scopes let Python changes pass locally and fail later.
The existing locks already provide Black, isort, Flake8 and mypy.

## Decision

Adopt the [Google Python Style Guide](https://google.github.io/styleguide/pyguide.html).
Use 80 columns and Google's isort profile with one name per import,
case-insensitive ordering within sections and Black-compatible wrapping.
Use the same Make targets in the formatting and lint hooks. Keep the design
reference excluded. Prefer wrapping, with narrow line exceptions for
unbreakable content. Leave the audit manual.

| Exception | Reason |
| --- | --- |
| Apply module-only imports to new first-party service and utility modules. Preserve existing first-party imports and framework conventions including FastAPI, Pydantic, SQLAlchemy, typing and collections.abc. | Avoid changing bindings, framework registration and import-time behavior. |
| Keep mypy instead of Pyrefly. | Preserve the locked type checker and existing blocking checks. |
| Tests do not require docstrings. | Descriptive test names and assertions describe the scenario. |

## Consequences

Format before commit with `make fmt`. Keep the formatter-only revision
separate from lint preparation so blame can skip only mechanical edits.
A strict AST check detects regrouped imports. Compare adjacent import
groups separately and test fresh imports because sorting can affect
initialization. Audit counts are observations, not additional CI gates.
See [developer instructions](../developer.md#python-style).
