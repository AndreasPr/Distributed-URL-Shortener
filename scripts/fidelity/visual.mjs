// Local-only. Both sides use the same viewport, mask, and structural keys.
import { mkdir, writeFile } from "node:fs/promises";

const output = new URL("../../fidelity-gallery/", import.meta.url);
const states = new URL("states/", output);
await mkdir(states, { recursive: true });

function inspect() {
  const roles = [
    ["tab", '[role="tab"]'],
    [
      "badge",
      '[data-slot="badge"],[class*="badge" i],span[class*="rounded"][class*="px-"]',
    ],
    ["avatar", '[data-slot="avatar"],[class*="avatar" i],img.rounded-full'],
    ["icon", "svg"],
    [
      "button",
      'button,[role="button"],a.action,a[data-slot="button"],a[class*="rounded"][class*="bg-"]',
    ],
    ["input", "input,textarea"],
    ["select", 'select,[role="combobox"]'],
    ["row", 'tr,[role="row"]'],
    ["table", 'table,[role="table"]'],
    [
      "card",
      'article,.panel,[data-slot="card"],div[class*="rounded"][class*="border"][class*="p-"]',
    ],
    ["section", "section"],
    ["nav", "nav"],
    ["header", "header"],
    ["main", "main"],
    ["footer", "footer"],
    ["aside", "aside"],
    ["tabs", '[role="tablist"]'],
    ["list", "ul,ol"],
    ["panel", "[role=tabpanel],form,pre"],
  ];
  const parents = new Map(),
    counts = {},
    boxes = {};
  for (const el of document.querySelectorAll(
    roles.map(([, sel]) => sel).join(","),
  )) {
    const r = el.getBoundingClientRect(),
      s = getComputedStyle(el);
    if (
      !r.width ||
      !r.height ||
      s.visibility === "hidden" ||
      el.closest("[hidden]") ||
      r.right <= 0 ||
      r.left >= innerWidth
    )
      continue;
    const [role] = roles.find(([, sel]) => el.matches(sel));
    let parent = el.parentElement;
    while (parent && !parents.has(parent)) parent = parent.parentElement;
    const path = (parents.get(parent) || "") + "/" + role;
    const key = path + "-" + (counts[path] = (counts[path] || 0) + 1);
    parents.set(el, key);
    const lengths = {
      width: r.width,
      height: r.height,
      left: r.left + scrollX,
      top: r.top + scrollY,
    };
    const paint = { background: s.backgroundColor, shadow: s.boxShadow };
    for (const side of ["Top", "Right", "Bottom", "Left"]) {
      lengths["padding" + side] = parseFloat(s["padding" + side]);
      const width = parseFloat(s["border" + side + "Width"]);
      lengths["border" + side] = width;
      paint["border" + side] = width ? s["border" + side + "Color"] : null;
    }
    for (const corner of ["TopLeft", "TopRight", "BottomLeft", "BottomRight"]) {
      const raw = s["border" + corner + "Radius"];
      lengths[corner] = raw.endsWith("%")
        ? (parseFloat(raw) * Math.min(r.width, r.height)) / 100
        : parseFloat(raw);
    }
    for (const axis of ["rowGap", "columnGap"])
      lengths[axis] = parseFloat(s[axis]) || 0;
    boxes[key] = { lengths, paint };
  }
  return boxes;
}

export function compareBoxes(left, right) {
  const result = { paired: 0, within: 0, outside: 0, unpaired: 0, misses: {} };
  for (const key of new Set([...Object.keys(left), ...Object.keys(right)])) {
    const a = left[key],
      b = right[key];
    if (!a || !b) {
      result.unpaired++;
      continue;
    }
    result.paired++;
    const misses = Object.keys(a.lengths).filter(
      (k) =>
        Math.abs(a.lengths[k] - b.lengths[k]) >
        Math.max(2, Math.abs(a.lengths[k]) * 0.05),
    );
    misses.push(
      ...Object.keys(a.paint).filter((k) => a.paint[k] !== b.paint[k]),
    );
    if (misses.length) {
      result.outside++;
      result.misses[key] = misses;
    } else result.within++;
  }
  return result;
}

// Use screenshot styles so the site's CSP stays intact. Preserve layout and
// currentColor on borders while hiding glyphs. Media keep their original box.
const mask = `
*, *::before, *::after, *::placeholder {
  -webkit-text-fill-color: transparent !important;
  text-shadow:none !important; text-decoration-color:transparent !important;
  caret-color:transparent !important;
}
img,svg,canvas,video,picture { filter:brightness(0) opacity(.18) !important; }
`;

export async function captureVisual(page, id) {
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: "instant" }));
  // Hide only notices in measurement captures. Restore them for state shots.
  const hide = await page.addStyleTag({
    content: `[aria-label="Service status"], [aria-label="Demo mode"],
      [aria-label="Cookie notice" i], [aria-label="Cookie consent" i],
      #cookie-banner, [data-cookie-banner] { display:none !important }`,
  });
  try {
    const boxes = await page.evaluate(inspect);
    const strips = await page.evaluate((screen) => {
      const visible = (el) =>
        el.getBoundingClientRect().height > 0 &&
        el.getBoundingClientRect().width > 0;
      const main = [...document.querySelectorAll("main")]
        .filter(visible)
        .at(-1);
      let sections = [];
      if (main) {
        let container = main;
        while (container) {
          sections = [...container.children].filter(visible);
          if (sections.length !== 1 || !sections[0].matches("div,article"))
            break;
          container = sections[0];
        }
      }
      if (!sections.length) sections = [main ?? document.body];
      // A grid of sibling cards occupies one horizontal band.
      // A filter card and its table can share a single wrapper.
      if (screen === "Links")
        sections = sections
          .flatMap((el) =>
            el.querySelector("#link-search") && el.querySelector("table")
              ? [
                  el.querySelector("#link-search").closest("label")
                    .parentElement,
                  el.querySelector("section[aria-label='Recent links']"),
                ]
              : [el],
          )
          .filter(Boolean);
      function describe(el) {
        const text = el.innerText.trim().replace(/\s+/g, " ").toLowerCase();
        const has = (selector) =>
          el.matches(selector) || !!el.querySelector(selector);
        if (
          /page view mode|page state simulator|populated.*loading skeleton/.test(
            text,
          )
        )
          return "simulator";
        if (screen === "Dashboard") {
          if (/workspace dashboard/.test(text)) return "dashboard header";
          if (/total monthly clicks|clicks on listed links/.test(text))
            return "statistics";
          if (/redirect traffic/.test(text)) return "traffic";
          if (/recent short links|recent urls/.test(text))
            return "recent links";
          if (/top links by clicks/.test(text))
            return "top links and onboarding";
          if (/status at page load/.test(text)) return "health";
        }
        if (screen === "Links") {
          if (has("h1")) return "links header";
          if (has("select,input[type=search]")) return "filters";
          if (has("table") || /target destination|showing .*links/.test(text))
            return "table";
        }
        if (screen === "Detail") {
          if (/performance & analytics/.test(text)) return "tabs";
          if (
            has("#performance") ||
            /clicks over time|click activity|total clicks/.test(text)
          )
            return "analytics";
          if (has("nav") || text.startsWith("short links /"))
            return "breadcrumb";
          if (has("h1") || /safety review/.test(text)) return "link summary";
          if (/edit|delete link|archive/.test(text)) return "actions";
        }
        const heading = el.matches("h1,h2,h3")
          ? el
          : el.querySelector("h1,h2,h3");
        return (
          heading?.innerText ||
          el.getAttribute("aria-label") ||
          (has("table")
            ? "table"
            : has("form")
              ? "form"
              : el.matches("section,article,div,main")
                ? "block"
                : el.tagName)
        )
          .trim()
          .toLowerCase()
          .replace(/\s+/g, " ")
          .slice(0, 70);
      }
      const bands = [];
      for (const el of sections) {
        const rect = el.getBoundingClientRect();
        const top = Math.max(0, Math.round(rect.top + scrollY));
        const bottom = Math.round(rect.bottom + scrollY);
        const last = bands.at(-1);
        const name = describe(el);
        if (
          last &&
          (top < last.bottom ||
            (name === last.name && ["link summary", "actions"].includes(name)))
        )
          last.bottom = Math.max(last.bottom, bottom);
        else if (bottom > top) bands.push({ name, top, bottom });
      }
      return bands;
    }, id?.split("-")[0]);
    const options = {
      animations: "disabled",
      style: mask,
      mask: [page.locator("img,svg,canvas,video,picture")],
      maskColor: "#94a3b8",
    };
    const viewport = await page.screenshot(options);
    const png = await page.screenshot({ ...options, fullPage: true });
    return { boxes, png, id, strips, viewport };
  } finally {
    await hide.evaluate((el) => el.remove());
  }
}

export async function compareVisual(browser, ref, app, id) {
  const sheet = await browser.newPage();
  try {
    const { png, ...pixels } = await sheet.evaluate(
      async ({ files, bands, views }) => {
        const images = await Promise.all(
          files.map(async (data) => {
            const image = new Image();
            image.src = "data:image/png;base64," + data;
            await image.decode();
            return image;
          }),
        );
        const canvas = document.createElement("canvas");
        const width = (canvas.width = Math.max(...images.map((i) => i.width)));
        const height = (canvas.height = Math.max(
          ...images.map((i) => i.height),
        ));
        const ctx = canvas.getContext("2d", { willReadFrequently: true });
        const [a, b] = images.map((image) => {
          ctx.clearRect(0, 0, width, height);
          ctx.drawImage(image, 0, 0);
          return new Uint32Array(
            ctx.getImageData(0, 0, width, height).data.buffer,
          );
        });
        const heat = ctx.createImageData(width, height);
        const grid = Array.from({ length: 8 }, () =>
          Array.from({ length: 12 }, () => ({ n: 0, diff: 0 })),
        );
        let different = 0;
        for (let y = 0; y < height; y++)
          for (let x = 0; x < width; x++) {
            const i = y * width + x,
              cell =
                grid[Math.floor((y * 8) / height)][
                  Math.floor((x * 12) / width)
                ];
            const mismatch = a[i] !== b[i];
            cell.n++;
            if (mismatch) {
              cell.diff++;
              different++;
            }
            const j = i * 4;
            heat.data[j] = mismatch ? 244 : 24;
            heat.data[j + 1] = mismatch ? 63 : 32;
            heat.data[j + 2] = mismatch ? 94 : 50;
            heat.data[j + 3] = 255;
          }
        ctx.putImageData(heat, 0, 0);
        function score(left, right, first, second) {
          const h = Math.max(
            first.bottom - first.top,
            second.bottom - second.top,
          );
          let diff = 0;
          for (let y = 0; y < h; y++) {
            const l = first.top + y,
              r = second.top + y;
            if (l >= first.bottom || r >= second.bottom) {
              diff += width;
              continue;
            }
            for (let x = 0; x < width; x++)
              if (left[l * width + x] !== right[r * width + x]) diff++;
          }
          return (100 * diff) / (width * h);
        }
        const remaining = [...bands[1]];
        const pairs = [];
        const unmatched = [];
        for (const ref of bands[0]) {
          const index = remaining.findIndex((band) => band.name === ref.name);
          if (index < 0) unmatched.push({ side: "reference", ...ref });
          else {
            const [app] = remaining.splice(index, 1);
            pairs.push({ ref, app, score: score(a, b, ref, app) });
          }
        }
        unmatched.push(...remaining.map((band) => ({ side: "app", ...band })));
        const strips = pairs.map((pair) => pair.score);
        const viewportPixels = await Promise.all(
          views.map(async (data) => {
            const image = new Image();
            image.src = "data:image/png;base64," + data;
            await image.decode();
            const view = document.createElement("canvas");
            view.width = image.width;
            view.height = image.height;
            const context = view.getContext("2d");
            context.drawImage(image, 0, 0);
            return new Uint32Array(
              context.getImageData(0, 0, view.width, view.height).data.buffer,
            );
          }),
        );
        const [v, w] = viewportPixels;
        if (v.length !== w.length) throw Error("Viewport sizes differ");
        const viewport =
          (100 * v.reduce((n, p, i) => n + Number(p !== w[i]), 0)) / v.length;
        return {
          png: canvas.toDataURL().split(",")[1],
          viewport,
          strips,
          bands,
          mean: strips.length
            ? strips.reduce((s, n) => s + n, 0) / strips.length
            : null,
          worst: strips.length ? Math.max(...strips) : null,
          pairs,
          unmatched,
          unpaired: unmatched.length,
          unmatchedHeight: unmatched.reduce(
            (n, band) => n + band.bottom - band.top,
            0,
          ),
          different,
          width,
          height,
          percent: (100 * different) / (width * height),
          grid: grid.map((row) => row.map((c) => (100 * c.diff) / c.n)),
        };
      },
      {
        files: [ref.png, app.png].map((b) => b.toString("base64")),
        bands: [ref.strips, app.strips],
        views: [ref.viewport, app.viewport].map((b) => b.toString("base64")),
      },
    );
    if (id)
      await writeFile(
        new URL(id + "-heat.png", output),
        Buffer.from(png, "base64"),
      );
    return {
      id,
      pixels,
      boxes: compareBoxes(ref.boxes, app.boxes),
      reference: ref.boxes,
      actual: app.boxes,
    };
  } finally {
    await sheet.close();
  }
}

export async function interactions(page, id, prototype) {
  const recorded = [];
  const save = async (name) => {
    await page.screenshot({
      path: new URL(id + "-" + name + ".png", states).pathname,
      animations: "disabled",
    });
    recorded.push(name);
  };
  for (const [kind, query] of Object.entries({
    primary:
      'main button:not(:disabled):visible,main a.action:visible,main a[data-slot=button]:visible,header a[href="/dashboard"]:visible',
    nav: "header nav a:visible,aside nav a:visible,header a:visible,nav a:visible",
    card: "main article:visible,main .panel:visible,main [data-slot=card]:visible,main div.rounded-xl.border:visible",
    input:
      "main input:not([type=hidden]):enabled:visible,main textarea:enabled:visible,main select:enabled:visible",
  })) {
    const el = page.locator(query).first();
    if (!(await el.count())) continue;
    await el.evaluate((e) =>
      e.scrollIntoView({ block: "center", behavior: "instant" }),
    );
    const bounds = await el.boundingBox();
    if (!bounds) continue;
    await page.mouse.move(
      bounds.x + bounds.width / 2,
      Math.min(page.viewportSize().height - 1, bounds.y + bounds.height / 2),
    );
    if (await el.evaluate((e) => e.matches(":hover")))
      await save(kind + "-hover");
    await page.mouse.move(0, 0);
    const focus =
      kind === "card"
        ? el
            .locator(
              'a[href]:visible,button:enabled:visible,input:enabled:visible,[tabindex="0"]:visible',
            )
            .first()
        : el;
    if (!(await focus.count())) continue;
    await focus.focus();
    await page.keyboard.press("Shift+Tab");
    await page.keyboard.press("Tab");
    if (
      await focus.evaluate(
        (e) => e === document.activeElement && e.matches(":focus-visible"),
      )
    )
      await save(kind + "-focus");
    await page.evaluate(() => document.activeElement.blur());
  }
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: "instant" }));
  if (prototype) {
    const normal = page.getByRole("button", { name: "Populated", exact: true });
    if (await normal.isVisible()) {
      await save("populated");
      for (const [name, key] of [
        ["Loading Skeleton", "loading"],
        ["Empty State", "empty"],
        ["Populated", null],
      ]) {
        const button = page.getByRole("button", { name, exact: true });
        if (await button.isVisible()) {
          await button.evaluate((el) => el.click());
          if (key) await save(key);
        }
      }
    }
  }
  const opener = page
    .getByRole("button", {
      name: /^(Public menu|Open navigation.*|Open menu|Toggle menu|Open command palette|Quick search.*|Toggle navigation.*)$/i,
    })
    .first();
  if (await opener.isVisible()) {
    await opener.evaluate((el) => el.click());
    if (
      await page
        .locator(
          '[role=dialog]:visible,[role=menu]:visible,[aria-expanded=true]:visible,button[aria-label*="Close"]:visible',
        )
        .count()
    )
      await save("open");
    await page.keyboard.press("Escape");
    if (
      (await opener.isVisible()) &&
      (await opener.getAttribute("aria-expanded")) === "true"
    )
      await opener.click();
  }
  return recorded;
}

export async function listStates(page, origin, api, screen, theme) {
  const date = "2026-01-01T00:00:00Z";
  const lists = {
    Dashboard: [
      "/dashboard",
      "/urls*",
      [
        {
          short_code: "sample",
          long_url: "https://example.com/",
          click_count: 0,
          created_at: date,
        },
      ],
    ],
    Links: [
      "/links",
      "/urls*",
      [
        {
          short_code: "sample",
          long_url: "https://example.com/",
          click_count: 0,
          created_at: date,
        },
      ],
    ],
    Keys: [
      "/app/keys",
      "/api-keys",
      [
        {
          id: 1,
          name: "Sample",
          prefix: "sample",
          scopes: ["read"],
          created_at: date,
          revoked_at: null,
          last_used_at: null,
        },
      ],
    ],
    Audit: [
      "/app/settings/audit",
      "/workspaces/*/audit*",
      [
        {
          id: 1,
          action: "key.created",
          actor_id: "fixture",
          target: "1",
          created_at: date,
        },
      ],
    ],
    Members: [
      "/app/settings/members",
      "/workspaces/*/members",
      [
        {
          user_id: "fixture",
          role: "member",
          display_name: "Sample",
          email: null,
          created_at: date,
        },
      ],
    ],
    Queue: [
      "/flagged",
      "/admin/flagged?*",
      [
        {
          short_code: "sample",
          long_url: "https://example.com",
          verdict: "suspicious",
          score: 0.8,
          source: "heuristic",
          reasons: ["public_report"],
        },
      ],
    ],
    Flags: [
      "/app/admin/flags",
      "/admin/flags",
      [
        {
          name: "signups",
          description: "Sample",
          environment_enabled: true,
          database_enabled: true,
          effective: true,
          updated_at: null,
          actor_label: null,
        },
      ],
    ],
    Analytics: ["/analytics?code=sample", "/analytics/*", [date]],
  };
  if (!lists[screen]) return [];
  const [path, pattern, data] = lists[screen],
    captures = [];
  await page.route(api + "/me", async (r) => {
    const response = await r.fetch();
    await r.fulfill({
      response,
      json: { ...(await response.json()), platform_admin: true },
    });
  });
  for (const state of ["empty", "populated"]) {
    const rows = state === "empty" ? [] : data;
    const json =
      screen === "Members"
        ? { members: rows, pending_invites: [] }
        : screen === "Flags"
          ? { flags: rows, events: [], read_only_mode: false }
          : screen === "Analytics"
            ? {
                short_code: "sample",
                timestamps: rows,
                total_clicks: rows.length,
              }
            : rows;
    let release, seen;
    const gate = new Promise((resolve) => {
        release = resolve;
      }),
      started = new Promise((resolve) => {
        seen = resolve;
      });
    const handler = async (r) => {
      seen();
      await gate;
      await r.fulfill({ json });
    };
    await page.route(api + pattern, handler);
    try {
      await page.goto(origin + path, { waitUntil: "domcontentloaded" });
      await Promise.race([
        started,
        page.waitForURL("**/login", { timeout: 10000 }).then(() => {
          throw Error("Unexpected login");
        }),
      ]);
      const snap = async (label) => {
        for (const width of [1440, 390]) {
          await page.setViewportSize({
            width,
            height: width === 390 ? 844 : 900,
          });
          const name = [screen, theme, width, "app", label].join("-");
          await page.screenshot({
            path: new URL(name + ".png", states).pathname,
            animations: "disabled",
            fullPage: true,
          });
          captures.push(name);
        }
      };
      if (state === "empty") await snap("pending");
      release();
      await page.waitForLoadState("networkidle");
      await snap(state);
    } finally {
      release();
      await page.unroute(api + pattern, handler);
    }
  }
  return captures;
}
