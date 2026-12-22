import {test,expect,type Page} from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
const api='http://127.0.0.1:3199';
async function login(page:Page){await page.route('https://challenges.cloudflare.com/**',r=>r.fulfill({contentType:'application/javascript',body:'window.turnstile={render:(el,o)=>{o.callback("fixture");return "id"},remove:()=>{}}'}));await page.goto('/login');await page.getByLabel('Email',{exact:true}).fill('owner@example.test');await page.getByLabel('Password',{exact:true}).fill('test-password-only');await page.getByRole('button',{name:'Sign in',exact:true}).click();await expect(page).toHaveURL(/dashboard$/)}
for(const signedIn of [false,true])test(`public bio makes only same-origin browser requests signedIn=${signedIn}`,async({page,context})=>{
 if(signedIn){await login(page);await page.close();page=await context.newPage()}
 const seen:string[]=[];page.on('request',r=>seen.push(r.url()));
 const result=await page.goto('/bio/fixture-bio');await expect(page.getByRole('heading',{name:'Fixture creator'})).toBeVisible();
 expect(result?.headers()['x-robots-tag']).toBe('noindex, nofollow, noarchive');expect(result?.headers()['cache-control']).toContain('no-store');expect(result?.headers()['referrer-policy']).toBe('no-referrer');expect(result?.headers()['content-security-policy']).toContain("'nonce-");
 await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content',/noindex/);
 expect(seen.every(url=>new URL(url).origin==='http://127.0.0.1:3100')).toBe(true);
 expect(seen.some(url=>/\/(me|status|auth\/v1)(?:[/?]|$)/.test(url))).toBe(false);
 await expect(page.getByRole('link',{name:'Example',exact:true})).toHaveAttribute('href','/s/bio-code');
 await expect(page.getByRole('link',{name:'Report Example'})).toHaveAttribute('href','/report/bio-code');
 await expect(page.getByRole('link',{name:'Report this page'})).toHaveAttribute('href','/abuse');
});
test('unknown bio is a real noindex 404 and near-miss routes do not get bio headers',async({page,request})=>{
 const missing=await page.goto('/bio/missing');expect(missing?.status()).toBe(404);await expect(page.getByRole('heading',{name:'Page not found'})).toBeVisible();expect(missing?.headers()['x-robots-tag']).toContain('noindex');expect(missing?.headers()['content-security-policy']).toContain("'nonce-");
 for(const path of ['/biography','/bio-anything','/app/bio']){const response=await request.get(path,{maxRedirects:0});expect(response.headers()['x-robots-tag']).toBeUndefined()}
});
for(const theme of ['light','dark'])test(`public bio phone and axe ${theme}`,async({page})=>{
 await page.addInitScript(theme=>localStorage.setItem('relaymark-theme',theme),theme);await page.setViewportSize({width:360,height:900});await page.goto('/bio/fixture-bio');await expect(page.getByRole('heading',{name:'Fixture creator'})).toBeVisible();expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations).toEqual([]);expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
});
test('editor saves publishes reorders unpublishes and deletes; preview is plain text',async({page})=>{
 let data:Record<string,unknown>|null=null;let status=200;
 await page.route(api+'/workspaces/*/bio',async r=>{if(status!==200)return r.fulfill({status,json:{detail:{code:'plan_limit_reached',limit:'bio_links'}}});if(r.request().method()==='PUT'){const body=r.request().postDataJSON();data=body.delete?null:{...body,disabled:false,views:[],links:body.links.map((l:{title:string;short_code?:string;active:boolean},i:number)=>({...l,short_code:l.short_code||`code-${i}`,status:'active',clicks:0}))}}await r.fulfill({json:{page:data}})});
 await login(page);await page.goto('/app/bio');await page.getByLabel('Handle',{exact:true}).fill('my-page');await page.getByLabel('Display name',{exact:true}).fill('<script>Hello</script>');
 for(const title of ['First','Second','Temporary']){
   await page.getByLabel('Button title').fill(title);
   await page.getByLabel('Target URL').fill('https://example.com/'+title);
   await page.getByRole('button',{name:'Add link',exact:true}).click();
 }
 await page.getByRole('button',{name:'Remove link 3'}).click();
 await expect(page.getByText('Profile Buttons (2)')).toBeVisible();
 await page.getByRole('button',{name:'Move link 2 up'}).focus();await page.keyboard.press('Enter');
 await page.getByRole('button',{name:'Edit link 1'}).click();
 await expect(page.getByLabel('Title 1',{exact:true})).toHaveValue('Second');
 await page.getByLabel('Title 1',{exact:true}).fill('Updated');
 await page.getByRole('button',{name:'Save',exact:true}).click();await expect(page.getByRole('main').getByRole('status')).toContainText('Page saved');await expect(page.getByText('Updated',{exact:true}).first()).toBeVisible();
 for(const action of ['Publish','Unpublish','Delete page']){await page.getByRole('button',{name:action,exact:true}).click();const dialog=page.getByRole('dialog');expect((await new AxeBuilder({page}).include('[role="dialog"]').withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations).toEqual([]);await dialog.getByRole('button',{name:'Confirm',exact:true}).click();await expect(dialog).toHaveCount(0)}
 expect(data).toBeNull();status=402;await page.getByLabel('Handle',{exact:true}).fill('retry-page');await page.getByLabel('Display name',{exact:true}).fill('Retry');await page.getByRole('button',{name:'Save',exact:true}).click();await expect(page.getByRole('main').getByRole('alert')).toContainText('Plan limit reached');
});
for(const role of ['viewer','member'])test(`bio editor read-only ${role}`,async({page})=>{
 await page.route(api+'/me',async r=>{const response=await r.fetch();await r.fulfill({response,json:{...await response.json(),role}})});await page.route(api+'/workspaces/*/bio',r=>r.fulfill({json:{page:null}}));await login(page);await page.goto('/app/bio');
 // Read-only copy is visible even before identity resolves. Wait for the loaded
 // editor so this assertion tests the actual role, not the loading state.
 await expect(page.getByLabel('Handle',{exact:true})).toBeVisible();
 await expect(page.getByText('This page is read-only.',{exact:false})).toBeVisible();await expect(page.getByRole('button',{name:'Save',exact:true})).toHaveCount(0);
 await page.unrouteAll({behavior:'wait'});
});
test('demo editor is local and owner editor retains the service banner',async({page})=>{
 const seen:string[]=[];page.on('request',r=>{if(r.url().startsWith(api))seen.push(r.url())});await page.goto('/demo/app/bio');await expect(page.getByText('Sample — changes stay in memory', {exact:false})).toBeVisible();await page.getByLabel('Display name',{exact:true}).fill('Local edit');await page.getByRole('button',{name:'Save',exact:true}).click();await expect(page.getByRole('main').getByRole('status')).toContainText('Page saved');await expect(page.getByLabel('Display name',{exact:true})).toHaveValue('Local edit');expect(seen).toEqual([]);
 await page.route(api+'/status',r=>r.fulfill({json:{signups_enabled:true,link_creation_enabled:false,llm_enabled:true,read_only_mode:false}}));await page.route(api+'/workspaces/*/bio',r=>r.fulfill({json:{page:null}}));await login(page);await page.goto('/app/bio');await expect(page.getByText('Link creation is temporarily disabled.',{exact:true})).toBeVisible();
});
for(const theme of ['light','dark'])test(`editor and all confirmations axe ${theme}`,async({page})=>{
 await page.addInitScript(t=>localStorage.setItem('relaymark-theme',t),theme);
 await page.route(api+'/workspaces/*/bio',r=>r.fulfill({json:{page:{handle:'fixture-editor',display_name:'Editor',bio:'Plain text',theme:'clean-travertine',published:false,disabled:false,views:[],links:[]}}}));
 await login(page);await page.goto('/app/bio');await expect(page.getByLabel('Handle',{exact:true})).toHaveValue('fixture-editor');await page.setViewportSize({width:360,height:900});
 expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations).toEqual([]);expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 for(const label of ['Publish','Delete page']){await page.getByRole('button',{name:label,exact:true}).click();expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations).toEqual([]);await page.getByRole('dialog').getByRole('button',{name:'Cancel',exact:true}).click()}
});
test('existing warning page retains its normal session behavior',async({page,context})=>{
 await login(page);await page.close();page=await context.newPage();const seen:string[]=[];page.on('request',r=>seen.push(r.url()));await page.goto('/warn/fixture');await expect.poll(()=>seen.some(url=>url.startsWith(api+'/auth/v1/user'))).toBe(true);await expect.poll(()=>seen.some(url=>url===api+'/status')).toBe(true);
});

for(const theme of ['light','dark']) test(`profile studio at 320px in ${theme}`,async({page})=>{
 await page.addInitScript(value=>localStorage.setItem('relaymark-theme',value),theme);
 await page.setViewportSize({width:320,height:844});
 await page.goto('/demo/app/bio');
 await page.getByRole('button',{name:'forest-emerald'}).click();
 await expect(page.getByRole('button',{name:'forest-emerald'})).toHaveAttribute('aria-pressed','true');
 await page.getByRole('button',{name:'Add link',exact:true}).click();
 expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
 expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations).toEqual([]);
});
