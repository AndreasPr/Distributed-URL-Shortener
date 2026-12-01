# Static QR verification — step 15.13a

## Rechecked facts

- shortLink uses NEXT_PUBLIC_SHORT_BASE_URL, then NEXT_PUBLIC_API_URL. **Caveat:**
  when both are absent it returns only the code. QR generation rejects that rather
  than inventing a working origin. Demo's existing code-only copy behavior remains;
  the QR dialog explicitly uses https://demo.invalid/<code> instead.
- LinkDetail and URLTable already have copy/detail/delete controls; viewers can
  open the new read-only QR action. No permission or API client logic changed.
- Radix content is portalled; the new content explicitly sets data-design=v2 and
  the existing bundled designFont.variable. Existing dialog primitives are reused.
- proxy.ts permits self/data/blob/https images and inline styles. No CSP change
  was needed; actual browser download tests are the evidence, not a policy guess.
- Unit tests use node:test and TypeScript transpileModule in a VM. The test loader
  passes the real require for the encoder; a thin encoder parameter also supports
  substitution without mocking a third-party implementation.
- There was no QR dependency. Prototype files were read only and never imported;
  their decorative grid, dynamic-QR marketing, limits and scan analytics are omitted.

## Package review (2026-11-30)

Registry metadata, downloaded package manifests/licenses and an isolated npm audit
were checked before choosing. Unpacked size is **not** browser bundle size.

| Package | Version | License | Unpacked bytes | Direct runtime dependencies | Install hooks | Registry last modified |
| --- | --- | --- | ---: | ---: | --- | --- |
| uqr | 0.1.3 | MIT | 79,278 | 0 | None | 2026-04-03 |
| qrcode-generator | 2.0.4 | MIT | 555,539 | 0 | None | 2025-08-07 |
| qrcode | 1.5.4 | MIT | 135,364 | 3 (pngjs, yargs, dijkstrajs) | None | 2025-11-13 |
| jsqr (test decoder) | 1.4.0 | Apache-2.0 | 279,741 | 0 | None | 2025-11-13 |

Sources: [uqr](https://github.com/unjs/uqr),
[qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator),
[qrcode](https://github.com/soldair/node-qrcode), [jsQR](https://github.com/cozmo/jsQR).
Exact version release dates were also checked: uqr 0.1.3 on 2026-04-03,
qrcode-generator 2.0.4 on 2025-08-07, qrcode 1.5.4 on 2024-08-05, and
jsqr 1.4.0 on 2021-04-24. Registry modification is not a code-release date or
a maintenance SLA. The two zero-dependency encoders have zero transitive runtime
dependencies; qrcode brings 28 resolved direct/transitive packages in the isolated tree. jsQR is a mature, infrequently released decoder, used
only for independent offline test evidence. uqr is the smallest reviewed package,
ships types, and has zero runtime dependencies/install hooks. Selected exact pins:
uqr=0.1.3 runtime, jsqr=1.4.0 dev only. No install scripts were executed.

The isolated candidate tree's `npm audit --json` exited 0: **0 vulnerabilities**.
The full project's audit exited 1: **8 moderate, 0 high, 0 critical**, affecting
existing TypeScript-ESLint/minimatch/Next packages; neither new QR package appears
in the findings. No advisory was suppressed and no allowlist was added.
Local full reports: /tmp/qr-package-review/audit.json and /tmp/qr-project-audit.json.

## Implementation decisions

- Exact short-URL bytes, no added query, destination lookup, external renderer,
  backend, storage, font, image asset, QR page, counter or plan gate.
- Default M; L/M/Q/H explicitly selected with library ECC boosting disabled.
- Guard at 2048 characters, absolute http(s), no credentials or surrounding spaces.
- Fixed four-module quiet zone; integer canvas cells centered on opaque 256/512/
  1024 canvases. SVG and preview use the same padded matrix, never injected HTML.
- Six-digit hex colors only; dark foreground and contrast >=4:1 for export.
- Reset resets colors; changing size does not change the encoded content.
- Downloads use Blob/object URL/temporary anchor and delayed revocation. Browser
  silent blocking is not observable; toast honestly says requested and gives a
  check-downloads instruction. Observable errors show a retry message.
- Sample prefix and visible invalid-domain warning in demo. No DemoAPIClient or
  router change. **15.13e entitlements must NOT count locally generated QR codes.**

ADR: [0056](adr/0056-browser-static-qr.md).

## Tests

Unit tests in frontend/tests/qr-code.test.cjs cover all levels, exact independent
decoding, deterministic matrices, quiet-zone dimensions, guards, fixed SVG grammar,
no executable/external references, luminance/contrast, filenames and integer PNG
rendering. Browser tests in frontend/e2e/qr.spec.ts cover table/detail/viewer access,
color guards, SVG/PNG bytes and names, zero requests during generation/download,
demo samples, failed download handling, Escape/focus return/trapping and axe in
both themes at desktop and 360px.

No live QR service is used. No camera/physical-print scan or live deployment is
claimed. Decoder tests prove the generated matrix recovers the exact input URL.

## Execution record

All browser/build checks used an isolated copy under /private/tmp/qr-browser with
fake loopback API/identity settings, no real environment file copied. The initial
network tests caught unrelated Next Link RSC prefetches when layout/viewport
changed. Only the two request-count fixtures now stub viewport IntersectionObserver;
production prefetch is untouched. Their request listeners still count **every**
request during open/export, with no URL allowlist/filter. This isolates the QR
claim; it does not claim the surrounding application never polls/prefetches.

| Check | Exit | Actual result |
| --- | ---: | --- |
| `make check` | 0 | 726 passed, 39 deselected; 22 Prometheus rules and rule tests passed |
| `make frontend-check` | 0 | npm ci, lint, 69 node tests, TypeScript passed |
| `make mcp-test` | 0 | 35 passed; formatting, lint and mypy passed |
| `npm run lint` | 0 | No warnings/errors |
| `npx tsc --noEmit` | 0 | No diagnostics after completing the test observer interface |
| `npm test` | 0 | 69 passed, 0 failed |
| `npm run build` | 0 on retry | Production build completed |
| QR, links, analytics-detail and demo Playwright suites | 0 | 27 passed (19.9s) |
| Gitleaks history | 0 | 145 commits scanned, no leaks found |
| Gitleaks explicit changed-source copy | 0 | No leaks found; no allowlist added |

Actual excerpts:

```text
726 passed, 39 deselected, 2 warnings in 62.20s
SUCCESS: 22 rules found
35 passed in 1.58s
# tests 69
# pass 69
# fail 0
27 passed (19.9s)
```

Earlier failures are not hidden: initial browser run was 25 passed/2 failed due
to RSC prefetches described above. A later type check found the test-only observer
stub missing scrollMargin; its interface was completed. The initial build exited
1 at the existing Next.js security-advisory upgrade prompt; retry exited 0 without
a dependency change. That pre-existing advisory is **not fixed by this PR**.
The isolated candidate audit passed; the overall moderate findings remain as
listed above. No unrelated dependencies were upgraded or findings suppressed.

Local complete logs: /tmp/qr-check.log, /tmp/qr-frontend-check.log,
/tmp/qr-mcp.log, /tmp/qr-lint-final.log, /tmp/qr-types-final.log,
/tmp/qr-unit.log, /tmp/qr-build.log, /tmp/qr-build-retry.log,
/tmp/qr-browser.log, /tmp/qr-browser-final.log, /tmp/qr-gitleaks.log,
/tmp/qr-gitleaks-changes.log. Temporary logs are not repository artifacts.

Final QR-only rerun after the test-interface correction: **6 passed (7.3s)**,
exit 0; complete output in /tmp/qr-browser-qr-final.log.

A deliberately broader `gitleaks dir frontend` scan exited 1 with 10 matches in
ignored local files: frontend/.env.local (two) and frontend/.next/dev cache,
server metadata and generated chunks (eight). Values were not printed, copied to
the repository, or changed. These are outside this PR and are not evidence of a
tracked leak; they must remain uncommitted. `git check-ignore` confirmed these
paths are ignored. History and the explicit changed-source scan passed. The
broader scan is not misreported as green and no allowlist was introduced.
