import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
const api = "http://127.0.0.1:3199";
async function login(page: Page) {
  await page.route("https://challenges.cloudflare.com/**", (route) =>
    route.fulfill({
      contentType: "application/javascript",
      body: 'window.turnstile={render:(el,o)=>{o.callback("fixture");return "test"},remove:()=>{}}',
    }),
  );
  await page.goto("/login");
  await page.getByLabel("Email", { exact: true }).fill("owner@example.test");
  await page.getByLabel("Password", { exact: true }).fill("test-password-only");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
}
const card = (page: Page, name: string) =>
  page
    .locator("[data-slot=card]")
    .filter({ has: page.getByRole("heading", { name, exact: true }) });
for (const origins of [
  ["agent", "api", "human", null, "agent"],
  [null, "api", "human"],
  [],
]) {
  test(
    "loaded dashboard attribution " + JSON.stringify(origins),
    async ({ page }) => {
      const speculative: string[] = [];
      const requests: string[] = [];
      page.on("request", (req) => {
        const url = new URL(req.url());
        if (
          url.port === "3100" &&
          ["/links", "/app/settings/audit", "/app/settings/members"].includes(
            url.pathname,
          )
        )
          speculative.push(url.pathname);
        if (
          url.origin === api &&
          !["/me", "/workspaces", "/status"].includes(url.pathname) &&
          !url.pathname.startsWith("/auth/")
        )
          requests.push(url.pathname);
      });
      const rows = origins.map((created_via, i) => ({
        short_code: "code" + i,
        long_url: "https://example.com",
        created_at: new Date().toISOString(),
        click_count: i,
        expires_at:
          i === 0 ? new Date(Date.now() + 86400000).toISOString() : null,
        created_via,
      }));
      await page.route(api + "/urls", (r) => r.fulfill({ json: rows }));
      await login(page);
      const agents = card(page, "Agent-created links (loaded)");
      await expect(agents).toContainText(
        "Among the " + rows.length + " loaded links",
      );
      await expect(agents.locator("[data-slot=card-content]")).toHaveText(
        String(origins.filter((x) => x === "agent").length),
      );
      await expect(
        card(page, "Clicks on listed links").locator(
          "[data-slot=card-content]",
        ),
      ).toHaveText(String(rows.reduce((n, r) => n + r.click_count, 0)));
      await expect(
        card(page, "Links expiring soon").locator("[data-slot=card-content]"),
      ).toHaveText(rows.length ? "1" : "0");
      await expect(
        page.getByRole("region", { name: "Top links by clicks" }),
      ).toContainText("Among the " + rows.length + " loaded links");
      if (rows.length)
        await expect(
          page
            .getByRole("region", { name: "Top links by clicks" })
            .getByRole("listitem")
            .first(),
        ).toContainText(rows.at(-1)!.short_code);
      if (rows.length) {
        const plot=page.getByRole("group",{name:"Daily link creations by source"});
        await expect(plot.locator("circle")).toHaveCount(14);
        await expect(plot.locator("circle").last()).toHaveAttribute("aria-label",new RegExp("Links "+rows.length+", People 1, API keys 1, Agents .reported. "+origins.filter(x=>x==="agent").length));
      } else await expect(page.getByText("No links created in this window")).toBeVisible();
      expect(requests.filter((p) => p === "/urls")).toHaveLength(1);
      expect(speculative).toEqual([]);
      expect(requests.filter(path=>/^\/workspaces\/[^/]+\/usage$/.test(path))).toHaveLength(1);
      expect([...new Set(requests)].sort()).toEqual(["/health", "/urls",expect.stringMatching(/^\/workspaces\/[^/]+\/usage$/)]);
    },
  );
}
test("protected list, workspace switch, palette and usage hash", async ({
  page,
}) => {
  await page.goto("/links");
  await expect(page).toHaveURL(/login\?next=%2Flinks/i);
  await login(page);
  await page.getByRole("link", { name: "View all links" }).click();
  await expect(page).toHaveURL(/\/links$/);
  await expect(
    page.getByRole("link", { name: "Links", exact: true }),
  ).toHaveAttribute("aria-current", "page");
  await expect(
    page.getByRole("link", { name: "personal-code", exact: true }),
  ).toBeVisible();
  await page
    .getByLabel("Workspace", { exact: true })
    .click();
  await page.getByRole("menuitem", { name: /Team/ }).click();
  await expect(
    page.getByRole("link", { name: "team-code", exact: true }),
  ).toBeVisible();
  await page.keyboard.press("Control+k");
  await expect(
    page.getByRole("option", { name: "Open personal-code" }),
  ).toHaveCount(0);
  await page.getByLabel("Search commands").fill("Open team-code");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/links\/team-code$/);
  await page.route(api + "/workspaces/*/usage", (r) =>
    r.fulfill({
      json: {
        attribution: { agent: 117, human: 0, api: 1, unknown: 0 },
        plan: { id: "free", status: "active" },
        meters: [],
        plans: [],
        declared: [],
      },
    }),
  );
  await page.goto("/settings");
  await page.getByRole("link", { name: "Usage", exact: true }).click();
  await expect(
    page.getByRole("link", { name: "Usage", exact: true }),
  ).toHaveAttribute("aria-current", "page");
  await expect(
    page
      .getByRole("region", { name: "Workspace usage" })
      .getByText("117", { exact: true }),
  ).toBeVisible();
  await page.goBack();
  await expect(page.getByRole("link", { name: "Appearance" })).toHaveAttribute(
    "aria-current",
    "page",
  );
});
for (const theme of ["light", "dark"]) {
  test(
    "sample dashboard and links, modal and mobile shell " + theme,
    async ({ page }) => {
      await page.setViewportSize({ width: 360, height: 900 });
      await page.addInitScript(
        (t) => localStorage.setItem("relaymark-theme", t),
        theme,
      );
      const errors: string[] = [];
      page.on("console", (m) => {
        if (m.type() === "error") errors.push(m.text());
      });
      page.on("pageerror", (e) => errors.push(e.message));
      const check = async () => {
        // App Router streams metadata independently of the in-memory rows.
        await expect(page).toHaveTitle("Relaymark | Short links and click analytics");
        expect(
          await page.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth,
          ),
        ).toBe(true);
        expect(
          (
            await new AxeBuilder({ page })
              .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
              .analyze()
          ).violations,
        ).toEqual([]);
      };
      await page.goto("/demo/dashboard");
      const agents = card(page, "Agent-created links (loaded)");
      await expect(agents).toContainText("Sample · Among the 20 loaded links");
      const agentCount = await agents
        .locator("[data-slot=card-content]")
        .innerText();
      await expect(page.locator("tbody tr")).toHaveCount(5);
      await check();
      await page.getByRole("button", { name: "Open navigation" }).click();
      await page
        .getByRole("dialog")
        .getByRole("link", { name: "Links", exact: true })
        .press("Enter");
      await expect(page).toHaveURL(/\/demo\/links$/);
      await expect(page.getByRole("dialog")).toHaveCount(0);
      await expect(page.locator("tbody tr")).toHaveCount(20);
      expect(agentCount).toEqual(
        String(
          await page
            .locator("tbody tr")
            .filter({ hasText: "Agent (self-reported)" })
            .count(),
        ),
      );
      await check();
      const create = page.getByRole("button", {
        name: "Create Short Link",
        exact: true,
      });
      await create.click();
      await page.getByLabel("Destination Target URL", { exact: true }).fill("invalid");
      await page.getByRole("button", { name: "Create Short Link", exact: true }).click();
      await expect(page.getByRole("dialog").getByRole("alert")).toBeVisible();
      await check();
      await page.keyboard.press("Escape");
      await expect(create).toBeFocused();
      await create.press("Enter");
      await page
        .getByLabel("Destination Target URL", { exact: true })
        .fill("https://example.com/test");
      await page.getByRole("button", { name: /Show Advanced Options/ }).click();
      await page.getByLabel("UTM source", { exact: true }).fill("newsletter");
      await expect(page.getByLabel("Final URL preview")).toHaveValue(
        /utm_source=newsletter/,
      );
      await check();
      await page.keyboard.press("Escape");
      expect(errors).toEqual([]);
    },
  );
}

for (const [path, endpoint, loading, empty] of [
  ["/app/bio", "/workspaces/*/bio", "Loading bio page…", "Handle"],
  [
    "/app/mcp",
    "/workspaces/*/usage",
    "Loading counts…",
    "Attribution counts unavailable.",
  ],
  ["/settings", "/workspaces/*/usage", "Loading usage…", "daily links"],
  ["/links", "/urls", "Loading recent URLs...", "No links yet"],
]) {
  test(
    "loading, denial, recovery and empty content " + path,
    async ({ page }) => {
      await login(page);
      let release!: () => void;
      const pending = new Promise<void>((resolve) => {
        release = resolve;
      });
      let denied = true;
      await page.route(api + endpoint, async (r) => {
        await pending;
        if (denied)
          return r.fulfill({ status: 403, json: { detail: "Forbidden" } });
        const usage = {
          plan: { id: "free", status: "active" },
          meters: [
            {
              name: "daily_links",
              used: 0,
              limit: 20,
              period: "day",
              unit: "links",
              resets_at: null,
            },
          ],
          plans: [],
          declared: [],
        };
        return r.fulfill({
          json:
            path === "/links"
              ? []
              : path === "/app/bio"
                ? { page: null }
                : usage,
        });
      });
      await page.goto(path);
      const main = page.getByRole("main");
      try {
        await expect(main.getByText(loading, { exact: true })).toBeAttached();
      } finally {
        release();
      }
      await expect(main.getByRole("alert")).toBeVisible();
      denied = false;
      await main.getByRole("button", { name: /^Retry/ }).click();
      await expect(main.getByText(empty, { exact: true })).toBeVisible();
    },
  );
}
