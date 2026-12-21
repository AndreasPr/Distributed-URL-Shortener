import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
const api = "http://127.0.0.1:3199";
const paths = ["/", "/features", "/pricing"];

test.beforeEach(async ({ page }) => {
  await page.route("https://challenges.cloudflare.com/**", (r) =>
    r.fulfill({
      contentType: "application/javascript",
      body: 'window.turnstile={render:(el,o)=>{o.callback("fixture");return "id"},remove:()=>{}}',
    }),
  );
});
async function home(page: Page, enabled = false) {
  await page.route(api + "/status", (r) =>
    r.fulfill({
      json: {
        anonymous_shorten_enabled: enabled,
        link_creation_enabled: true,
        read_only_mode: false,
      },
    }),
  );
  const loaded = page.waitForResponse(api + "/status");
  await page.goto("/");
  await loaded;
}
test("landing sequence, audience, code and FAQ controls", async ({ page }) => {
  await home(page);
  const sections = page.locator("#public-content > div > section");
  await expect(sections).toHaveCount(7);
  for (const [i, title] of [
    "Short links and QR codes",
    "Tailored tools",
    "Building something",
    "Everything you need",
    "Simple, Transparent Pricing",
    "Frequently Asked Questions",
    "Ready to create",
  ].entries()) {
    await expect(sections.nth(i).getByRole("heading").first()).toContainText(
      title,
    );
  }
  await expect(page.getByLabel("Destination URL")).toHaveCount(0);
  await page.getByRole("tab", { name: "Small Business" }).click();
  await expect(page.getByText("Sample · sample01")).toBeVisible();
  await page.keyboard.press("ArrowRight");
  await expect(page.getByText("utm_campaign:", { exact: true })).toBeVisible();
  await page.keyboard.press("End");
  await expect(page.getByText("Sample · cURL")).toBeVisible();
  await page.keyboard.press("Home");
  await expect(page.getByText("Sample creator")).toBeVisible();
  const examples = sections.nth(2);
  await examples.getByRole("tab", { name: /Model Context/ }).click();
  await expect(examples.locator("pre")).toContainText("create_short_url");
  await page.keyboard.press("ArrowLeft");
  await expect(examples.locator("pre")).toContainText(
    "X-API-Key: <YOUR_API_KEY>",
  );
  const question = page.getByRole("button", { name: "When do links expire?" });
  await question.click();
  await expect(question).toHaveAttribute("aria-expanded", "false");
  await page.keyboard.press("Enter");
  await expect(question).toHaveAttribute("aria-expanded", "true");
  await expect(page.getByText(/Set an expiry date/)).toBeVisible();
});
test("enabled quick link uses local PNG export", async ({ page }) => {
  await page.route(api + "/shorten/anonymous", (r) =>
    r.fulfill({
      json: {
        short_code: "demoQR",
        short_url: api + "/demoQR",
        expires_at: "2030-01-08T10:00:00Z",
      },
    }),
  );
  await home(page, true);
  await page.getByLabel("Destination URL").fill("https://example.org/");
  await page.getByRole("button", { name: "Create quick link" }).click();
  const file = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download QR" }).click();
  expect((await file).suggestedFilename()).toBe("relaymark-qr-demoQR.png");
});
test("mobile menu wraps keyboard focus and restores the trigger", async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 840 });
  await home(page);
  const menu = page.getByRole("button", { name: "Public menu" });
  await menu.click();
  const first = page.getByRole("link", { name: "Relaymark home" });
  const last = page
    .getByRole("navigation", { name: "Public navigation" })
    .getByRole("link", { name: "Console" });
  await last.focus();
  await page.keyboard.press("Tab");
  await expect(first).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  await expect(last).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(menu).toBeFocused();
  await page.getByRole("button", { name: "Toggle color theme" }).click();
  await expect(page.locator("html")).toHaveClass(/dark/);
});
test("session swap reserves space without progress text", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.addInitScript(() => {
    new MutationObserver(() => {
      if (
        document
          .querySelector(".marketing header")
          ?.textContent?.includes("Checking session")
      )
        document.documentElement.dataset.sessionFlash = "yes";
    }).observe(document, { childList: true, subtree: true });
  });
  await page.goto("/");
  const slot = page.locator("header .session");
  await expect(slot).toHaveText("Sign in");
  await page.evaluate(() => document.fonts.ready);
  const before = await slot.boundingBox();
  expect(before).not.toBeNull();
  await expect(page.locator("html")).not.toHaveAttribute(
    "data-session-flash",
    "yes",
  );
  await page.goto("/login");
  await page.getByLabel("Email", { exact: true }).fill("owner@example.test");
  await page.getByLabel("Password", { exact: true }).fill("test-password-only");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
  await page.goto("/");
  await expect(slot).toHaveText("Test owner");
  await page.evaluate(() => document.fonts.ready);
  expect(await slot.boundingBox()).toEqual(before);
  await expect(page.locator("html")).not.toHaveAttribute(
    "data-session-flash",
    "yes",
  );
});
test("public navigation resolves to real pages", async ({ page, request }) => {
  await page.goto("/");
  const hrefs = await page
    .locator(".marketing header a,.marketing footer a")
    .evaluateAll((links) =>
      Array.from(new Set(links.map((a) => a.getAttribute("href")!))),
    );
  expect(hrefs.length).toBeGreaterThan(10);
  for (const href of hrefs) {
    const [path, id] = href.split("#");
    const response = await request.get(path);
    expect(response.status(), href).toBe(200);
    if (id) expect(await response.text()).toContain('id="' + id + '"');
  }
});
test("pricing separates planned tiers from Free", async ({ page }) => {
  await page.goto("/pricing");
  await expect(page.locator('[data-plan="Free"]')).toContainText(
    "20 links per user per day",
  );
  for (const name of ["Pro", "Team", "Developer"]) {
    if (name === "Developer")
      await page.getByRole("tab", { name: /Developer/ }).click();
    const card = page.locator('[data-plan="' + name + '"]');
    await expect(card).toContainText("Planned");
    await expect(card).not.toContainText(/[$€£]/);
    await expect(card).toContainText("Price to be announced");
    await expect(card).not.toContainText(/\d/);
    await expect(card.locator("button,form")).toHaveCount(0);
    await expect(card.getByRole("link", { name: "Contact us" })).toHaveAttribute("href", "/contact");
  }
  await expect(page.getByRole("switch")).toBeDisabled();
});
for (const theme of ["light", "dark"])
  test("320px, axe and console " + theme, async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("console", (m) => {
      if (m.type() === "error") errors.push(m.text());
    });
    await page.setViewportSize({ width: 320, height: 900 });
    await page.addInitScript(
      (t) => localStorage.setItem("relaymark-theme", t),
      theme,
    );
    for (const path of paths) {
      await page.goto(path);
      await expect(page.locator("html")).toHaveClass(new RegExp(theme));
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
        path,
      ).toBeLessThanOrEqual(320);
      expect(
        (
          await new AxeBuilder({ page })
            .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
            .analyze()
        ).violations,
        path,
      ).toEqual([]);
      for (const tab of await page.getByRole("tab").all()) {
        await tab.click();
        expect(
          await page.evaluate(() => document.documentElement.scrollWidth),
          await tab.innerText(),
        ).toBeLessThanOrEqual(320);
      }
    }
    expect(errors).toEqual([]);
  });
