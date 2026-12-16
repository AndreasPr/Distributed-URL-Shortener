import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { createServer, type ServerResponse } from "node:http";
import { once } from "node:events";

async function check(page: Page) {
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
    .analyze();
  expect(results.violations, page.url()).toEqual([]);
}
async function login(page: Page) {
  await page.route("https://challenges.cloudflare.com/**", (r) =>
    r.fulfill({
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

if (process.env.SYSTEM_ERROR_FIXTURE === "true")
  for (const theme of ["light", "dark"]) {
    test(
      "retry restores public, auth and app content " + theme,
      async ({ page }) => {
        await page.addInitScript(
          (t) => localStorage.setItem("relaymark-theme", t),
          theme,
        );
        for (const path of [
          "/about",
          "/forgot-password",
          "/app/fixture-retry",
        ]) {
          if (path.startsWith("/app/")) await login(page);
          await page.goto(path);
          await expect(
            page.getByRole("heading", { name: "Something went wrong" }),
          ).toBeVisible();
          await expect(page.locator("main")).not.toContainText(
            "PRIVATE_BOUNDARY",
          );
          await expect(
            page.getByRole("link", { name: "Home", exact: true }),
          ).toBeVisible();
          await expect(page.locator("html")).toHaveClass(new RegExp(theme));
          await check(page);
          await page.evaluate(() =>
            document.documentElement.setAttribute("data-recovered", ""),
          );
          await page.getByRole("button", { name: "Try again" }).click();
          await expect(
            page.getByRole("heading", { name: "Recovered screen" }),
          ).toBeVisible();
        }
      },
    );
    test("streamed skeletons and transition CLS " + theme, async ({ page }) => {
      test.setTimeout(120000);
      await page.addInitScript(
        (t) => localStorage.setItem("relaymark-theme", t),
        theme,
      );
      await page.emulateMedia({ reducedMotion: "reduce" });
      await login(page);
      await page.route("**/workspaces/*/**", (r) =>
        r.fulfill({ status: 403, json: { detail: "Forbidden" } }),
      );
      await page.route("**/urls/one", (r) =>
        r.fulfill({ status: 404, json: { detail: "Not found" } }),
      );
      await page.addInitScript(() => {
        const changes: number[] = [];
        Object.assign(window, { changes });
        new PerformanceObserver((list) => {
          for (const e of list.getEntries() as (PerformanceEntry & {
            value: number;
            hadRecentInput: boolean;
          })[])
            if (!e.hadRecentInput) changes.push(e.value);
        }).observe({ type: "layout-shift", buffered: true });
      });
      const pending = new Set<ServerResponse>();
      const server = createServer((_, response) => pending.add(response));
      server.listen(0, "127.0.0.1");
      await once(server, "listening");
      try {
        const address = server.address();
        if (!address || typeof address === "string")
          throw Error("No fixture port");
        await page.setExtraHTTPHeaders({ "x-test-gate": String(address.port) });
        for (const path of [
          "dashboard",
          "links",
          "links/one",
          "analytics",
          "app/bio",
          "app/settings/members",
          "app/settings/audit",
          "app/keys",
          "settings",
          "blog",
          "docs",
        ]) {
          await page.goto("/" + path, { waitUntil: "commit" });
          await expect(
            page.locator("[data-loading] [data-slot=skeleton]").first(),
          ).toBeVisible();
          await expect(page.locator("h1")).toHaveCount(1);
          await check(page);
          expect(pending.size).toBeGreaterThan(0);
          for (const res of pending) res.end("ready");
          pending.clear();
          await expect(page.locator("[data-loading]")).toHaveCount(0);
          await page.waitForLoadState("networkidle");
          const shifts = await page.evaluate(
            () => (window as unknown as { changes: number[] }).changes,
          );
          const cls = shifts.reduce((n, x) => n + x, 0);
          console.log(path, theme, cls);
          expect.soft(cls, path).toBeLessThan(0.05);
        }
      } finally {
        for (const res of pending) res.end();
        server.closeAllConnections();
        server.close();
      }
    });
  }
