import {test,expect,type Page} from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const api="http://127.0.0.1:3199";
async function widget(page:Page) {
  await page.route("https://challenges.cloudflare.com/**",route=>route.fulfill({contentType:"application/javascript",body:'window.turnstile={render:(el,o)=>{o.callback(o.action||"fixture");return "id"},remove:()=>{}}'}));
}
async function landing(page:Page,enabled=true) {
  await widget(page);
  await page.route(api+"/status",r=>r.fulfill({json:{anonymous_shorten_enabled:enabled,link_creation_enabled:true,read_only_mode:false}}));
  const status=page.waitForResponse(api+"/status");
  await page.goto("/");
  await status;
}
async function submit(page:Page) {
  await page.getByLabel("Destination URL",{exact:true}).fill("https://example.org/");
  await page.getByRole("button",{name:"Create quick link"}).click();
}
async function axe(page:Page){
  expect((await new AxeBuilder({page}).withTags(["wcag2a","wcag2aa","wcag21aa"]).analyze()).violations).toEqual([]);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
}
test("off hides the form and challenge",async({page})=>{
  const calls:string[]=[];
  page.on("request",r=>{if(r.url().includes("challenges.cloudflare.com"))calls.push(r.url())});
  await landing(page,false);
  await expect(page.getByLabel("Destination URL")).toHaveCount(0);
  expect(calls).toEqual([]);
});
for(const theme of ["light","dark"]){
 test("quick link copy and axe "+theme,async({page,context})=>{
  await context.grantPermissions(["clipboard-read","clipboard-write"]);
  await page.setViewportSize({width:360,height:900});
  await page.addInitScript(t=>localStorage.setItem("relaymark-theme",t),theme);
  await page.route(api+"/shorten/anonymous",r=>{
    expect(r.request().headers().authorization).toBeUndefined();
    expect(r.request().headers()["x-workspace-id"]).toBeUndefined();
    expect(r.request().postDataJSON()).toEqual({long_url:"https://example.org/",turnstile_token:"anonymous_shorten"});
    return r.fulfill({json:{short_url:api+"/quickCode",short_code:"quickCode",expires_at:"2030-01-08T10:00:00Z"}});
  });
  await landing(page);
  await expect(page.getByLabel("Destination URL")).toBeVisible();
  await axe(page);
  await submit(page);
  await page.getByRole("button",{name:"Copy quick link"}).click();
  await expect(page.getByText("Quick link copied.")).toBeVisible();
  expect(await page.evaluate(()=>navigator.clipboard.readText())).toBe(api+"/quickCode");
  await expect(page.getByRole("link",{name:/Create a free account to keep/})).toHaveAttribute("href","/signup");
  await axe(page);
 });
 test("moderator anonymous badge and axe "+theme,async({page})=>{
  await page.addInitScript(t=>localStorage.setItem("relaymark-theme",t),theme);
  await widget(page);
  await page.route(api+"/me",async r=>{const response=await r.fetch();await r.fulfill({response,json:{...await response.json(),platform_admin:true}})});
  await page.route(api+"/admin/flagged?*",r=>r.fulfill({json:[{short_code:"quickCode",long_url:"https://example.org/",created_via:"anonymous",verdict:"suspicious",score:.5,source:"heuristic",reasons:["public_report"]}]}));
  await page.goto("/login");
  await page.getByLabel("Email",{exact:true}).fill("owner@example.test");
  await page.getByLabel("Password",{exact:true}).fill("test-password-only");
  await page.getByRole("button",{name:"Sign in",exact:true}).click();
  await expect(page).toHaveURL(/dashboard$/);
  await page.goto("/flagged");
  await expect(page.getByText("Anonymous",{exact:true})).toBeVisible();
  await axe(page);
 });
}
for(const [status,message] of [[400,"repeat the security"],[404,"currently disabled"],[422,"not allowed"],[429,"Retry after 17"],[503,"temporarily unavailable"],[0,"Check your connection"]] as const){
 test("quick link failure "+status,async({page})=>{
  await page.route(api+"/shorten/anonymous",r=>status===0?r.abort():r.fulfill({status,headers:{"Retry-After":"17","Access-Control-Expose-Headers":"Retry-After"},json:{detail:"destination_not_allowed"}}));
  await landing(page);
  await submit(page);
  await expect(page.getByRole("status").filter({hasText:message})).toBeVisible();
 });
}
test("sample sends no API or challenge requests",async({page})=>{
 const calls:string[]=[];
 page.on("request",r=>{if(r.url().startsWith(api)||r.url().includes("challenges.cloudflare.com"))calls.push(r.url())});
 await page.goto("/demo/dashboard");
 await page.getByLabel("Destination URL",{exact:true}).fill("https://example.org/");
 await page.getByRole("button",{name:"Try sample"}).click();
 await expect(page.getByText("https://sample.invalid/sample")).toBeVisible();
 expect(calls).toEqual([]);
});
