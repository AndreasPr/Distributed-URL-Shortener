import {test,expect,type Page} from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import fs from 'node:fs/promises';
const origin='http://127.0.0.1:3199';
// Isolate QR activity from Next Link viewport prefetches; production is unchanged.
async function noViewportPrefetch(page:Page) {
 await page.addInitScript(() => { window.IntersectionObserver = class {
  readonly root = null; readonly rootMargin = '0px'; readonly scrollMargin = '0px'; readonly thresholds = [0];
  observe() {} unobserve() {} disconnect() {} takeRecords(): IntersectionObserverEntry[] { return []; }
 } as typeof IntersectionObserver; });
}

async function login(page:Page) {
 await page.route('https://challenges.cloudflare.com/**',route=>route.fulfill({contentType:'application/javascript',body:'window.turnstile={render:(el,o)=>{o.callback("fixture");return "test"},remove:()=>{}}'}));
 await page.route(`${origin}/me`,async route=>{const response=await route.fetch();await route.fulfill({response,json:{...await response.json(),role:'viewer'}})});
 await page.route(`${origin}/urls`,route=>route.fulfill({json:[{short_code:'one',long_url:'https://example.com/private-destination',created_at:'2030-01-01T00:00:00Z',click_count:0,expires_at:null}]}));
 await page.route(`${origin}/urls/one`,route=>route.fulfill({json:{short_code:'one',long_url:'https://example.com/private-destination',created_at:'2030-01-01T00:00:00Z',click_count:0,expires_at:null}}));
 await page.route(`${origin}/urls/one/status`,route=>route.fulfill({json:{short_code:'one',status:'active',verdict:'clean',expires_at:null}}));
 await page.route(`${origin}/analytics/one`,route=>route.fulfill({json:{short_code:'one',total_clicks:0,timestamps:[]}}));
 await page.goto('/login');await page.getByLabel('Email',{exact:true}).fill('owner@example.test');await page.getByLabel('Password',{exact:true}).fill('test-password-only');await page.getByRole('button',{name:'Sign in',exact:true}).click();await expect(page).toHaveURL(/dashboard$/);await expect(page.getByLabel('Workspace',{exact:true})).toBeEnabled();await expect(page.getByRole('button',{name:'QR code for one',exact:true})).toBeVisible();
}
test('viewer opens table and detail QR; exports are local, named, nonempty and contrast guarded',async({page})=>{
 await noViewportPrefetch(page);await login(page);await page.waitForLoadState('networkidle');
 const requests:string[]=[];page.on('request',r=>requests.push(r.url()));
 const trigger=page.getByRole('button',{name:'QR code for one',exact:true});await trigger.click();
 const dialog=page.getByRole('dialog');await expect(dialog.getByRole('img')).toHaveAttribute('aria-label',`QR code for ${origin}/one`);
 await dialog.getByLabel('Foreground',{exact:true}).fill('#ffffff');await expect(dialog.getByRole('alert')).toContainText('4:1');await expect(dialog.getByRole('button',{name:'Download SVG'})).toBeDisabled();await expect(dialog.getByRole('button',{name:'Download PNG'})).toBeDisabled();
 await dialog.getByRole('button',{name:'Reset colors'}).click();await expect(dialog.getByRole('button',{name:'Download SVG'})).toBeEnabled();
 await dialog.getByLabel('Error correction').selectOption('H');await dialog.getByLabel('PNG size').selectOption('1024');
 for(const format of ['SVG','PNG']) {
 const pending=page.waitForEvent('download');await dialog.getByRole('button',{name:`Download ${format}`}).click();const download=await pending;expect(download.suggestedFilename()).toBe(`relaymark-qr-one.${format.toLowerCase()}`);const file=await download.path();const bytes=await fs.readFile(file!);expect(bytes.length).toBeGreaterThan(100);
 if(format==='SVG')expect(bytes.toString()).toContain('<svg');else {expect(bytes.subarray(1,4).toString()).toBe('PNG');expect(bytes.readUInt32BE(16)).toBe(1024)}
 }
 expect(requests).toEqual([]);await page.keyboard.press('Escape');await expect(trigger).toBeFocused();
 await page.goto('/links/one');await page.getByRole('button',{name:'QR code for one',exact:true}).click();await expect(page.getByRole('dialog')).toBeVisible();
 await page.keyboard.press('Tab');expect(await page.evaluate(()=>!!document.activeElement?.closest('[role="dialog"]'))).toBe(true);
 await page.keyboard.press('Escape');await expect(page.getByRole('button',{name:'QR code for one',exact:true})).toBeFocused();
});
test('demo QR encodes only .invalid, marks files and reports download failure',async({page})=>{
 await noViewportPrefetch(page);await page.goto('/demo/dashboard');const trigger=page.getByRole('button',{name:/QR code for/}).first();await expect(trigger).toBeVisible();const code=(await trigger.getAttribute('aria-label'))!.replace('QR code for ','');await page.waitForLoadState('networkidle');
 const requests:string[]=[];page.on('request',r=>requests.push(r.url()));await trigger.click();const dialog=page.getByRole('dialog');await expect(dialog.getByText('Sample QR: this link does not redirect')).toBeVisible();await expect(dialog.getByRole('img')).toHaveAttribute('aria-label',`QR code for https://demo.invalid/${code}`);
 const pending=page.waitForEvent('download');await dialog.getByRole('button',{name:'Download SVG'}).click();expect((await pending).suggestedFilename()).toBe(`sample-relaymark-qr-${code}.svg`);expect(requests).toEqual([]);
 await page.evaluate(()=>{URL.createObjectURL=()=>{throw new Error('blocked')}});await dialog.getByRole('button',{name:'Download SVG'}).click();await expect(dialog.getByRole('alert')).toContainText('Download could not start');
});
for(const theme of ['light','dark'])for(const width of [1280,360])test(`QR axe and keyboard ${theme} ${width}`,async({page})=>{
 await page.setViewportSize({width,height:900});await page.addInitScript(theme=>localStorage.setItem('relaymark-theme',theme),theme);await page.goto('/demo/dashboard');const trigger=page.getByRole('button',{name:/QR code for/}).first();await trigger.focus();await page.keyboard.press('Enter');const dialog=page.getByRole('dialog');await expect(dialog).toBeVisible();
 expect((await new AxeBuilder({page}).include('[role="dialog"]').withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations).toEqual([]);expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 for(let i=0;i<15;i++){await page.keyboard.press('Tab');expect(await page.evaluate(()=>!!document.activeElement?.closest('[role="dialog"]'))).toBe(true)}
 await page.keyboard.press('Escape');await expect(trigger).toBeFocused();
});
