import { expect, test } from "@playwright/test";
import { publicPaths, siteOrigin } from "../lib/content/public-pages";
import { posts } from "../lib/content/posts";
test("sitemap has only indexed public URLs and every one resolves directly", async ({
  request,
}) => {
  const xml = await (await request.get("/sitemap.xml")).text();
  const urls = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
  expect(urls.sort()).toEqual(
    publicPaths.map((p) => new URL(p, siteOrigin).href).sort(),
  );
  expect(xml).not.toContain("/health");
  for (const u of urls)
    expect(
      (await request.get(new URL(u).pathname, { maxRedirects: 0 })).status(),
      u,
    ).toBe(200);
});
for (const theme of ["light", "dark"])
  test("public chrome and phone width " + theme, async ({ page }) => {
    test.setTimeout(120000);
    await page.setViewportSize({ width: 320, height: 900 });
    await page.addInitScript(
      (t) => localStorage.setItem("relaymark-theme", t),
      theme,
    );
    await page.route("**/warnings/fixture", (r) =>
      r.fulfill({ json: { host: "example.org", reasons: ["public_report"] } }),
    );
    await page.route("https://challenges.cloudflare.com/**", (r) =>
      r.fulfill({
        contentType: "application/javascript",
        body: "window.turnstile={render:()=>1,remove:()=>{}}",
      }),
    );
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("console", (msg) => {
      if (msg.type() === "error" && !msg.text().includes("404 (Not Found)"))
        errors.push(msg.text());
    });
    for (const path of [
      ...publicPaths,
      "/report/fixture",
      "/warn/fixture",
      "/unlock/fixture",
      "/unknown-route",
    ]) {
      const res = await page.goto(path);
      expect(res?.status()).toBe(path === "/unknown-route" ? 404 : 200);
      await expect(page.locator(".marketing header")).toBeVisible();
      await expect(page.locator(".marketing footer")).toBeVisible();
      await expect(page.locator("html")).toHaveClass(new RegExp(theme));
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
        path,
      ).toBe(true);
    }
    expect(errors).toEqual([]);
  });
test("documentation and phone navigation by keyboard", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 900 });
  await page.goto("/docs");
  const trigger = page.getByRole("button", { name: "Public menu" });
  await trigger.focus();
  await page.keyboard.press("Enter");
  await expect(trigger).toHaveAttribute("aria-expanded", "true");
  await page.keyboard.press("Escape");
  await expect(trigger).toBeFocused();
  const toc = page.getByRole("navigation", { name: "Documentation" });
  await toc.getByText("Quickstart").focus();
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await expect(page.locator("#authentication")).toBeFocused();
});
test("QR studio produces local vector and raster files", async ({ page }) => {
  await page.goto("/qr-codes");
  const url = page.getByLabel("Destination URL");
  await url.fill("javascript:invalid");
  await expect(
    page.getByRole("button", { name: "Download SVG" }),
  ).toBeDisabled();
  await url.fill("https://example.com/guide");
  await expect(
    page.getByRole("img", { name: "Static QR preview" }),
  ).toBeVisible();
  for (const framed of [false, true]) {
    if (framed) {
      await page.getByLabel("Include frame").check();
      await page.getByLabel("Frame caption").fill("READ ME");
      await page.getByRole("button", { name: "Dots" }).click();
    }
    for (const format of ["SVG", "PNG"]) {
      const wait = page.waitForEvent("download");
      await page.getByRole("button", { name: "Download " + format }).click();
      const download = await wait;
      expect(download.suggestedFilename()).toBe(
        "relaymark-static." + format.toLowerCase(),
      );
      const chunks = [];
      for await (const chunk of await download.createReadStream())
        chunks.push(chunk);
      const data = Buffer.concat(chunks);
      if (format === "PNG")
        expect(data.readUInt32BE(20)).toBe(framed ? 1152 : 1024);
      else if (framed) expect(data.toString()).toContain("READ ME");
      expect(
        format === "PNG"
          ? data.subarray(1, 4).toString()
          : data.subarray(0, 4).toString(),
      ).toBe(format === "PNG" ? "PNG" : "<svg");
    }
  }
});
test("blog filters link to sourced posts", async ({ page }) => {
  for (const post of posts) {
    await page.goto("/blog");
    await page.getByRole("button", { name: post.category }).click();
    await expect(page.locator("main h2")).toHaveCount(1);
    await page.getByText(post.title).click();
    await expect(page).toHaveURL(new RegExp(post.path + "$"));
    await expect(
      page.getByRole("link", { name: "Design decision" }),
    ).toHaveAttribute("href", new RegExp(post.lead.evidence + "$"));
  }
});
test("health requires login and then displays marketing chrome", async ({
  page,
}) => {
  await page.route("https://challenges.cloudflare.com/**", (r) =>
    r.fulfill({
      contentType: "application/javascript",
      body: 'window.turnstile={render:(el,o)=>{o.callback("fixture");return "test"},remove:()=>{}}',
    }),
  );
  await page.goto("/health");
  await expect(page).toHaveURL(/login\?next=/);
  await page.getByLabel("Email", { exact: true }).fill("owner@example.test");
  await page.getByLabel("Password", { exact: true }).fill("test-password-only");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page).toHaveURL(/\/health$/);
  await expect(page.locator(".marketing header")).toBeVisible();
  await expect(page.locator(".marketing footer")).toBeVisible();
  await expect(page.getByText("Current controls")).toBeVisible();
});
