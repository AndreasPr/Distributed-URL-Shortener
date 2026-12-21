import { expect, test } from "@playwright/test";

const api = "http://127.0.0.1:3199";
test("workspace list supplies the plan without fabricating redirect quota", async ({ page }) => {
  await page.route("https://challenges.cloudflare.com/**", route=>route.fulfill({
    contentType:"application/javascript",
    body:'window.turnstile={render:(el,o)=>{o.callback("fixture");return "test"},remove:()=>{}}',
  }));
  await page.route(api + "/workspaces",async route=>{
    const response = await route.fetch();
    const rows = await response.json();
    await route.fulfill({response,json:rows.map((row:object)=>({...row,plan:"free"}))});
  });
  await page.goto("/login");
  await page.getByLabel("Email",{exact:true}).fill("owner@example.test");
  await page.getByLabel("Password",{exact:true}).fill("test-password-only");
  await page.getByRole("button",{name:"Sign in",exact:true}).click();
  await expect(page).toHaveURL(/dashboard$/);
  await expect(page.getByLabel("Workspace",{exact:true})).toContainText(/free/i);
  await expect(page.getByText("Monthly Redirects")).toHaveCount(0);
});
