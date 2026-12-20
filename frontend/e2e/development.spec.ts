import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const destinations = [
  ["/app/settings/webhooks", "Webhooks & Events", "/app/keys"],
  ["/app/settings/billing", "Billing & Invoices", "/settings#usage"],
  ["/app/admin/overview", "Admin overview", "/health"],
  ["/app/admin/customers", "Customers", "/flagged"],
] as const;

async function login(page: Page, admin: boolean) {
  await page.route("https://challenges.cloudflare.com/**", (route) =>
    route.fulfill({
      contentType: "application/javascript",
      body: 'window.turnstile={render:(el,o)=>{o.callback("fixture");return "test"},remove:()=>{}}',
    }),
  );
  await page.route("http://127.0.0.1:3199/me", async (route) => {
    const response = await route.fetch();
    await route.fulfill({
      response,
      json: { ...(await response.json()), platform_admin: admin },
    });
  });
  await page.goto("/login");
  await page.getByLabel("Email", { exact: true }).fill("owner@example.test");
  await page.getByLabel("Password", { exact: true }).fill("test-password-only");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
}

for (const theme of ["light", "dark"]) {
  for (const [path, title, target] of destinations) {
    test(`${title} honest console state ${theme}`, async ({ page }) => {
      const errors: string[] = [];
      page.on("pageerror", (error) => errors.push(error.message));
      page.on("console", (message) => {
        if (message.type() === "error") errors.push(message.text());
      });
      await page.addInitScript(
        (t) => localStorage.setItem("relaymark-theme", t),
        theme,
      );
      await login(page, path.startsWith("/app/admin/"));
      const item = page.locator('aside.console-sidebar a[href="' + path + '"]');
      await expect(item).toContainText("Soon");
      await item.click();
      await expect(page).toHaveTitle(title + " | Relaymark");
      await expect(page.locator('meta[name="robots"]')).toHaveAttribute(
        "content",
        /noindex/,
      );
      expect(
        await (await page.request.get("/sitemap.xml")).text(),
      ).not.toContain(path);
      await expect(page.locator("html")).toHaveClass(new RegExp(theme));
      const main = page.getByRole("main");
      if (path.startsWith("/app/settings/"))
        await expect(main.getByRole("link", { name: title })).toHaveAttribute(
          "aria-current",
          "page",
        );
      await expect(
        main.getByText("Under development", { exact: true }),
      ).toBeVisible();
      await expect(
        main.locator("input,button,select,textarea,form,[contenteditable]"),
      ).toHaveCount(0);
      await expect(main).not.toContainText(/[0-9$€]/);
      for (const href of [target, "/dashboard"]) {
        await expect(
          main.locator('a[href="' + href + '"]').first(),
        ).toBeVisible();
        const response = await page.request.get(href, { maxRedirects: 0 });
        expect(response.status()).toBe(200);
      }
      expect(
        (
          await new AxeBuilder({ page })
            .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
            .analyze()
        ).violations,
      ).toEqual([]);
      await page.setViewportSize({ width: 390, height: 844 });
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      ).toBe(true);
      expect(errors).toEqual([]);
    });
  }
}

test("workspace owners cannot open platform previews", async ({ page }) => {
  await login(page, false);
  for (const [path] of destinations.filter(([path]) =>
    path.startsWith("/app/admin/"),
  )) {
    await page.goto(path);
    await expect(page.getByRole("main").getByRole("alert")).toContainText(
      "platform administrators (403)",
    );
    await expect(page.locator('a[href="' + path + '"]')).toHaveCount(0);
    await expect(page.getByText("Under development")).toHaveCount(0);
  }
});
