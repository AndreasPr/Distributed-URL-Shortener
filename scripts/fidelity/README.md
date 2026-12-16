# Compare signed-in layouts locally

Run from the repository root with Node 22, the project test virtual environment and Chromium installed. Use free loopback ports 3100, 3199 and 5187. Keep the comparison outside CI. Use only the local fixture. The JSON contains rendered text, so keep it outside Git.

1. Prepare the isolated prototype and production frontend. Only copy browser inputs. Do not run the original server or copy any environment files.

```bash
ROOT="$PWD"
D=$(mktemp -d)
echo "$D"
mkdir "$D/proto" "$D/frontend"
cp -R docs/design-reference/{src,index.html,tsconfig.json,vite.config.ts} "$D/proto/"
(cd "$D/proto" && npm install --ignore-scripts vite@6 @vitejs/plugin-react@5 @tailwindcss/vite@4 react@19 react-dom@19 react-router-dom@7 lucide-react@0.546.0 motion@12)
rsync -a --exclude='.env*' --exclude=node_modules --exclude=.next --exclude=test-results --exclude=playwright-report frontend/ "$D/frontend/"
export NEXT_TELEMETRY_DISABLED=1 NEXT_PUBLIC_LOCAL_AUTH=false NEXT_PUBLIC_EMAIL_AUTH=true
export NEXT_PUBLIC_API_URL=http://127.0.0.1:3199 NEXT_PUBLIC_SUPABASE_URL=http://127.0.0.1:3199
export NEXT_PUBLIC_SUPABASE_ANON_KEY=fixture-public-anon NEXT_PUBLIC_TURNSTILE_SITE_KEY=fixture-site-key
(cd "$D/frontend" && npm ci && npm run build)
```

2. After a successful build, start the isolated processes in the same shell. The repository frontend supplies Playwright. Install its locked dependencies first if absent. Do not open the prototype manually. The script blocks off-origin traffic before navigation, disables service workers and fulfills CAPTCHA locally.

```bash
(cd "$D/proto" && DISABLE_HMR=true exec node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5187 --strictPort) & VITE_PID=$!
PYTHONPATH="$ROOT" .venv/bin/python frontend/e2e/identity_provider.py & ID_PID=$!
(cd "$D/frontend" && exec node node_modules/next/dist/bin/next start -H 127.0.0.1 -p 3100) & NEXT_PID=$!
```

3. When all three servers are ready, run the comparison, then stop those processes.

```bash
node scripts/fidelity/measure.mjs "$D/probes.json" > "$D/table.md"
cat "$D/table.md"
kill "$NEXT_PID" "$ID_PID" "$VITE_PID"
```

Each theme uses 1440×900 then 390×900. Main, header, aside, section and heading occurrences pair by role and document order. The JSON records geometry and computed CSS. Unequal normalized text or empty text is excluded. Missing sides are singles. Height must be within 8% of the reference with identical size and weight. Other properties aid inspection. Settings appearance has no separate reference route. Signup uses the reference login toggle. Member and audit lists use empty fixtures. See [the report](../../docs/design-fidelity-app-report.md).
