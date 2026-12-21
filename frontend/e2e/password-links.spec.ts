import {recordRequestEvidence} from './helpers/request-evidence';
import {test,expect,type Page} from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
recordRequestEvidence();
const origin='http://127.0.0.1:3199', secret='synthetic-password-only';
async function login(page:Page, viewer=false) {
 await page.route('https://challenges.cloudflare.com/**',r=>r.fulfill({contentType:'application/javascript',body:'window.turnstile={render:(el,o)=>{o.callback("fixture");return "id"},remove:()=>{}}'}));
 if(viewer)await page.route(origin+'/me',r=>r.fulfill({json:{user_id:'fixture',workspace_id:'00000000-0000-0000-0000-000000000001',role:'viewer',email_verified:true,platform_admin:false}}));
 await page.goto('/login');await page.getByLabel('Email',{exact:true}).fill('owner@example.test');await page.getByLabel('Password',{exact:true}).fill('test-password-only');await page.getByRole('button',{name:'Sign in',exact:true}).click();await expect(page).toHaveURL(/dashboard$/);
}
for(const [status,code,text] of [[401,'wrong_password','Incorrect password'],[410,'expired','has expired'],[451,'blocked','is blocked'],[451,'review_required','held for admin review'],[404,'missing','is unavailable'],[503,'unlock_unavailable','temporarily unavailable']] as const) {
 test(`unlock explains ${status} ${code}`,async({page})=>{
  const calls:string[]=[];page.on('request',r=>{if(r.url().includes(origin))calls.push(r.url())});
  await page.route(origin+'/unlock/fixture',r=>r.fulfill({status,json:{detail:{code}}}));await page.goto('/unlock/fixture');await page.getByLabel('Link password',{exact:true}).fill(secret);await page.getByRole('button',{name:'Unlock link',exact:true}).click();await expect(page.getByRole('main').getByRole('alert')).toContainText(text);await expect(page.getByLabel('Link password',{exact:true})).toHaveValue('');expect(page.url()).not.toContain(secret);expect(calls.some(url=>/\/(me|workspaces)(?:\?|$)/.test(url))).toBe(false);expect(await page.evaluate(()=>JSON.stringify([localStorage,sessionStorage]))).not.toContain(secret);
 });
}
test('unlock success submits once on Enter, validates destination and sends no credentials',async({page})=>{
 let count=0;await page.route(origin+'/unlock/fixture',async r=>{count++;expect(r.request().postDataJSON()).toEqual({password:secret});expect(r.request().headers().authorization).toBeUndefined();await r.fulfill({json:{redirect_url:'https://example.com/unlocked'}})});await page.route('https://example.com/unlocked',r=>r.fulfill({contentType:'text/html',body:'<h1>Destination fixture</h1>'}));await page.goto('/unlock/fixture');await page.getByLabel('Link password',{exact:true}).fill(secret);await page.getByLabel('Link password',{exact:true}).press('Enter');await expect(page).toHaveURL('https://example.com/unlocked');expect(count).toBe(1);
});
test('429 counts down and network failure is safe',async({page})=>{
 await page.route(origin+'/unlock/fixture',r=>r.fulfill({status:429,headers:{'Retry-After':'2','Access-Control-Expose-Headers':'Retry-After'},json:{detail:{code:'unlock_limited'}}}));await page.goto('/unlock/fixture');await page.getByLabel('Link password',{exact:true}).fill(secret);await page.getByRole('button',{name:'Unlock link',exact:true}).click();await expect(page.getByRole('main').getByRole('status')).toContainText('Retry in');await expect(page.getByRole('button',{name:'Unlock link',exact:true})).toBeDisabled();await expect(page.getByRole('button',{name:'Unlock link',exact:true})).toBeEnabled({timeout:4000});await page.route(origin+'/unlock/fixture',r=>r.abort('failed'));await page.getByLabel('Link password',{exact:true}).fill(secret);await page.getByRole('button',{name:'Unlock link',exact:true}).click();await expect(page.getByRole('main').getByRole('alert')).toContainText('connection');
});
test('invalid destination never navigates',async({page})=>{
 await page.route(origin+'/unlock/fixture',r=>r.fulfill({json:{redirect_url:'javascript:alert(1)'}}));await page.goto('/unlock/fixture');await page.getByLabel('Link password',{exact:true}).fill(secret);await page.getByRole('button',{name:'Unlock link',exact:true}).click();await expect(page.getByRole('main').getByRole('alert')).toContainText('verify the response');await expect(page).toHaveURL(/unlock\/fixture$/);
});
test('create, change and remove password with explicit confirmation',async({page})=>{
 let link={short_code:'protected-one',long_url:'https://example.com',created_at:'2026-01-01T00:00:00Z',expires_at:null,click_count:0,password_protected:false};const patches:unknown[]=[];
 await page.route(origin+'/urls*',r=>r.fulfill({json:[link]}));await page.route(origin+'/urls/protected-one',r=>{const patch=r.request().postDataJSON();patches.push(patch);link={...link,password_protected:patch.password!==null};return r.fulfill({json:link})});await page.route(origin+'/shorten',r=>{expect(r.request().postDataJSON().password).toBe(secret);return r.fulfill({json:{short_code:'created'}})});
 await login(page);await page.getByRole('button',{name:'New Short Link',exact:true}).click();await page.getByRole('button',{name:/Show Advanced Options/}).click();await page.getByText('Password protect this link',{exact:true}).click();await page.getByLabel('Destination Target URL',{exact:true}).fill('https://example.com');await page.getByLabel('Link password (optional)',{exact:true}).fill(secret);await page.getByRole('button',{name:'Create Short Link',exact:true}).click();await expect(page.getByLabel('Link password (optional)',{exact:true})).toHaveValue('');await page.keyboard.press('Escape');
 for(const action of ['set','set','remove']) {
  await page.getByRole('button',{name:'Edit protected-one',exact:true}).click();const dialog=page.getByRole('dialog');await dialog.getByLabel('Password action').selectOption(action);if(action==='set')await dialog.getByLabel('New link password',{exact:true}).fill(secret);await dialog.getByRole('checkbox').check();await dialog.getByRole('button',{name:'Save changes'}).click();await expect(dialog).toHaveCount(0);
 }
 expect(patches.map(p=>(p as {password:unknown}).password)).toEqual([secret,secret,null]);
});
test('viewer has no password controls and demo remains memory only',async({page})=>{
 await login(page,true);await expect(page.getByText('This workspace is read-only for viewers.',{exact:false})).toBeVisible();await expect(page.getByText('Password protect this link',{exact:true})).toHaveCount(0);await expect(page.getByRole('button',{name:/^Edit /})).toHaveCount(0);
 // Finish dashboard startup before counting requests for the demo visit.
 await page.waitForLoadState('networkidle');
 let network=0;page.on('request',r=>{if(r.url().startsWith(origin))network++});await page.goto('/demo/dashboard');await page.waitForLoadState('networkidle');await page.getByRole('button',{name:'New Short Link',exact:true}).click();await page.getByRole('button',{name:/Show Advanced Options/}).click();await expect(page.getByText('Password protection needs a real workspace.')).toBeVisible();await expect(page.getByText('Password protect this link',{exact:true})).toHaveCount(0);expect(network).toBe(0);
});
for(const theme of ['light','dark'])test(`password accessibility and phone layout ${theme}`,async({page})=>{
 await page.addInitScript(theme=>localStorage.setItem('relaymark-theme',theme),theme);await page.setViewportSize({width:320,height:900});const response=await page.goto('/unlock/fixture');expect(response?.headers()['cache-control']).toContain('no-store');expect(response?.headers()['referrer-policy']).toBe('no-referrer');await page.getByLabel('Show password',{exact:true}).click();await expect(page.getByLabel('Link password',{exact:true})).toHaveAttribute('type','text');expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations).toEqual([]);expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 await login(page);await page.getByRole('button',{name:'New Short Link',exact:true}).click();await page.getByRole('button',{name:/Show Advanced Options/}).click();await page.getByText('Password protect this link',{exact:true}).click();expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations).toEqual([]);await page.keyboard.press('Escape');await page.getByRole('button',{name:/^Edit /}).first().click();await page.getByLabel('Password action').selectOption('set');expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations).toEqual([]);await page.keyboard.press('Escape');await expect(page.getByRole('button',{name:/^Edit /}).first()).toBeFocused();
});

test('protected badge and QR note keep encoding the short URL',async({page})=>{
 const link={short_code:'protected-one',long_url:'https://example.com/private-destination',created_at:'2026-01-01T00:00:00Z',expires_at:null,click_count:0,password_protected:true};
 await page.route(origin+'/urls*',r=>r.fulfill({json:[link]}));await login(page);await expect(page.getByText('Password protected',{exact:true})).toBeVisible();await page.getByRole('button',{name:'QR code for protected-one',exact:true}).click();const dialog=page.getByRole('dialog');await expect(dialog).toContainText('Scanners will be asked for the link password.');await expect(dialog.getByRole('img')).toHaveAttribute('aria-label','QR code for '+origin+'/protected-one');await expect(dialog).not.toContainText('private-destination');
});
