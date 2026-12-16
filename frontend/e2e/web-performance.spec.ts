import { test, expect } from "@playwright/test";

const profile = process.env.MEASURE_WEB === "1";
const routes = profile
  ? ["/", "/pricing", "/docs", "/blog", "/dashboard"]
  : ["/"];
for (const path of routes)
  test("mobile startup " + path, async ({ page, context }) => {
    test.setTimeout(90000);
    if (path === "/dashboard") {
      await page.route("https://challenges.cloudflare.com/**", (r) =>
        r.fulfill({
          contentType: "application/javascript",
          body: 'window.turnstile={render:(el,o)=>{o.callback("fixture");return "test"},remove:()=>{}}',
        }),
      );
      await page.goto("/login");
      await page
        .getByLabel("Email", { exact: true })
        .fill("owner@example.test");
      await page
        .getByLabel("Password", { exact: true })
        .fill("test-password-only");
      await page.getByRole("button", { name: "Sign in", exact: true }).click();
      await page.waitForURL(/dashboard$/);
    }
    await page.setViewportSize({ width: 390, height: 844 });
    const cdp = await context.newCDPSession(page);
    await cdp.send("Network.enable");
    await cdp.send("Network.setCacheDisabled", { cacheDisabled: true });
    await cdp.send("Network.emulateNetworkConditions", {
      offline: false,
      latency: 100,
      downloadThroughput: 200000,
      uploadThroughput: 93750,
    });
    await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
    const types = new Map<string, string>(),
      bytes: Record<string, number> = { Script: 0, Stylesheet: 0, Image: 0 };
    cdp.on("Network.responseReceived", (e) => types.set(e.requestId, e.type));
    cdp.on("Network.loadingFinished", (e) => {
      const type = types.get(e.requestId);
      if (type && type in bytes) bytes[type] += e.encodedDataLength;
    });
    await page.addInitScript(() => {
      for (const type of [
        "largest-contentful-paint",
        "layout-shift",
        "longtask",
      ]) {
        const entries: PerformanceEntry[] = [];
        Object.assign(window, { [type]: entries });
        new PerformanceObserver((list) =>
          entries.push(...list.getEntries()),
        ).observe({ type, buffered: true });
      }
    });
    await page.goto(path, { waitUntil: "networkidle" });
    expect(new URL(page.url()).pathname).toBe(path);
    await page.evaluate(() => document.fonts.ready);
    const vitals = await page.evaluate(() => {
      const data = window as unknown as Record<
        string,
        (PerformanceEntry & {
          element?: Element;
          value: number;
          hadRecentInput: boolean;
        })[]
      >;
      const lcp = data["largest-contentful-paint"].at(-1);
      let cls = 0,
        start = -Infinity,
        last = 0,
        sum = 0;
      for (const e of data["layout-shift"]) {
        if (e.hadRecentInput) continue;
        if (e.startTime - last >= 1000 || e.startTime - start >= 5000) {
          sum = 0;
          start = e.startTime;
        }
        last = e.startTime;
        sum += e.value;
        cls = Math.max(cls, sum);
      }
      const fcp =
        performance.getEntriesByName("first-contentful-paint")[0]?.startTime ??
        0;
      const tbt = data.longtask
        .filter((e) => e.startTime >= fcp)
        .reduce((n, e) => n + Math.max(0, e.duration - 50), 0);
      return {
        element: lcp?.element?.tagName,
        lcp: Math.round(lcp?.startTime ?? 0),
        cls,
        tbt: Math.round(tbt),
      };
    });
    console.log(
      "PROFILE",
      JSON.stringify({ path, ...vitals, ...bytes, requests: types.size }),
    );
    if (path === "/") {
      expect(vitals.cls).toBeLessThan(0.05);
      expect(bytes.Script).toBeGreaterThan(0);
      expect(bytes.Script).toBeLessThan(300000);
    }
  });
