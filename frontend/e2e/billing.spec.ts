import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { paid } from "../lib/plan-catalog.json";
import { sampleUsage } from "../lib/entitlements";
const api = "http://127.0.0.1:3199",
  path = "/app/settings/billing";
const enabled = process.env.NEXT_PUBLIC_BILLING_ENABLED === "true";
const free = {
  enabled: true,
  plan: "free",
  effective_plan: "free",
  mode: "test",
  plans: paid,
};
const pro = {
  ...free,
  plan: "pro",
  effective_plan: "pro",
  interval: "month",
  status: "active",
  has_customer: true,
  current_period_end: "2027-01-01T00:00:00Z",
};
const empty = { items: [], has_more: false, next_cursor: null };
async function shot(page: Page, name: string) {
  if (process.env.BILLING_GALLERY) {
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.screenshot({
      path: process.env.BILLING_GALLERY + "/" + name + ".png",
      fullPage: true,
      animations: "disabled",
    });
  }
}
async function setup(page: Page, summary: object = free, role = "owner") {
  const calls: string[] = [];
  await page.route("https://challenges.cloudflare.com/**", (r) =>
    r.fulfill({
      contentType: "application/javascript",
      body: 'window.turnstile={render:(el,o)=>{o.callback("fixture");return "id"},remove:()=>{}}',
    }),
  );
  await page.route(api + "/me", async (r) => {
    const response = await r.fetch();
    await r.fulfill({ response, json: { ...(await response.json()), role } });
  });
  const usage = sampleUsage();
  const offer = paid.find(
    (p) => "effective_plan" in summary && summary.effective_plan === p.id,
  );
  if (offer) {
    usage.plan.id = offer.id;
    for (const meter of usage.meters) {
      if (meter.name === "workspace_links") meter.limit = offer.total;
      if (meter.name === "members") meter.limit = offer.members;
    }
  }
  await page.route(api + "/workspaces/*/usage", (r) =>
    r.fulfill({ json: usage }),
  );
  page.on("request", (r) => {
    if (r.url().startsWith(api) && r.url().includes("/billing/"))
      calls.push(r.method() + " " + r.url().split("/billing/")[1]);
  });
  await page.route(api + "/workspaces/*/billing/**", (r) =>
    r.fulfill({
      json: r.request().url().includes("/invoices") ? empty : summary,
    }),
  );
  await page.goto("/login");
  await page.getByLabel("Email", { exact: true }).fill("owner@example.test");
  await page.getByLabel("Password", { exact: true }).fill("test-password-only");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page).toHaveURL(/dashboard$/);
  return calls;
}
for (const [state, data, text] of [
  ["free", free, "Free Plan"],
  ["active", pro, "Pro Plan"],
  ["trialing", { ...pro, status: "trialing" }, "Trialing"],
  [
    "team",
    { ...pro, plan: "team", effective_plan: "team", interval: "year" },
    "Yearly",
  ],
  [
    "grace",
    { ...pro, status: "past_due", grace_ends_at: "2099-01-04T00:00:00Z" },
    "Grace ends 2099-01-04",
  ],
  ["ended", { ...free, status: "canceled" }, "Canceled"],
  ["ending", { ...pro, cancel_at_period_end: true }, "Subscription will end"],
  [
    "disabled",
    { enabled: false },
    "Billing is not enabled on this deployment.",
  ],
] as const)
  test("subscription " + state, async ({ page }) => {
    const calls = await setup(page, data);
    const item = page.locator('aside.console-sidebar a[href="' + path + '"]');
    await expect(item).toHaveText("Billing & Invoices");
    await item.click();
    await expect(page).toHaveTitle("Billing & Invoices | Relaymark");
    await expect(page.locator('meta[name="robots"]')).toHaveAttribute(
      "content",
      /noindex/,
    );
    expect(await (await page.request.get("/sitemap.xml")).text()).not.toContain(
      path,
    );
    await expect(
      page
        .getByRole("navigation", { name: "Settings sections" })
        .getByText("Billing & Invoices"),
    ).toHaveAttribute("aria-current", "page");
    await expect(page.getByRole("main")).toContainText(text);
    if (data.enabled) {
      await expect(page.getByText(/Test mode: no real charges/)).toBeVisible();
      await expect(page.getByText(/Invoices appear/)).toBeVisible();
    } else expect(calls).toEqual(["GET summary"]);
    await shot(page, state);
  });
for (const role of ["member", "viewer", "admin"])
  test("read access " + role, async ({ page }) => {
    const calls = await setup(page, pro, role);
    await page.goto(path);
    await expect(
      page.getByText(
        role === "admin"
          ? /Only the workspace owner/
          : /managed by workspace owners/,
      ),
    ).toBeVisible();
    await expect(
      page.getByRole("main").getByRole("button", {
        name: /Upgrade|Manage in Stripe|Cancel subscription|Update payment/,
      }),
    ).toHaveCount(0);
    expect(calls).toEqual(role === "admin" ? ["GET summary"] : []);
    await shot(page, role);
  });
test("Sample billing stays local", async ({ page }) => {
  const calls: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/billing/")) calls.push(r.url());
  });
  await page.goto("/demo" + path);
  await expect(
    page.getByRole("heading", { name: /Billing & Invoices.*Sample/ }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Year", exact: true }).click();
  expect(calls).toEqual([]);
  await shot(page, "demo");
});
for (const [button, operation] of [
  ["Upgrade to Pro", "checkout"],
  ["Upgrade to Team", "checkout"],
  ["Manage in Stripe", "portal"],
  ["Update payment method", "portal"],
  ["Change plan", "portal"],
  ["Cancel subscription", "portal"],
])
  test(button, async ({ page }) => {
    await setup(page, operation === "checkout" ? free : pro);
    const url = "https://checkout.stripe.com/mock";
    await page.route(url, (r) => r.fulfill({ body: "mock" }));
    await page.route("**/billing/" + operation, (r) =>
      r.fulfill({ json: { url } }),
    );
    await page.goto(path);
    const yearly = button.endsWith("Team");
    if (yearly)
      await page.getByRole("button", { name: "Year", exact: true }).click();
    const sent = page.waitForRequest("**/billing/" + operation);
    await page.getByRole("button", { name: button, exact: true }).click();
    const req = await sent;
    expect(req.method()).toBe("POST");
    if (operation === "checkout")
      expect(req.postDataJSON()).toEqual({
        plan: yearly ? "team" : "pro",
        interval: yearly ? "year" : "month",
      });
    await expect(page).toHaveURL(url);
  });
test("reject lookalike and insecure URLs", async ({ page }) => {
  await setup(page);
  await page.goto(path);
  for (const url of [
    "https://evilstripe.com/",
    "http://checkout.stripe.com/",
  ]) {
    await page.route("**/billing/checkout", (r) =>
      r.fulfill({ json: { url } }),
    );
    await page.route(url, (r) => r.abort());
    await page.getByRole("button", { name: "Upgrade to Pro" }).click();
    await expect(page.getByText(/Navigation blocked/)).toBeVisible();
    await expect(page).toHaveURL(path);
  }
});
test("invoice errors, retry and cursor", async ({ page }) => {
  await setup(page, pro);
  let first = true;
  await page.route("**/billing/invoices?*", (r) => {
    if (first) {
      first = false;
      return r.fulfill({
        status: 503,
        json: { detail: { code: "billing_unavailable" } },
      });
    }
    const next = r.request().url().includes("starting_after=in_A");
    return r.fulfill({
      json: {
        items: [
          {
            id: next ? "in_B" : "in_A",
            number: next ? "Second" : "First",
            created: 1800000000,
            status: "paid",
            currency: "usd",
            amount_due: 900,
            hosted_invoice_url: "https://invoice.stripe.com/view",
            invoice_pdf: "https://pay.stripe.com/pdf",
          },
        ],
        has_more: !next,
        next_cursor: next ? null : "in_A",
      },
    });
  });
  await page.goto(path);
  await expect(page.getByText(/temporarily unavailable/)).toBeVisible();
  await shot(page, "invoice-error");
  await page.getByText("Retry invoices").click();
  await page.getByText("Load more").click();
  for (const name of ["First", "Second"])
    await expect(page.getByRole("cell", { name })).toBeVisible();
  for (const name of ["View invoice", "Download PDF"]) {
    const link = page.getByRole("link", { name }).first();
    await expect(link).toHaveAttribute("target", "_blank");
    await expect(link).toHaveAttribute("rel", "noopener noreferrer");
  }
  await expect(page.getByText("Load more")).toHaveCount(0);
  await shot(page, "invoices");
});
for (const state of ["success", "timeout", "cancel"])
  test("checkout return " + state, async ({ page }) => {
    const calls = await setup(page);
    if (state === "success")
      await page.route("**/billing/summary", (r) => r.fulfill({ json: pro }));
    if (state === "timeout") await page.clock.install();
    await page.goto(
      path + "?keep=1&checkout=" + (state === "cancel" ? "cancel" : "success"),
    );
    await expect(
      page.getByText(
        state === "cancel" ? /Returned from Stripe/ : /Checking your payment/,
      ),
    ).toBeVisible();
    await expect(page).toHaveURL(path + "?keep=1");
    await shot(page, state);
    if (state === "success")
      await expect(page.getByText("Your plan is now active")).toBeVisible();
    if (state === "timeout") {
      await page.clock.fastForward(31000);
      await expect(
        page.getByText(/Your payment is being processed/),
      ).toBeVisible();
      await shot(page, "pending");
    }
    expect(calls.filter((c) => c === "POST sync")).toHaveLength(
      state === "cancel" ? 0 : 1,
    );
  });
test("stable errors", async ({ page }) => {
  await setup(page);
  await page.goto(path);
  for (const [code, text] of Object.entries({
    billing_not_enabled: "Billing is not enabled",
    billing_already_subscribed: "Already subscribed",
    billing_no_customer: "No billing account",
    billing_unavailable: "temporarily unavailable",
    billing_misconfigured: "setup is incomplete",
    billing_request_failed: "request failed",
    limited: "Too many billing requests",
  })) {
    await page.route("**/billing/checkout", (r) =>
      r.fulfill({
        status: code === "limited" ? 429 : 409,
        json: { detail: { code } },
      }),
    );
    await page.getByText("Upgrade to Pro").click();
    await expect(
      page.getByRole("alert").filter({ hasText: text }),
    ).toBeVisible();
    await shot(page, code);
  }
});
for (const theme of ["light", "dark"])
  test("keyboard, contrast and mobile " + theme, async ({ page }) => {
    await page.addInitScript(
      (t) => localStorage.setItem("relaymark-theme", t),
      theme,
    );
    await setup(page, pro);
    await page.goto(path);
    const manage = page.getByRole("button", { name: "Manage in Stripe" });
    await manage.focus();
    for (const name of [
      "Update payment method",
      "Cancel subscription",
      "Month",
      "Year",
      "Change plan",
    ]) {
      await page.keyboard.press("Tab");
      await expect(
        page.getByRole("button", { name, exact: true }),
      ).toBeFocused();
    }
    for (const width of [1440, 390, 320]) {
      await page.setViewportSize({ width, height: width === 1440 ? 900 : 844 });
      await expect
        .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
        .toBeLessThanOrEqual(width);
      await shot(page, theme + width);
    }
    expect(
      (
        await new AxeBuilder({ page })
          .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
          .analyze()
      ).violations,
    ).toEqual([]);
  });
test("pricing build flag and FAQ", async ({ page }) => {
  await page.goto("/pricing");
  const card = page.locator('[data-plan="Pro"]:visible').first();
  await expect(card).toContainText(
    enabled ? "USD 9.00" : "Price to be announced",
  );
  await expect(
    page.getByRole("button", { name: "Can I upgrade today?" }),
  ).toHaveAttribute("aria-expanded", "true");
  await expect(
    page.getByText(
      enabled ? /Stripe handles payment details/ : /There is no checkout/,
    ),
  ).toBeVisible();
  if (!enabled)
    await expect(
      page.getByText(
        "Free is available today. Paid plans are still being planned.",
      ),
    ).toBeVisible();
  if (enabled) {
    await expect(
      page.getByText(/monthly and yearly billing per workspace/),
    ).toBeVisible();
    await page.getByRole("switch", { name: "Annual billing" }).click();
    await expect(card).toContainText("USD 90.00");
    await expect(card.getByRole("link")).toHaveAttribute(
      "href",
      "/signup?next=" + encodeURIComponent(path + "?plan=pro&interval=year"),
    );
    await setup(page);
    await page.goto("/pricing");
    await card.getByRole("link", { name: /Choose Pro/ }).click();
    await expect(page.getByText("Selected")).toBeVisible();
    await page.goto("/settings#usage");
    await expect(
      page.getByRole("link", { name: "Upgrade", exact: true }),
    ).toHaveAttribute("href", path);
    await page.route(api + "/me", async (r) => {
      const response = await r.fetch();
      await r.fulfill({
        response,
        json: { ...(await response.json()), role: "member" },
      });
    });
    const loaded = page.waitForResponse(api + "/me");
    await page.goto("/pricing");
    await loaded;
    await expect(card.getByRole("link")).toHaveAttribute("href", "/contact");
  }
});
for (const role of ["owner", "admin"])
  test("limit prompt " + role, async ({ page }) => {
    await setup(page, free, role);
    await page.route(api + "/shorten", (r) =>
      r.fulfill({
        status: 402,
        json: {
          detail: { code: "plan_limit_reached", limit: "workspace_links" },
        },
      }),
    );
    await page
      .getByRole("button", { name: "New Short Link", exact: true })
      .click();
    await page
      .getByLabel("Destination Target URL", { exact: true })
      .fill("https://example.com");
    await page
      .getByRole("button", { name: "Create Short Link", exact: true })
      .click();
    await expect(page.getByText(/Plan limit reached/)).toBeVisible();
    if (enabled)
      await expect(
        page.getByText(
          role === "owner"
            ? "Upgrade plan"
            : "Ask the workspace owner to upgrade.",
        ),
      ).toBeVisible();
    else await expect(page.getByText("Upgrade plan")).toHaveCount(0);
  });

test("checkout pause preserves management and invoice access", async ({page}) => {
  const calls = await setup(page, {...free, checkout_paused:true, has_customer:true});
  await page.goto(path);
  await expect(page.getByText("New subscriptions are temporarily unavailable")).toBeVisible();
  for (const name of ["Upgrade to Pro","Upgrade to Team"])
    await expect(page.getByRole("button",{name})).toBeDisabled();
  await expect(page.getByRole("button",{name:"Manage in Stripe"})).toBeEnabled();
  await expect.poll(() => calls.some(call => call.startsWith("GET invoices"))).toBe(true);
  expect(calls).not.toContain("POST checkout");
});
