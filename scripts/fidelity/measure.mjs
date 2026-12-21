// Local comparison only. Never load the design reference into the application.
import { createRequire } from "node:module";
import { mkdir, writeFile } from "node:fs/promises";
if (process.env.CI) throw new Error("Local comparison only");
const { chromium } = createRequire(
  new URL("../../frontend/package.json", import.meta.url),
)("playwright");
const reference = "http://127.0.0.1:5187",
  app = "http://127.0.0.1:3100",
  api = "http://127.0.0.1:3199";
const gallery = process.argv.includes("--gallery");
const visual = gallery ? await import("./visual.mjs") : null;
const reports = [];
const baseline = process.argv.includes("--baseline");
const dir = new URL("../../fidelity-gallery/", import.meta.url);
if (gallery) await mkdir(dir, { recursive: true });
const screens = [
  ...(gallery
    ? [
        ["Landing", "/", "/"],
        ...[
          "features",
          "use-cases",
          "pricing",
          "docs",
          "developers",
          "blog",
          "changelog",
          "about",
          "contact",
          "security",
          "qr-codes",
        ].map((name) => [name, "/" + name, "/" + name]),
        ["Status", "/status", "/health"],
        ["Report", "/report", "/report/fixture"],
        ["PublicBio", "/link-in-bio", "/bio/fixture-bio"],
        ["Webhooks", "/app/settings/webhooks", "/app/settings/webhooks"],
        ["Billing", "/app/settings/billing", "/app/settings/billing"],
        ["Overview", "/admin", "/app/admin/overview"],
        ["Customers", "/admin/customers", "/app/admin/customers"],
      ]
    : []),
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
if (gallery) {
  for (const pair of screens) {
    const [screen] = pair;
    if (screen === "Settings") pair[1] = "/app/settings/usage";
    if (screen === "Queue") pair[2] = "/flagged";
    if (screen === "Flags") pair[2] = "/app/admin/flags";
    if (
      baseline &&
      ["Webhooks", "Billing", "Overview", "Customers"].includes(screen)
    )
      pair[2] = null;
  }
}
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
    if (
      gallery &&
      origin === app &&
      ["Queue", "Flags", "Overview", "Customers"].includes(screen)
    ) {
      await p.route(api + "/me", async (route) => {
        const response = await route.fetch();
        await route.fulfill({
          response,
          json: { ...(await response.json()), platform_admin: true },
        });
      });
      await p.route(api + "/admin/flagged?*", (r) => r.fulfill({ json: [] }));
      await p.route(api + "/admin/flags", (r) =>
        r.fulfill({ json: { flags: [], events: [], read_only_mode: false } }),
      );
    }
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
      await p.setViewportSize({
        width,
        height: gallery && width === 390 ? 844 : 900,
      });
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
                  width: rect.width,
                  shadow: style.boxShadow,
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
      if (gallery)
        samples.at(-1).image = await p.screenshot({
          animations: "disabled",
          mask: origin === reference ? [p.locator("aside img")] : [],
        });
      if (visual) {
        const id = [screen, theme, width, origin === app ? "app" : "ref"].join(
          "-",
        );
        const sample = samples.at(-1);
        sample.visual = await visual.captureVisual(p, id);
        sample.captures = await visual.interactions(
          p,
          id,
          origin === reference,
        );
        if (width === 1440) {
          await p.reload({ waitUntil: "networkidle" });
          // The reference keeps the form mode in component state.
          if (origin === reference && screen === "Signup")
            await p.getByRole("button", { name: "Sign up free" }).click();
        }
      }
      if (!samples.at(-1).length) throw Error("Empty screen " + path);
    }
    return samples;
  } finally {
    await p.close();
  }
}
async function pairImages(a, b, file) {
  const sheet = await browser.newPage();
  try {
    const png = await sheet.evaluate(
      async (images) => {
        const canvas = document.createElement("canvas");
        const sources = await Promise.all(
          images.map(async (data) => {
            const img = new Image();
            img.src = "data:image/png;base64," + data;
            await img.decode();
            return img;
          }),
        );
        canvas.width = sources[0].width * 2;
        canvas.height = sources[0].height;
        sources.forEach((img, i) =>
          canvas.getContext("2d").drawImage(img, i * img.width, 0),
        );
        return canvas.toDataURL().split(",")[1];
      },
      [a.toString("base64"), b.toString("base64")],
    );
    await writeFile(new URL(file, dir), Buffer.from(png, "base64"));
  } finally {
    await sheet.close();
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
            !path ||
              path.startsWith("/demo") ||
              (gallery &&
                ![
                  "Webhooks",
                  "Billing",
                  "Status",
                  "Account",
                  "Keys",
                  "Members",
                  "Usage",
                  "Audit",
                  "Queue",
                  "Flags",
                  "Overview",
                  "Customers",
                  "Settings",
                ].includes(screen)) ||
              ["Login", "Signup"].includes(screen)
              ? undefined
              : state,
            screen,
          ),
        ]);
        let lists = [];
        if (visual) {
          const fixture = await newPage(app, theme, state);
          try {
            lists = await visual.listStates(fixture, app, api, screen, theme);
          } finally {
            await fixture.close();
          }
        }
        for (const [i, width] of [1440, 390].entries()) {
          if (gallery && a[i].image && b[i].image)
            await pairImages(
              a[i].image,
              b[i].image,
              screen + "-" + theme + "-" + width + ".png",
            );
          if (visual && a[i].visual && b[i].visual) {
            const id = [screen, theme, width].join("-");
            const result = await visual.compareVisual(
              browser,
              a[i].visual,
              b[i].visual,
              id,
            );
            reports.push({
              ...result,
              screen,
              theme,
              width,
              states: {
                reference: a[i].captures,
                actual: b[i].captures,
                lists: lists.filter((f) => f.startsWith(id + "-")),
              },
            });
            console.log(
              id,
              result.pixels.percent.toFixed(2),
              result.boxes.within,
              result.boxes.paired,
            );
          }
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
if (visual)
  await writeFile(
    new URL("visual.json", dir),
    JSON.stringify(reports.sort((a, b) => a.id.localeCompare(b.id))),
  );
rows.sort((a, b) =>
  [a.screen, a.theme, a.width, a.key]
    .join()
    .localeCompare([b.screen, b.theme, b.width, b.key].join()),
);
await writeFile(
  gallery
    ? new URL("measurements.json", dir)
    : process.argv[2] || "measurements.json",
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
