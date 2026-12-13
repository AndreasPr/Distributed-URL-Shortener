# Browser gate stabilization — step 15.13g2

Branch `step-15-13g2-stabilize-browser-tests`, from freshly fetched
`origin/master` cd722b8. No backend, dependency, auth or configuration changes.
Completed December 10, 2026: the final three full production browser suites passed.
Repeated-run evidence, failures and classification follow below.

## Step 0: unchanged baseline

Production build passed (exit 0), with the existing Next security reminder. The
first isolated-build attempt failed because Turbopack rejected node_modules as a
symlink outside its root; copying installed dependencies locally fixed this setup
problem without changing source or config. Full suite: **186 passed, 1 skipped,
53.7 seconds, exit 0**, retries remain zero. The three Settings hydration tests
added after the prior report explain the increase from 184 to 187 total cases.

The isolated copy is `/private/tmp/browser-gate/frontend`, without real .env
files, using the existing loopback identity provider. Logs/traces and JSON reports
are under `/private/tmp/browser-gate/`. Baseline source remained unchanged.

## Method

All three permission roles and both width themes are included, alongside the
password/demo test: six cases, each repeated 30 times, at the default worker count
and again with one worker. No sleeps, retries, count tolerances or skips added.
Passive test hooks attach request URL, timestamp, page/frame URL and navigation
history on failure, plus overflow-element geometry. They record no headers or
bodies. These diagnostic hooks do not alter application code or assertions.

## Known-failure source review

WorkspaceIdentity owns the initial /me promise and supplies it to the switcher
and navigation. Only explicit workspace switching invokes refresh(). AuthForm
uses location.assign after login. The account test observes /me before login,
then clicks a navigation anchor as soon as the dashboard URL is visible; this
alone does not establish hydration. The demo test installs its API listener while
still on the dashboard. The width test measures immediately after changing the
viewport, while the chart uses a ResponsiveContainer/ResizeObserver. These are
hypotheses, not classifications until the request/trace evidence is available.

## Baseline evidence (default 6 workers)

| Case | Passed | Failed |
|---|---:|---:|
| Account member | 29/30 | 1/30 |
| Account viewer | 23/30 | 7/30 |
| Account owner | 29/30 | 1/30 |
| Password viewer/demo | 28/30 | 2/30 |
| Analytics width light | 27/30 | 3/30 |
| Analytics width dark | 27/30 | 3/30 |

- Account viewer repeat 4: at 02:58:48.296 UTC the anchor requested `/app/keys`
  as a **document**, while the page/frame still said `/dashboard`. Dashboard /me
  followed at 02:58:48.360; the new document committed at .427 and its own /me
  followed at .659. Clicking before hydration produced two separate documents,
  each fetching identity once, rather than a duplicate in one provider.
- Password/demo failure: `/urls` at 02:59:02.288 and `/health` at .294 both have
  page/frame `/dashboard`; `/demo/dashboard` commits at .295. The listener counts
  outgoing-page startup work, not API work initiated by the demo.
- Width failures occur immediately after resizing. Passive afterEach evidence
  already has `innerWidth=320`, `scrollWidth=320`, `fonts=loaded`, and no horizontal
  overflow except the intentional offscreen skip link. The chart's responsive
  resize has completed by then. The failing original assertion remains false in
  the trace; no later successful measurement overwrites that result.

Raw failure request histories (URL, UTC timestamp, page URL, frame URL), layout
snapshots and traces: `/private/tmp/browser-gate/before-default.json`, extracted
`before-default.evidence.json`, and `before-default-traces/`. They contain only
local fixture traffic; no headers/bodies are captured by the evidence hook.


The width trace records a Recharts wrapper width of 950px in the desktop snapshot
and 262px after the mobile resize. Synchronization will target the rendered chart
width matching its current responsive container, not poll away overflow or relax
the final document-width assertion. Fonts must also be loaded. There is no chart
animation in this component (`isAnimationActive={false}`).

All three reproduced failures are classified **(b) test synchronization races**.
No evidence supports a duplicate /me within one mounted provider, demo-initiated
API traffic, or persistent mobile overflow in these failures. No application fix
is proposed, and no previously unobserved defect is being declared impossible.

## Single-worker baseline

Account member/viewer/owner and password/demo each passed 30/30; light width
passed 30/30; dark width passed 29/30 (one failure). Total 179 passed, one failed,
194.1 seconds, exit 1. The default-worker baseline was 163 passed, 17 failed,
exit 1. Raw reports are `before-single.json` and `before-default.json`; extracted
request histories are their `.evidence.json` siblings. None of the three failure
families is classified "not reproducible"; all reproduced without app changes.

## Fixes

- Account denial cases wait for the Workspace combobox to be enabled (shared
  identity has hydrated), then network idle before clicking the Next navigation
  link. The counter still starts before login and must equal exactly one.
- Password viewer/demo waits for dashboard network idle before attaching the
  zero-request listener, then for demo network idle before its exact-zero check.
  No request filtering or counter reset masks a request during the demo visit.
- Width cases wait for loaded fonts and, on chart pages, the rendered chart width
  to match its current responsive container. The original immediate assertion
  `scrollWidth <= innerWidth` is retained after that readiness signal; it is not
  itself polled and its tolerance remains zero.
- The reusable passive helper attaches request/navigation and layout evidence on
  failure, so future regressions retain the same diagnostic data. Each spec
  registers its own hooks explicitly. No request headers/bodies, fixed sleeps,
  retries, assertion relaxations or new skipped tests. Existing sleeps in unrelated
  tests were not changed. No architecture/tooling dependency changed, so no ADR
  is introduced for this test-only synchronization correction.

The port plan contains no flaky-test entry, so it is unchanged. Claims are also
unchanged. No application files changed. The three allowed specs, their helper,
this document and the explicitly approved supporting bio spec are modified.

## Reproduction commands

Use Node 22 and the repository Python venv, with the same isolated fake-provider
setup as the existing frontend CI job (no real .env files). Build first; Playwright
starts its own frontend on 3100 and identity provider on 3199. For each before/
after phase, the exact selected test command is:

```bash
npx playwright test e2e/account-keys.spec.ts e2e/password-links.spec.ts \
  e2e/analytics-detail.spec.ts \
  --grep 'permissions explain denial|viewer has no password controls and demo remains memory only|analytics, detail and health axe and phone width' \
  --repeat-each=30 --reporter=list,json
```

Repeat with `--workers=1`. Default workers measured here: six. Retries are zero
in the unchanged config. JSON reporters and unique output directories preserve
all failed attempts; raw evidence is not committed as a build/test artifact.
Run `npm run test:e2e` three times afterward, preserving each exit status.

The post-fix build first stopped on the existing Next.js 16.4.3 advisory (exit 1);
an identical retry passed (exit 0). Dependencies and advisory behavior are
unchanged; a passing build is not a security-advisory resolution. Frontend gate
passed: npm ci, lint, 99 unit tests, TypeScript (exit 0).

## Post-fix first matrix and interrupted host

The first post-fix default-worker run passed **180/180**, exit 0 (1.5 minutes).
The single-worker run passed 173 and timed out in seven cases, exit 1, over 1.7
hours. These failures are preserved in `after-single.json` and its trace directory;
they are not counted as passes or silently discarded.

Read-only `pmset -g log` evidence confirms host sleep aligned with the timeouts:
for example, the 2026-12-10 04:36:58 UTC password test coincides with the December 9
22:36:58 -0600 sleep interval lasting 973 seconds; its recorded duration was also
973 seconds. Other failed cases lasted 431–1,033 seconds against a 30-second test
budget and align with repeated sleep/dark-wake intervals. Failures occurred in
browser setup, login, axe, waiting for data and network idle, not the original
exact-count or width assertions. Counts: account viewer 27/30 (3 timeouts), light
width 29/30 (1), dark width 28/30 (2), password/demo 29/30 (1); member/owner 30/30.

The failure hook also exposed a null-page error after browser setup timed out;
it now safely attaches an empty request list and skips geometry when no page was
created. The original timeout remains a failure. The complete matrix is rerun
with macOS `caffeinate -i` scoped to the test command, followed by three full
suites. This adds no dependency or test retry, changes no timeout, and makes no
permanent power-setting change. Closing the lid can still suspend a laptop.

## Post-fix awake confirmation

Default six workers: **180 passed (1.8 minutes), exit 0**, all six cases 30/30.
This agrees with the earlier post-fix default-worker 180/180 run. The helper now
also handles a missing page on setup failure without masking the original error.
The final `make frontend-check` passed after that guard (99 unit tests, lint and
TypeScript, exit 0). Changed-file redacted Gitleaks and `git diff --check` passed.
No backend gate was rerun because no backend file changed, as requested.

Single-worker awake confirmation: **180/180 passed, exit 0**. Every case passed
30/30 at both requested worker settings; all original assertions remain intact.

| Case | Before default: failures/30 | Before one worker: failures/30 | After default: passed/30 | After one worker: passed/30 |
|---|---:|---:|---:|---:|
| Account member | 1 | 0 | 30 | 30 |
| Account viewer | 7 | 0 | 30 | 30 |
| Account owner | 1 | 0 | 30 | 30 |
| Password viewer/demo | 2 | 0 | 30 | 30 |
| Analytics light | 3 | 0 | 30 | 30 |
| Analytics dark | 3 | 1 | 30 | 30 |

Reports: `after-awake-default.json`, `after-awake-single.json`; corresponding
`.log` and `.exit` files preserve command output and exits. The earlier interrupted
run is retained separately above rather than included in this successful matrix.

## Additional failure and approved supporting scope

The initial post-fix full-suite runs 1 and 2 each failed the unchanged
`bio.spec.ts` read-only viewer case: `apiResponse.json: Response has been disposed`
inside its async /me route handler. Each run otherwise had 185 passed, one skipped.
The editor renders its readonly text while identity is still null; checking that
text and absence of Save could finish before the role/mock response arrived.
Thus teardown could dispose the response while the route callback was reading it.
This is a separate test synchronization race, not a permission change.

The user explicitly approved a narrow supporting edit to `frontend/e2e/bio.spec.ts`:
wait for the Handle field (loaded editor) before the unchanged role assertions,
then `unrouteAll({behavior:'wait'})` to drain callbacks before teardown. It affects
only the viewer/member readonly cases. No sleeps/retries or app changes. These
failures are retained, and the three-consecutive-run proof restarts after this fix.

The third initial full run passed 186 with one existing skip (51.6s, exit 0).
Thus the additional bio-viewer race occurred in **2/3** full runs; the three
original failure families occurred in **0/3** after their fixes. Other tests
failed in 0/3. This sequence is not described as three consecutive passes.
The approved bio fix is checked for both viewer and member, 30 repeats each at
six workers and at one worker, before a new three-run sequence.

Approved bio fix verification: **60/60 at default workers (22.2s)** and **60/60
with one worker (52.8s)**, both exit 0: viewer and member each passed 30/30 in both
modes. `make frontend-check` passed again (99 unit tests, lint and TypeScript).
No production application source changed after the successful production build;
only test synchronization and diagnostics changed.

## Final consecutive production-suite gate

After the approved bio synchronization fix, three consecutive full suites ran
with the unchanged configuration (zero retries):

| Run | Passed | Existing skipped | Failed | Duration | Exit |
|---|---:|---:|---:|---:|---:|
| 1 | 186 | 1 | 0 | 50.8s | 0 |
| 2 | 186 | 1 | 0 | 52.7s | 0 |
| 3 | 186 | 1 | 0 | 52.8s | 0 |

The existing skip is the opt-in injected server-exception case in
`e2e/system-error.spec.ts`; no skip was added. All three original failure families,
the additional bio race and all other tests had zero failures in this sequence.
Actual output excerpts:

```text
# verified-full-1.log
1 skipped
186 passed (50.8s)
# verified-full-2.log
1 skipped
186 passed (52.7s)
# verified-full-3.log
1 skipped
186 passed (52.8s)
```

Complete local records: `/private/tmp/browser-gate/verified-full-{1,2,3}.log`,
matching `.json` and `.exit` files, and unique trace directories. Temporary records
are not committed and must be retained separately if long-term evidence is needed.

Final changed files: the account-keys, password-links, analytics-detail and bio
Playwright specs, `frontend/e2e/helpers/request-evidence.ts`, and this report.
No application, backend, dependency, Playwright configuration or assertion was
relaxed. No commit or push was performed. The existing Next security advisory
remains outside this test-only change; the successful build does not resolve it.
