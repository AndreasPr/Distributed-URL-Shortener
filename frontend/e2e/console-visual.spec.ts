import { expect, test } from "@playwright/test";

const api = "http://127.0.0.1:3199";
test("workspace list supplies the plan without fabricating redirect quota", async ({
  page,
}) => {
  await page.route("https://challenges.cloudflare.com/**", (route) =>
    route.fulfill({
      contentType: "application/javascript",
      body: 'window.turnstile={render:(el,o)=>{o.callback("fixture");return "test"},remove:()=>{}}',
    }),
  );
  await page.route(api + "/workspaces", async (route) => {
    const response = await route.fetch();
    const rows = await response.json();
    await route.fulfill({
      response,
      json: rows.map((row: object) => ({ ...row, plan: "free" })),
    });
  });
  await page.goto("/login");
  await page.getByLabel("Email", { exact: true }).fill("owner@example.test");
  await page.getByLabel("Password", { exact: true }).fill("test-password-only");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
  await expect(page.getByLabel("Workspace", { exact: true })).toContainText(
    /free/i,
  );
  await expect(page.getByText("Monthly Redirects")).toHaveCount(0);

  await expect(
    page.getByRole("heading", { name: /Workspace Dashboard.*FREE/ }),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Browse All Links" }),
  ).toHaveAttribute("href", "/links");
  for (const name of [
    "Active Short Links",
    "Recent Short Links",
    "Redirect Traffic & Agent Attribution",
  ])
    await expect(page.getByRole("heading", { name })).toBeVisible();
  await page.route(api + "/shorten", (route) =>
    route.fulfill({ json: { short_code: "quickFixture" } }),
  );
  const submitted = page.waitForRequest(api + "/shorten");
  await page
    .getByLabel("Quick destination URL")
    .fill("https://example.com/quick");
  await page.getByRole("button", { name: "Quick Shorten" }).click();
  expect((await submitted).postDataJSON().long_url).toBe(
    "https://example.com/quick",
  );
  await expect(page.getByText("Success!", { exact: true })).toBeVisible();
});

test("Links filters, campaign preview and CSV chooser use the existing flows", async ({
  page,
}) => {
  await page.goto("/demo/links");
  await expect(
    page.getByRole("heading", { name: /Short Links Management/ }),
  ).toBeVisible();
  await page
    .getByLabel("Status", { exact: true })
    .selectOption({ label: "All Statuses" });
  await expect(page).toHaveURL(/status=all/);
  await page.getByLabel("Created via", { exact: true }).selectOption("agent");
  await expect(page).toHaveURL(/created_via=agent/);
  await page
    .getByLabel("Created via", { exact: true })
    .selectOption({ label: "All Creators" });
  await expect(page).not.toHaveURL(/created_via/);
  await page.getByRole("button", { name: "UTM Builder" }).click();
  await page.getByLabel("Destination Target URL").fill("https://example.com/");
  await page.getByRole("button", { name: "Random", exact: true }).click();
  await expect(page.getByLabel("Custom Slug")).toHaveValue(/^[a-f0-9]{8}$/);
  await page.getByLabel("UTM source").fill("newsletter");
  await expect(page.getByLabel("Final URL preview")).toHaveValue(
    /utm_source=newsletter/,
  );
  await page.getByRole("button", { name: "Cancel" }).click();
  await page.getByRole("button", { name: "Import CSV" }).click();
  await expect(
    page.getByLabel("Choose UTF-8 CSV (up to 256 KB)"),
  ).toBeAttached();
});
