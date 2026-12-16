// Local comparison only. Never load the design reference into the application.
import { createRequire } from "node:module";
import { writeFile } from "node:fs/promises";
if (process.env.CI) throw new Error("Local comparison only");
const { chromium } = createRequire(
  new URL("../../frontend/package.json", import.meta.url),
)("playwright");
const reference = "http://127.0.0.1:5187",
  app = "http://127.0.0.1:3100",
  api = "http://127.0.0.1:3199";
const screens = [
  ["Dashboard", "/app", "/demo/dashboard"],
  ["Links", "/app/links", "/demo/links"],
  ["Detail", "/app/links/lnk_api_v2", "/demo/links/sample01"],
  ["Analytics", "/app/analytics", "/demo/analytics?code=sample01"],
  ["Bio", "/app/bio", "/demo/app/bio"],
  ["MCP", "/app/mcp", "/demo/app/mcp"],
  ["Settings", null, "/demo/settings"],
  ["Usage", "/app/settings/usage", "/demo/settings#usage"],
  ["Onboarding", "/onboarding", "/demo/dashboard"],
  ["Account", "/app/settings/account", "/account"],
  ["Keys", "/app/settings/keys", "/app/keys"],
  ["Members", "/app/settings/members", "/app/settings/members"],
  ["Audit", "/app/settings/audit", "/app/settings/audit"],
  ["Queue", "/admin/flagged", "/demo/flagged"],
  ["Flags", "/admin/flags", "/demo/app/admin/flags"],
  ["Login", "/login", "/login"],
  ["Signup", "/login", "/signup"],
];
const browser = await chromium.launch();
async function newPage(origin, theme, storageState) {
  const page = await browser.newPage({
    storageState,
    serviceWorkers: "block",
    reducedMotion: "reduce",
    colorScheme: theme,
    viewport: { width: 1440, height: 900 },
  });
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.origin === origin) return route.continue();
    if (origin === app && url.origin === api) {
      if (url.pathname.endsWith("/members"))
        return route.fulfill({ json: { members: [], pending_invites: [] } });
      if (url.pathname.endsWith("/audit")) return route.fulfill({ json: [] });
      return route.continue();
    }
    if (origin === app && url.hostname === "challenges.cloudflare.com")
      return route.fulfill({
        contentType: "application/javascript",
        body: 'window.turnstile={render:(el,o)=>{o.callback("fixture");return "test"},remove:()=>{}}',
      });
    return route.abort();
  });
  await page.addInitScript((t) => {
    for (const key of ["relaymark-theme", "relaymark_theme_preference"])
      localStorage.setItem(key, t);
  }, theme);
  return page;
}
async function measure(origin, path, theme, state, screen) {
  if (!path) return [[], []];
  const p = await newPage(origin, theme, state);
  try {
    const response = await p.goto(origin + path, { waitUntil: "networkidle" });
    if (
      !response.ok() ||
      new URL(p.url()).pathname !== new URL(origin + path).pathname
    )
      throw Error("Wrong route " + path);
    if (origin === reference && screen === "Signup")
      await p.getByRole("button", { name: "Sign up free" }).click();
    const samples = [];
    for (const width of [1440, 390]) {
      await p.setViewportSize({ width, height: 900 });
      samples.push(
        await p.evaluate(
          async ({ screen, local }) => {
            await document.fonts.ready;
            await new Promise((resolve) =>
              requestAnimationFrame(() => requestAnimationFrame(resolve)),
            );
            const root =
              local && screen === "Usage"
                ? document.querySelector("#usage")
                : local && screen === "Onboarding"
                  ? document.querySelector('[aria-label="First-run checklist"]')
                  : document;
            if (!root) throw Error("Missing section " + screen);
            const elements = [
              ...root.querySelectorAll(
                "main,header,aside,section,h1,h2,h3,h4,h5,h6,[role=heading]",
              ),
            ];
            if (root !== document) elements.unshift(root);
            const counts = {};
            return elements
              .filter(
                (e) =>
                  e.getClientRects().length && e.getBoundingClientRect().height,
              )
              .map((e) => {
                const role =
                  e.getAttribute("role") === "heading"
                    ? "h" + e.getAttribute("aria-level")
                    : e.localName;
                const style = getComputedStyle(e),
                  rect = e.getBoundingClientRect();
                const key =
                  role + " " + (counts[role] = (counts[role] || 0) + 1);
                return {
                  key,
                  text: e.innerText.trim().replace(/\s+/g, " "),
                  height: rect.height,
                  top: rect.top + scrollY,
                  size: style.fontSize,
                  weight: style.fontWeight,
                  line: style.lineHeight,
                  spacing: style.letterSpacing,
                  padding: style.padding,
                  gap: style.gap,
                  radius: style.borderRadius,
                  color: style.color,
                  background: style.backgroundColor,
                };
              });
          },
          { screen, local: origin === app },
        ),
      );
      if (!samples.at(-1).length) throw Error("Empty screen " + path);
    }
    return samples;
  } finally {
    await p.close();
  }
}
const rows = [];
try {
  const login = await newPage(app, "light");
  await login.goto(app + "/login");
  await login.getByLabel("Email", { exact: true }).fill("owner@example.test");
  await login
    .getByLabel("Password", { exact: true })
    .fill("test-password-only");
  await login.getByRole("button", { name: "Sign in", exact: true }).click();
  await login.waitForURL(/dashboard$/);
  const state = await login.context().storageState();
  await login.close();
  const jobs = screens.flatMap(([screen, ref, path]) =>
    ["light", "dark"].map((theme) => ({ screen, ref, path, theme })),
  );
  await Promise.all(
    Array.from({ length: 3 }, async () => {
      while (jobs.length) {
        const { screen, ref, path, theme } = jobs.shift();
        const [a, b] = await Promise.all([
          measure(reference, ref, theme, undefined, screen),
          measure(
            app,
            path,
            theme,
            path.startsWith("/demo") || ["Login", "Signup"].includes(screen)
              ? undefined
              : state,
            screen,
          ),
        ]);
        for (const [i, width] of [1440, 390].entries()) {
          const map = (list) => new Map(list.map((e) => [e.key, e]));
          const left = map(a[i]),
            right = map(b[i]);
          for (const key of new Set([...left.keys(), ...right.keys()])) {
            const x = left.get(key),
              y = right.get(key);
            const status =
              !x || !y
                ? "single"
                : !x.text || x.text !== y.text
                  ? "text differs"
                  : Math.abs(y.height - x.height) <= 0.08 * x.height &&
                      x.size === y.size &&
                      x.weight === y.weight
                    ? "within"
                    : "outside";
            rows.push({
              screen,
              theme,
              width,
              key,
              status,
              prototype: x,
              app: y,
            });
          }
        }
      }
    }),
  );
} finally {
  await browser.close();
}
rows.sort((a, b) =>
  [a.screen, a.theme, a.width, a.key]
    .join()
    .localeCompare([b.screen, b.theme, b.width, b.key].join()),
);
await writeFile(
  process.argv[2] || "measurements.json",
  JSON.stringify(rows, null, 2),
);
console.log(
  "| Screen | Pairs | Different or empty text | Comparable | Within | Outside | Single |\n|---|---:|---:|---:|---:|---:|---:|",
);
for (const [name] of [...screens, ["Overall"]]) {
  const subset = rows.filter((r) => name === "Overall" || r.screen === name);
  const count = (s) => subset.filter((r) => r.status === s).length;
  console.log(
    "| " +
      [
        name,
        subset.length - count("single"),
        count("text differs"),
        count("within") + count("outside"),
        count("within"),
        count("outside"),
        count("single"),
      ].join(" | ") +
      " |",
  );
}
