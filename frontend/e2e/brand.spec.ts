import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { publicPaths } from "../lib/content/public-pages";

const authenticated = [
  "/dashboard",
  "/links",
  "/links/one",
  "/analytics",
  "/health",
  "/settings",
  "/account",
  "/design",
  "/flagged",
  "/app/admin/flags",
  "/app/bio",
  "/app/mcp",
  "/app/keys",
  "/api-keys",
  "/app/members",
  "/app/settings/members",
  "/app/settings/audit",
];
const visitors = [
  ...publicPaths,
  "/login",
  "/signup",
  "/forgot-password",
  "/reset-password",
  "/warn/one",
  "/report/one",
  "/unlock/one",
  "/bio",
  "/bio/fixture-bio",
  "/missing-brand",
  "/demo",
  "/demo/dashboard",
  "/demo/links",
  "/demo/links/sample01",
  "/demo/analytics",
  "/demo/app/mcp",
  "/demo/app/bio",
  "/demo/app/admin/flags",
  "/demo/flagged",
  "/demo/health",
  "/demo/settings",
  "/demo/design",
  "/demo/app/keys",
];

async function accessible(page: Page) {
  const result = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
    .analyze();
  expect(result.violations, page.url()).toEqual([]);
}

async function palette(page: Page, dark: boolean) {
  const problems = await page.evaluate((dark) => {
    const issues = new Set<string>();
    const primary = dark ? "#93c5fd" : "#1d4ed8";
    const body = getComputedStyle(document.body);
    if (
      body.backgroundColor !== (dark ? "rgb(7, 8, 12)" : "rgb(248, 250, 252)")
    )
      issues.add("body background");
    if (body.color !== (dark ? "rgb(248, 250, 252)" : "rgb(15, 23, 42)"))
      issues.add("body foreground");
    const retired =
      /rgba?\((?:15, 118, 110|94, 234, 212|17, 94, 89|220, 243, 238)(?:\)|,)/;
    for (const el of document.querySelectorAll("body, body *")) {
      const style = getComputedStyle(el);
      for (const token of ["--primary", "--ring"]) {
        if (style.getPropertyValue(token).trim() !== primary)
          issues.add(el.tagName + token);
      }
      for (const paint of [
        style.backgroundColor,
        style.color,
        style.outlineColor,
        style.borderColor,
        style.boxShadow,
        style.fill,
        style.stroke,
      ]) {
        if (retired.test(paint)) issues.add(el.tagName + paint);
      }
    }
    for (const svg of document.querySelectorAll("[data-brand-mark]")) {
      const paths = Array.from(svg.querySelectorAll("path"), (p) =>
        p.getAttribute("d"),
      );
      if (
        paths.join("|") !== "M8.5 7.5L15.5 14.5|M14 6H18V10|M10 18H6V14" ||
        svg.querySelectorAll("circle").length !== 2 ||
        getComputedStyle(svg.querySelector("rect")!).fill !==
          "rgb(29, 78, 216)" ||
        getComputedStyle(svg.querySelector("path")!).stroke !==
          "rgb(255, 255, 255)"
      )
        issues.add("mark");
    }
    return [...issues];
  }, dark);
  expect(problems, page.url()).toEqual([]);
}

for (const theme of ["light", "dark"]) {
  const dark = theme === "dark";
  const blue = dark ? "rgb(147, 197, 253)" : "rgb(29, 78, 216)";
  test(
    "brand across visitor and authenticated pages " + theme,
    async ({ page }) => {
      test.setTimeout(120000);
      await page.addInitScript(
        (t) => localStorage.setItem("relaymark-theme", t),
        theme,
      );
      await page.route("https://challenges.cloudflare.com/**", (r) =>
        r.fulfill({
          contentType: "application/javascript",
          body: 'window.turnstile={render:(el,o)=>{o.callback("fixture");return "test"},remove:()=>{}}',
        }),
      );
      const api = "http://127.0.0.1:3199";
      const link = {
        short_code: "one",
        long_url: "https://example.com/",
        click_count: 0,
        created_at: "2026-01-01",
        expires_at: null,
      };
      await page.route(api + "/urls/one", (r) => r.fulfill({ json: link }));
      await page.route(api + "/urls/one/status", (r) =>
        r.fulfill({
          json: {
            short_code: "one",
            status: "active",
            verdict: "clean",
            expires_at: null,
          },
        }),
      );
      await page.route(api + "/analytics/one", (r) =>
        r.fulfill({
          json: { short_code: "one", total_clicks: 0, timestamps: [] },
        }),
      );
      await page.route(api + "/workspaces/*/**", (r) =>
        r.fulfill({ status: 403, json: { detail: "Forbidden" } }),
      );
      await page.route(api + "/workspaces/*/usage", (r) =>
        r.fulfill({
          json: {
            attribution: { agent: 0, human: 1, api: 0, unknown: 0 },
            plan: { id: "free", status: "active" },
            meters: [],
            plans: [],
            declared: [],
          },
        }),
      );
      for (const path of [...new Set([...visitors, ...authenticated])]) {
        await test.step(path, async () => {
          if (path === "/dashboard") {
            await page.goto("/login");
            await page
              .getByLabel("Email", { exact: true })
              .fill("owner@example.test");
            await page
              .getByLabel("Password", { exact: true })
              .fill("test-password-only");
            await page
              .getByRole("button", { name: "Sign in", exact: true })
              .click();
            await expect(page).toHaveURL(/dashboard$/);
          } else await page.goto(path);
          if (authenticated.includes(path))
            expect(new URL(page.url()).pathname).toBe(
              path === "/api-keys"
                ? "/app/keys"
                : path === "/app/members"
                  ? "/app/settings/members"
                  : path,
            );
          await expect(page.locator("html")).toHaveClass(new RegExp(theme));
          await expect(
            page
              .locator(
                "header [data-brand-mark]:visible, aside [data-brand-mark]:visible",
              )
              .first(),
          ).toBeVisible();
          if (publicPaths.includes(path))
            await expect(
              page.locator("footer [data-brand-mark]"),
            ).toBeVisible();
          await expect(
            page.getByRole("heading", { name: "Something went wrong" }),
          ).toHaveCount(0);
          await palette(page, dark);
          if (["/dashboard", "/links", "/settings", "/login"].includes(path))
            await accessible(page);
          if (path === "/dashboard")
            await expect(
              page.locator('aside a[aria-current="page"]'),
            ).toHaveCSS("color", blue);
          if (["/links/one", "/analytics"].includes(path)) {
            const heading = page.locator("main h1");
            await expect(heading).toHaveCSS(
              "font-size",
              path === "/links/one" ? "24px" : "20px",
            );
            await expect(heading).toHaveCSS("font-weight", "700");
          }
        });
      }
    },
  );

  test("buttons, badges, links and body portals " + theme, async ({ page }) => {
    await page.addInitScript(
      (t) => localStorage.setItem("relaymark-theme", t),
      theme,
    );
    await page.goto("/demo/design");
    const button = (name: string) =>
      page.getByRole("button", { name, exact: true });
    await expect(button("Primary action")).toHaveCSS("background-color", blue);
    await expect(button("Link action")).toHaveCSS("color", blue);
    await expect(page.getByText("Active", { exact: true }).first()).toHaveCSS(
      "background-color",
      blue,
    );
    await page.keyboard.press("Tab");
    await button("Primary action").focus();
    await expect(button("Primary action")).toHaveCSS("border-top-color", blue);
    for (const [label, selector] of [
      ["Open example dialog", "[role=dialog]"],
      ["Example menu", "[role=menu]"],
      ["Open command palette", "[cmdk-root]"],
      ["Focus for a tooltip", "[role=tooltip]"],
      ["Show toast", "[data-sonner-toast]"],
    ]) {
      if (label === "Focus for a tooltip") await button(label).hover();
      else await button(label).click();
      await expect(page.locator(selector)).toBeAttached();
      await palette(page, dark);
      // Exercise the actual utility classes in the portal's inheritance context.
      const colors = await page.locator(selector).evaluate((container) => {
        const probes = [
          ["button", "bg-primary"],
          ["button", "ring-ring outline-ring"],
          ["a", "text-primary"],
          ["a", "bg-accent text-primary"],
          ["span", "bg-primary"],
        ];
        return probes.map(([tag, classes], index) => {
          const node = document.createElement(tag);
          node.className = classes;
          node.hidden = true;
          container.append(node);
          const style = getComputedStyle(node);
          const paint =
            index === 1
              ? style.outlineColor
              : index === 2 || index === 3
                ? style.color
                : style.backgroundColor;
          node.remove();
          return paint;
        });
      });
      expect(colors, label).toEqual(Array(5).fill(blue));
      if (label === "Open example dialog") await accessible(page);
      await page.keyboard.press("Escape");
    }
  });
}
