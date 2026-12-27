import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test("public warning explains the host and rechecks a block on Continue", async ({ page }) => {
  await page.route("**/warnings/test-code", route => route.fulfill({ json: { host: "example.com", reasons: ["public_report"] } }));
  await page.route("**/warnings/test-code/continue", route => route.fulfill({ status: 451, json: { detail: "Link blocked" } }));
  await page.goto("/warn/test-code");
  await expect(page.getByText("example.com", { exact: true })).toBeVisible();
  await expect(page.getByText("Someone reported this link for review.")).toBeVisible();
  await page.getByRole("button", { name: "Continue", exact: true }).click();
  await expect(page.getByRole("alert").filter({ hasText: "This link is blocked" })).toContainText("blocked");
  await expect(page).toHaveURL(/\/warn\/test-code$/);
});

test("public report sends CAPTCHA and category without authentication", async ({ page }) => {
  await page.route("https://challenges.cloudflare.com/**", route => route.fulfill({ contentType: "application/javascript", body: 'window.turnstile={render:(el,o)=>{o.callback("fixture-captcha");return "fixture"},remove:()=>{}}' }));
  let received = false;
  await page.route("**/reports", async route => {
    expect(route.request().headers().authorization).toBeUndefined();
    expect(route.request().postDataJSON()).toEqual({ short_code: "test-code", category: "phishing", captcha_token: "fixture-captcha" });
    received = true;
    await route.fulfill({ status: 202, json: { status: "received" } });
  });
  await page.goto("/report/test-code");
  await page.getByRole("button", { name: "Submit report" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Report received" })).toBeVisible();
  expect(received).toBe(true);
});

for (const path of ["/terms", "/privacy", "/abuse"]) {
  test(`public policy and accessibility: ${path}`, async ({ page }) => {
    await page.goto(path);
    await expect(page).toHaveURL(new RegExp(`${path}$`));
    await expect(page.getByText(/Template, not legal advice/).first()).toBeVisible();
    expect((await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).analyze()).violations).toEqual([]);
  });
}

const origin='http://127.0.0.1:3199';
async function captcha(page:import('@playwright/test').Page) {
 await page.route('https://challenges.cloudflare.com/**',route=>route.fulfill({contentType:'application/javascript',body:'window.captchaCalls=0;window.turnstile={render:(el,o)=>{window.captchaCalls++;o.callback("fixture-"+window.captchaCalls);return "test"},remove:()=>{}}'}));
}
async function login(page:import('@playwright/test').Page) {
 await captcha(page);await page.goto('/login');await page.getByLabel('Email',{exact:true}).fill('owner@example.test');await page.getByLabel('Password',{exact:true}).fill('test-password-only');await page.getByRole('button',{name:'Sign in',exact:true}).click();await expect(page).toHaveURL(/dashboard$/);
}
const flagged=(i:number)=>({short_code:`review${i}`,long_url:'https://example.com/plain-text',verdict:i%2?'suspicious':'malicious',score:0.8,source:'heuristic',model:'fixture-model',reasons:['public_report']});
async function admin(page:import('@playwright/test').Page,allowed=true) {
 await page.route(`${origin}/me`,async route=>{const response=await route.fetch();await route.fulfill({response,json:{...await response.json(),platform_admin:allowed}})});
}
test('review confirms both decisions, keeps other rows enabled, and steps back from an empty page',async({page})=>{
 await admin(page);let tail=true;const decisions:string[]=[];
 let release!:()=>void;const held=new Promise<void>(resolve=>release=resolve);
 await page.route(`${origin}/admin/flagged?*`,route=>route.fulfill({json:new URL(route.request().url()).searchParams.get('offset')==='50'?(tail?[flagged(50)]:[]):Array.from({length:50},(_,i)=>flagged(i))}));
 await page.route(`${origin}/admin/flagged/*/review`,async route=>{const body=route.request().postDataJSON();decisions.push(body.decision);if(route.request().url().includes('review0/'))await held;else tail=false;await route.fulfill({status:204});});
 await login(page);await page.goto('/flagged');await page.getByRole('button',{name:'Allow',exact:true}).first().click();await expect(page.getByRole('dialog')).toContainText('review0');await page.getByRole('button',{name:'Cancel',exact:true}).click();expect(decisions).toEqual([]);
 await page.getByRole('button',{name:'Allow',exact:true}).first().click();await page.getByRole('button',{name:'Confirm allow'}).click();await expect(page.getByRole('button',{name:'Allow',exact:true}).first()).toBeDisabled();await expect(page.getByRole('button',{name:'Allow',exact:true}).nth(1)).toBeEnabled();release();await expect(page.getByRole('button',{name:'Allow',exact:true}).first()).toBeEnabled();
 await page.getByRole('button',{name:'Next',exact:true}).click();await expect(page.getByText('Page 2',{exact:true})).toBeVisible();await expect(page.getByRole('button',{name:'Next',exact:true})).toBeDisabled();
 await page.getByRole('button',{name:'Block',exact:true}).click();await expect(page.getByRole('dialog')).toContainText('HTTP 451');await page.getByRole('button',{name:'Confirm block'}).click();await expect(page.getByText('Page 1',{exact:true})).toBeVisible();expect(decisions).toEqual(['allow','block']);await expect(page.locator('a[href="https://example.com/plain-text"]')).toHaveCount(0);
 await page.unrouteAll({behavior:'wait'});
});
for(const deniedBy of ['identity','server']) test(`review denial from ${deniedBy}`,async({page})=>{
 let requests=0;await admin(page,deniedBy==='server');await page.route(`${origin}/admin/flagged?*`,route=>{requests++;return route.fulfill({status:403,json:{detail:'Forbidden'}})});
 await login(page);await page.goto('/flagged');await expect(page.getByText('This page is for platform administrators',{exact:true})).toBeVisible();expect(requests).toBe(deniedBy==='server'?1:0);await expect(page.getByRole('button',{name:'Allow',exact:true})).toHaveCount(0);
});
for(const status of [202,404,429]) test(`report ${status} resets CAPTCHA after an attempt`,async({page})=>{
 await captcha(page);const tokens:string[]=[];await page.route('**/reports',route=>{tokens.push(route.request().postDataJSON().captcha_token);return route.fulfill({status,headers:{'Retry-After':'17','Access-Control-Expose-Headers':'Retry-After'},json:{status:'received',detail:'private-upstream-detail'}})});
 await page.goto('/report/test-code');await page.getByRole('button',{name:'Submit report'}).click();await expect(page.locator('main [role="status"]')).toContainText(status===202?'Report received':status===429?'Retry after 17':'unavailable');
 await page.getByRole('button',{name:'Submit report'}).click();expect(tokens).toHaveLength(2);expect(tokens[0]).not.toBe(tokens[1]);await expect(page.locator('main')).not.toContainText('private-upstream-detail');
});
for(const status of [410,451,404,500]) test(`warning Continue safely explains ${status}`,async({page})=>{
 await page.route('**/warnings/test-code',route=>route.fulfill({json:{host:'example.com',reasons:['unknown_reason']}}));await page.route('**/warnings/test-code/continue',route=>route.fulfill({status,json:{detail:'private-upstream-detail'}}));
 await page.goto('/warn/test-code');await expect(page.getByText('Automated checks could not establish confidence in this destination.')).toBeVisible();await page.getByRole('button',{name:'Continue',exact:true}).click();await expect(page.locator('main [role="alert"]')).toContainText(status===410?'expired':status===451?'blocked':'unavailable');await expect(page.locator('main')).not.toContainText('private-upstream-detail');
});
test('warning Continue follows only a validated destination after explicit action',async({page})=>{
 await page.route('**/warnings/test-code',route=>route.fulfill({json:{host:'example.com',reasons:['public_report']}}));await page.route('**/warnings/test-code/continue',route=>route.fulfill({json:{redirect_url:'https://example.com/after-confirm'}}));await page.route('https://example.com/after-confirm',route=>route.fulfill({contentType:'text/html',body:'<h1>Destination fixture</h1>'}));
 await page.goto('/warn/test-code');await expect(page).toHaveURL(/warn\/test-code$/);await expect(page.locator('main')).not.toContainText('after-confirm');await page.getByRole('button',{name:'Continue',exact:true}).click();await expect(page).toHaveURL('https://example.com/after-confirm');
});
test('404 skips authenticated requests and clears its marker before dashboard identity loads',async({page})=>{
 await login(page);await expect(page.getByLabel('Workspace',{exact:true})).toBeEnabled();const calls:string[]=[];page.on('request',request=>{if([`${origin}/me`,`${origin}/workspaces`].includes(request.url()))calls.push(request.url())});
 const response=await page.goto('/this-page-does-not-exist');expect(response?.status()).toBe(404);await expect(page.getByRole('heading',{name:'Page not found'})).toBeVisible();await page.waitForTimeout(300);expect(calls).toEqual([]);
 await page.getByRole('link',{name:'Dashboard',exact:true}).click();await expect(page.getByLabel('Workspace',{exact:true})).toBeEnabled();await expect.poll(()=>calls.includes(`${origin}/me`)&&calls.includes(`${origin}/workspaces`)).toBe(true);await expect(page.locator('[data-relaymark-not-found]')).toHaveCount(0);
});
test('anonymous unknown route is a real 404; protected dashboard still redirects to login',async({page})=>{
 const calls:string[]=[];page.on('request',request=>{if([`${origin}/me`,`${origin}/workspaces`].includes(request.url()))calls.push(request.url())});const response=await page.goto('/missing-public-page');expect(response?.status()).toBe(404);await expect(page.getByRole('heading',{name:'Page not found'})).toBeVisible();await page.waitForTimeout(300);expect(calls).toEqual([]);await page.getByRole('link',{name:'Dashboard',exact:true}).click();await expect(page).toHaveURL(/login\?next=/);
});
for(const theme of ['light','dark']) for(const width of [1280,360]) test(`trust and system axe ${theme} ${width}`,async({page})=>{
 test.setTimeout(120000);await page.setViewportSize({width,height:900});await page.addInitScript(value=>localStorage.setItem('relaymark-theme',value),theme);await admin(page);await login(page);
 await page.route(`${origin}/admin/flagged?*`,route=>route.fulfill({json:[flagged(1)]}));await page.route('**/warnings/test-code',route=>route.fulfill({json:{host:'very-long-host.example.com',reasons:['public_report']}}));
 for(const route of ['/flagged','/report/test-code','/warn/test-code','/terms','/privacy','/abuse','/missing-public-page']) {
  await page.goto(route);await expect(page.locator(route==='/flagged'?'main[data-design="v2"]':'[data-public-page][data-design="v2"] main#public-content')).toBeVisible();if(route==='/flagged')await expect(page.getByRole('button',{name:'Allow',exact:true})).toBeVisible();if(route.startsWith('/warn'))await expect(page.getByRole('button',{name:'Continue',exact:true})).toBeVisible();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),route).toBe(true);expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations,route).toEqual([]);
 }
});
test('known protected pages retain signed-out redirects and never emit the 404 marker',async({page})=>{
 for(const route of ['/dashboard','/links/test-code','/analytics','/settings','/app/settings/members','/app/settings/audit','/flagged']) {
  await page.goto(route);await expect(page).toHaveURL(/\/login(?:\?|$)/);await expect(page.locator('[data-relaymark-not-found]')).toHaveCount(0);
 }
});

test("billing disclosures distinguish hosted payment details from workspace records", async ({ page }) => {
  await page.goto("/privacy");
  await expect(page.getByText(/Stripe, Inc. processes payments/)).toContainText("never receives or stores card numbers or bank details");
  await page.goto("/subprocessors");
  await expect(page.getByText(/Stripe, Inc. processes payments/)).toContainText("workspace owner’s verified email");
  await page.goto("/terms");
  await expect(page.getByText(/When billing is enabled/)).toContainText("Stripe-hosted checkout");
});
