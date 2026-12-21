import { expect, test } from "@playwright/test";

test("landing copies the displayed example and confirms success", async ({
  page,
  context,
}) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/");
  const panel = page.locator(".example:visible").first();
  await panel.getByRole("button", { name: "Copy", exact: true }).click();
  await expect(
    panel.getByRole("button", { name: "Copied", exact: true }),
  ).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(
    await panel.locator("code").textContent(),
  );
  await expect(
    panel.getByRole("button", { name: "Copy", exact: true }),
  ).toBeVisible();
});

test("developer samples support arrow navigation", async ({ page }) => {
  await page.goto("/developers");
  const tabs = page.getByRole("tablist", { name: "Request examples" });
  await tabs.getByRole("tab", { name: /curl/i }).focus();
  for (const [language, text] of [
    ["JSON", "create_short_url"],
    ["JavaScript", "fetch("],
    ["Python", "urllib.request"],
  ]) {
    await page.keyboard.press("ArrowRight");
    await expect(page.getByRole("tabpanel")).toContainText(language);
    await expect(page.getByRole("tabpanel")).toContainText(text);
  }
});

test("documentation topics move keyboard focus into the article", async ({
  page,
}) => {
  await page.goto("/docs");
  await expect(page.locator("#quickstart pre")).toHaveCount(2);
  const nav = page.getByRole("navigation", { name: "Documentation" });
  await nav.getByRole("link", { name: /Rate Limits/ }).press("Enter");
  await expect(page.locator("#rate-limits")).toBeFocused();
  await expect(
    nav.getByRole("link", { name: "Developer tools" }),
  ).toHaveAttribute("href", "/developers");
});

test("QR actions copy the input and disable on invalid input", async ({
  page,
  context,
}) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/qr-codes");
  const field = page.getByLabel("Destination URL");
  await field.fill("https://example.org/print");
  const svg = await page
    .getByRole("button", { name: "Download SVG" })
    .boundingBox();
  const png = await page
    .getByRole("button", { name: "Download PNG" })
    .boundingBox();
  expect(svg!.width).toBeGreaterThan(png!.width);
  expect(svg!.y).toBeLessThan(png!.y);
  await page.getByRole("button", { name: "Copy address" }).click();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(
    "https://example.org/print",
  );
  await field.fill("invalid");
  for (const name of ["Copy address", "Download SVG", "Download PNG"])
    await expect(page.getByRole("button", { name })).toBeDisabled();
});
