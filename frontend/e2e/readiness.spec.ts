import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import {
  publicPaths,
  siteOrigin,
  contentFor,
} from "../lib/content/public-pages";
import { articleDate, catalogDate } from "../lib/content/public-dates";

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
async function axe(page: Page) {
  const result = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
    .analyze();
  expect(result.violations, page.url()).toEqual([]);
}

test("every indexed page has unique metadata, truthful structured data and clean console", async ({
  page,
}) => {
  test.setTimeout(120000);
  const issues: string[] = [];
  page.on("console", (m) => {
    if (["warning", "error"].includes(m.type()))
      issues.push(new URL(page.url()).pathname + " " + m.text().slice(0, 150));
  });
  page.on("pageerror", (e) => issues.push(e.message));
  const titles = new Set(),
    descriptions = new Set();
  for (const path of publicPaths) {
    await test.step(path, async () => {
      await page.goto(path, { waitUntil: "networkidle" });
      const item = contentFor(path);
      const title = item.title.replace(/\.$/, "") + " | Relaymark";
      await expect(page).toHaveTitle(title);
      await expect(page.locator("h1")).toHaveCount(1);
      await expect(page.locator("main")).toHaveCount(1);
      await expect(
        page.getByRole("link", { name: "Skip to content" }),
      ).toHaveCount(1);
      expect(
        new URL(
          (await page.locator("link[rel=canonical]").getAttribute("href"))!,
        ).href,
      ).toBe(new URL(path, siteOrigin).href);
      const meta = (name: string) =>
        page.locator('meta[name="' + name + '"],meta[property="' + name + '"]');
      await expect(meta("description")).toHaveAttribute(
        "content",
        item.lead.text,
      );
      await expect(meta("robots")).toHaveAttribute(
        "content",
        /^index, follow$/,
      );
      await expect(meta("og:title")).toHaveAttribute("content", title);
      expect(
        new URL((await meta("og:url").getAttribute("content"))!).href,
      ).toBe(new URL(path, siteOrigin).href);
      for (const key of ["og:image", "twitter:image"])
        await expect(meta(key)).toHaveAttribute(
          "content",
          siteOrigin + "/opengraph-image",
        );
      await expect(meta("twitter:card")).toHaveAttribute(
        "content",
        "summary_large_image",
      );
      titles.add(title);
      descriptions.add(item.lead.text);
      const scripts = page.locator('script[type="application/ld+json"]');
      const data = (await scripts.allTextContents()).map((text) =>
        JSON.parse(text),
      );
      const common = { "@context": "https://schema.org" };
      if (path === "/")
        expect(data).toEqual([
          {
            ...common,
            "@type": "WebSite",
            name: "Relaymark",
            description: item.lead.text,
            url: siteOrigin,
          },
          {
            ...common,
            "@type": "SoftwareApplication",
            name: "Relaymark",
            description: item.lead.text,
            offers: {
              "@type": "Offer",
              name: "Free",
              price: 0,
              priceCurrency: "USD",
            },
          },
        ]);
      else if (path.startsWith("/blog/"))
        expect(data).toEqual([
          {
            ...common,
            "@type": "Article",
            headline: item.title,
            description: item.lead.text,
            url: siteOrigin + path,
            datePublished: articleDate,
          },
        ]);
      else expect(data).toEqual([]);
    });
  }
  expect(titles.size).toBe(publicPaths.length);
  expect(descriptions.size).toBe(publicPaths.length);
  expect(issues).toEqual([]);
});
test("release dates, manifest and security contact expiry", async ({
  request,
}) => {
  const sitemap = await (await request.get("/sitemap.xml")).text();
  expect(catalogDate).toBe("2026-12-15");
  expect(articleDate).toBe("2026-12-15");
  expect(
    [...sitemap.matchAll(/<lastmod>(.*?)<\/lastmod>/g)].map((m) => m[1]),
  ).toEqual(publicPaths.map(() => catalogDate));
  const manifest = await (await request.get("/manifest.webmanifest")).json();
  expect(manifest).toMatchObject({
    name: "Relaymark",
    short_name: "Relaymark",
    theme_color: "#1d4ed8",
  });
  for (const icon of manifest.icons)
    expect((await request.get(icon.src)).ok()).toBeTruthy();
  const security = await request.get("/.well-known/security.txt");
  expect(security.status()).toBe(200);
  expect(security.headers()["content-type"]).toContain("text/plain");
  const fields = Object.fromEntries(
    (await security.text())
      .trim()
      .split("\n")
      .map((line) => line.split(": ")),
  );
  expect(
    fields.Contact === siteOrigin + "/abuse" ||
      /^mailto:\S+@\S+$/.test(fields.Contact),
  ).toBe(true);
  expect(fields.Policy).toBe(siteOrigin + "/security");
  expect(Date.parse(fields.Expires) - Date.now()).toBeGreaterThan(
    30 * 86400000,
  );
});
test("non-public screens remain noindex", async ({ page }) => {
  test.setTimeout(90000);
  for (const path of [
    "/login",
    "/signup",
    "/forgot-password",
    "/reset-password",
    "/report/one",
    "/warn/one",
    "/unlock/one",
    "/bio",
    "/bio/fixture-bio",
    "/demo",
    "/demo/design",
    "/dashboard",
    "/links",
    "/links/one",
    "/analytics",
    "/settings",
    "/health",
    "/flagged",
    "/account",
    "/design",
    "/api-keys",
    "/app/keys",
    "/app/mcp",
    "/app/bio",
    "/app/admin/flags",
    "/app/members",
    "/app/settings/members",
    "/app/settings/audit",
  ]) {
    if (path === "/dashboard") await login(page);
    else await page.goto(path);
    await expect(
      page.locator("meta[name=robots]").first(),
      path,
    ).toHaveAttribute("content", /noindex/);
    if (path === "/app/bio") await expect(page.getByRole("heading", { name: "Live Mobile Mockup" })).toBeVisible();
    await expect(page.locator("h1"), path).toHaveCount(1);
    await expect(
      page.locator('a[href="#main-content"],a[href="#public-content"]').first(),
      path,
    ).toBeAttached();
  }
});
for (const theme of ["light", "dark"])
  test("404 navigation and keyboard " + theme, async ({ page }) => {
    await page.addInitScript(
      (t) => localStorage.setItem("relaymark-theme", t),
      theme,
    );
    expect((await page.goto("/unknown-public-path"))?.status()).toBe(404);
    await expect(
      page.getByRole("heading", { name: "Page not found" }),
    ).toBeVisible();
    await axe(page);
    await page.keyboard.press("Tab");
    await expect(
      page.getByRole("link", { name: "Skip to content" }),
    ).toBeFocused();
    for (let i = 0; i < 40; i++) {
      await page.keyboard.press("Tab");
      if (await page.locator("footer :focus").count()) break;
    }
    await expect(page.locator("footer :focus")).toHaveCount(1);
    await login(page);
    expect((await page.goto("/app/nonexistent"))?.status()).toBe(404);
    await expect(
      page.getByRole("navigation", { name: "Main navigation" }),
    ).toBeVisible();
    await expect(
      page.getByRole("link", { name: "Back to dashboard" }),
    ).toHaveAttribute("href", "/dashboard");
    await axe(page);
    await page.keyboard.press("Control+k");
    await expect(page.getByLabel("Search commands")).toBeFocused();
    await page.keyboard.press("Escape");
    await page.goto("/design");
    const trigger = page.getByRole("button", { name: "Open example dialog" });
    await trigger.focus();
    await page.keyboard.press("Enter");
    await expect(page.getByRole("dialog")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(trigger).toBeFocused();
  });
