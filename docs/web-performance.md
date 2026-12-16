# Local web performance and recovery checks

Baseline `d3bece7` and the readiness branch, production Next.js builds with the same loopback identity and API fixtures. One observation per route per build, Chromium via Playwright and CDP, single worker. Mobile viewport 390 × 844, CPU slowdown 4×, latency 100 ms, download 200,000 B/s, upload 93,750 B/s, cache disabled. Each route gets a fresh browser context. Dashboard login occurs before throttling and measurement.

| Route | LCP element and ms | CLS | Blocking ms | JS bytes | CSS bytes | Image bytes | Requests |
|---|---|---|---|---|---|---|---|
| / | H1 660 → P 668 | .00134 → .00169 | 21 → 17 | 306041 → 286889 | 16303 → 14653 | 0 → 0 | 40 → 36 |
| /pricing | H1 632 → H1 620 | .00147 → .00136 | 18 → 15 | 302277 → 282674 | 16303 → 14653 | 0 → 0 | 34 → 30 |
| /docs | PRE 636 → P 652 | 0 → 0 | 14 → 16 | 302001 → 286904 | 16303 → 14653 | 0 → 0 | 32 → 29 |
| /blog | H2 608 → H2 644 | .00022 → .00022 | 14 → 13 | 303540 → 288173 | 16303 → 14653 | 0 → 0 | 38 → 35 |
| /dashboard | DIV 596 → DIV 592 | .22640 → 0 | 19 → 9 | 316178 → 339827 | 16303 → 15947 | 0 → 0 | 36 → 39 |

Values run from baseline to readiness. Public JS dropped on all four pages. Dashboard JS rose by 23,649 bytes and three requests as the workspace loaded separately. The reserved layout reduced dashboard shift in this run.

LCP is the last observed element tag and time. CLS uses the largest session window excluding recent input. Blocking time sums the excess over 50 ms for long tasks starting after first paint of content through network idle and font readiness. This is an approximation without Lighthouse’s interactive cutoff. Requests count distinct response IDs. Transfer figures are CDP encoded lengths by resource type. Inline SVG is counted within its containing resource. HTML, fonts and API bytes are outside the three byte columns. Browser cache settings cannot undo warmed server state. These observations do not predict deployed, cold Render or field performance.

Landing gates in `e2e/web-performance.spec.ts` require CLS < 0.05 and 0 < JS < 300,000 bytes. Target LCP < 2,500 ms locally. LCP is recorded without a wall-clock gate. Workspace chrome, QR generation, charts and code panels load separately. Local Inter uses next/font preloading. No separate raster content image appeared in the sample to resize with next/image.

## Reproduce

Run from the repository root with the development Python environment, Node 22 and Playwright Chromium available. Keep the fixture build isolated. Use the normal build for profiling first. If Next stops with the advisory prompt, review it before rerunning the unchanged build.

```bash
set -e
export PYTHONPATH="$PWD" NEXT_TELEMETRY_DISABLED=1 NEXT_PUBLIC_LOCAL_AUTH=false NEXT_PUBLIC_SUPABASE_URL=http://127.0.0.1:3199 NEXT_PUBLIC_SUPABASE_ANON_KEY=fixture-public-anon NEXT_PUBLIC_API_URL=http://127.0.0.1:3199 NEXT_PUBLIC_EMAIL_AUTH=true NEXT_PUBLIC_TURNSTILE_SITE_KEY=fixture-site-key
work=$(mktemp -d)
ln -s "$PWD/.venv" "$work/.venv"
rsync -a --exclude='.env*' --exclude=node_modules --exclude=.next --exclude=test-results --exclude=playwright-report frontend/ "$work/frontend/"
cd "$work/frontend"
npm ci
npm run build
MEASURE_WEB=1 npm run test:e2e -- e2e/web-performance.spec.ts --workers=1
export SYSTEM_ERROR_FIXTURE=true
mkdir -p app/fixture-system-error
cp e2e/fixtures/system-error-page.tsx app/fixture-system-error/page.tsx
node e2e/fixtures/readiness.mjs
npm run build
npm run test:e2e -- e2e/system-error.spec.ts e2e/fixture-readiness.spec.ts
```

Discard the instrumented copy afterward. Never deploy it. The fixture injects client faults for public, auth and workspace reset checks and a separate server exception. It holds 11 streamed screens, checks the skeleton and axe, releases the screen and sums observed shifts through network idle. Both themes passed the 0.05 bound. Residual shift was measurable, largest on link detail (0.03275). Some final fixture states have missing data or restricted permissions. This does not establish zero movement for arbitrary user content. The root-layout global fallback was not independently fault-injected.
