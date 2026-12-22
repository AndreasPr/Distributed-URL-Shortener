import {sampleUsage} from '../lib/entitlements';
import {recordRequestEvidence} from './helpers/request-evidence';
import {test,expect,type Page} from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
recordRequestEvidence();
const origin='http://127.0.0.1:3199';
const link={short_code:'one',long_url:'https://example.com/plain-text',created_at:'2026-01-01T12:00:00Z',expires_at:null,click_count:2};
const analytics={short_code:'one',total_clicks:2,timestamps:[new Date().toISOString(),new Date().toISOString()]};
async function login(page:Page) {
 await page.route('https://challenges.cloudflare.com/**',route=>route.fulfill({contentType:'application/javascript',body:'window.turnstile={render:(el,o)=>{o.callback("fixture");return "test"},remove:()=>{}}'}));
 await page.goto('/login');await page.getByLabel('Email',{exact:true}).fill('owner@example.test');await page.getByLabel('Password',{exact:true}).fill('test-password-only');await page.getByRole('button',{name:'Sign in',exact:true}).click();await expect(page).toHaveURL(/dashboard$/);
}
async function fixture(page:Page,status='active',rows:typeof link[]=[link]) {
 await page.route(`${origin}/urls/one`,route=>route.fulfill({json:link}));
 await page.route(`${origin}/urls?limit=100`,route=>route.fulfill({json:rows}));
 await page.route(`${origin}/urls/one/status`,route=>route.fulfill({json:{short_code:'one',status,expires_at:status==='expired'?'2000-01-01T00:00:00Z':null,verdict:status==='blocked'?'malicious':'clean'}}));
 await page.route(`${origin}/analytics/*`,route=>route.fulfill({json:analytics}));
}
test('analytics selector, query, manual search, table, empty and retry',async({page})=>{
 await fixture(page);await login(page);await page.goto('/analytics?code=one');await expect(page.getByRole('region',{name:'Click analytics'})).toBeVisible();
 await page.getByRole('button',{name:'Show as table'}).click();await expect(page.locator('#click-table')).toBeVisible();await expect(page.locator('#click-table').getByRole('row')).toHaveCount(31);
 await page.getByRole('button',{name:'7 Days',exact:true}).click();await expect(page.locator('main svg circle[stroke-width="2"]')).toHaveCount(7);await expect(page.locator('#click-table').getByRole('row')).toHaveCount(8);
 await page.getByRole('button',{name:'90 Days',exact:true}).click();await expect(page.locator('#click-table').getByRole('row')).toHaveCount(91);
 await page.getByLabel('Latest links').selectOption('one');await expect(page.getByText('Time zone:',{exact:false})).toBeVisible();
 let fail=true;await page.route(`${origin}/analytics/empty`,route=>route.fulfill(fail?{status:503,json:{detail:'offline'}}:{json:{short_code:'empty',total_clicks:0,timestamps:[]}}));
 await page.getByRole('textbox',{name:'Short code'}).fill('empty');await page.getByRole('button',{name:'Search',exact:true}).click();await expect(page.locator('main [role="alert"]')).toContainText('temporarily unavailable');fail=false;await page.getByRole('button',{name:'Retry',exact:true}).click();await expect(page.getByText('No clicks recorded',{exact:true})).toBeVisible();
});
for(const status of ['active','expired','blocked']) test(`detail ${status}, direct destination lookup beyond latest list, no outgoing destination link`,async({page})=>{
 await fixture(page,status,status==='active'?[]:[link]);await login(page);await page.goto('/links/one');await expect(page.getByText(status,{exact:true})).toBeVisible();
 await expect(page.getByText('Destination: https://example.com/plain-text')).toBeVisible();await expect(page.locator('a[href="https://example.com/plain-text"]')).toHaveCount(0);
 if(status==='blocked') await expect(page.getByText('This link is blocked by abuse review.',{exact:false})).toBeVisible();
});
test('detail not found, viewer read-only and confirmed deletion',async({page})=>{
 await fixture(page);let viewer=true;
 await page.route(`${origin}/me`,async route=>{const response=await route.fetch();await route.fulfill({response,json:{...await response.json(),role:viewer?'viewer':'owner'}});});
 await login(page);await page.goto('/links/one');await expect(page.getByText('active',{exact:true})).toBeVisible();await expect(page.getByRole('button',{name:'Delete link',exact:true})).toHaveCount(0);
 viewer=false;await page.reload();const remove=page.getByRole('button',{name:'Delete link',exact:true});await remove.click();await page.keyboard.press('Escape');await expect(remove).toBeFocused();
 await page.route(`${origin}/urls/one`,route=>route.fulfill({json:{success:true}}));await remove.click();await page.getByRole('button',{name:'Confirm delete'}).click();await expect(page).toHaveURL(/dashboard$/);
 await page.route(`${origin}/urls/one/status`,route=>route.fulfill({status:404,json:{detail:'Not found'}}));await page.goto('/links/one');await expect(page.getByRole('heading',{name:'Link not found'})).toBeVisible();
 // The missing-link view can render before the shell's /me mock finishes.
 // Drain callbacks before teardown closes their page; retain all assertions.
 await page.unrouteAll({behavior:'wait'});
});
test('demo detail navigation and deletion stay in memory',async({page,context})=>{
 await context.grantPermissions(['clipboard-read','clipboard-write']);
 await page.goto('/demo/dashboard');await page.getByRole('link',{name:'sample04',exact:true}).click();await expect(page).toHaveURL(/demo\/links\/sample04$/);await expect(page.getByText('This is not a working redirect link.')).toBeVisible();await page.getByRole('button',{name:'Copy',exact:true}).click();expect(await page.evaluate(()=>navigator.clipboard.readText())).toBe('sample04');await page.getByRole('button',{name:'Delete link',exact:true}).click();await page.getByRole('button',{name:'Confirm delete'}).click();await expect(page).toHaveURL(/demo\/dashboard$/);await expect(page.getByRole('link',{name:'sample04',exact:true})).toHaveCount(0);
});
test('health shows degraded 503 and aggregates internals without totals',async({page})=>{
 await login(page);await page.route(`${origin}/health`,route=>route.fulfill({status:503,json:{status:'degraded',db:'reachable',redis:'unreachable',workers:{private_worker:{healthy:false,lag:50}},migrations:'ready'}}));await page.goto('/health');await expect(page.locator('main')).toContainText('degraded');await expect(page.locator('main')).toContainText('not ready');await expect(page.getByText('Status at page load.')).toBeVisible();await expect(page.locator('main')).not.toContainText('private_worker');await expect(page.locator('main')).not.toContainText('Total URLs');await expect(page.getByRole('heading',{name:'Current controls'})).toBeVisible();
});
test('health cold-start hides raw errors and recovers',async({page})=>{
 await login(page);let fail=true;await page.route(`${origin}/health`,route=>fail?route.abort():route.fulfill({json:{status:'ok',db:'reachable',redis:'reachable'}}));await page.goto('/health');await expect(page.getByText('Waking up the free-tier server, this takes up to about a minute')).toBeVisible();await expect(page.locator('main [role="alert"]')).toHaveCount(0);fail=false;await expect(page.locator('main')).toContainText('reachable',{timeout:20000});
});
test('health unreachable after 90 seconds offers safe retry',async({page})=>{
 await login(page);await page.clock.install();await page.route(`${origin}/health`,route=>route.abort());await page.goto('/health');
 for(let i=0;i<20;i++){await page.clock.runFor(5000);await page.waitForTimeout(20);}
 await expect(page.locator('main [role="alert"]')).toContainText('taking longer than expected');await expect(page.getByRole('button',{name:'Retry',exact:true})).toBeVisible();
});
for(const theme of ['light','dark']) test(`analytics, detail and health axe and phone width: ${theme}`,async({page})=>{
 await page.addInitScript(theme=>localStorage.setItem('relaymark-theme',theme),theme);await fixture(page);await login(page);
 for(const path of ['/analytics?code=one','/links/one','/health']) {
  await page.goto(path);await expect(page.locator('main[data-design="v2"]')).toBeVisible();
  if(path!=='/health') await expect(page.getByRole('region',{name:'Click analytics'})).toBeVisible();else await expect(page.getByRole('heading',{name:'Current controls'})).toBeVisible();
  expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations).toEqual([]);
  if(path.startsWith('/analytics')) await expectCurve(page);
  await page.setViewportSize({width:320,height:900});
  await page.evaluate(()=>document.fonts.ready.then(()=>undefined));
  if(path.startsWith('/analytics')) {
   const chart=page.getByRole('img',{name:/Daily clicks/});
   await expect(chart).toBeVisible();
   await expectCurve(page);
   expect(await chart.evaluate(svg=>svg.getBoundingClientRect().width===svg.parentElement!.getBoundingClientRect().width)).toBe(true);
  } else if(path!=='/health') {
   // Wait for Recharts' ResizeObserver update, not for the overflow assertion
   // to become true: a persistent layout defect must still fail below.
   await expect.poll(()=>page.getByRole('region',{name:'Click analytics'}).evaluate(region=>{
    const container=region.querySelector('.recharts-responsive-container');
    const chart=container?.querySelector('.recharts-wrapper');
    return !!container&&!!chart&&Math.round(container.getBoundingClientRect().width)===Math.round(chart.getBoundingClientRect().width);
   })).toBe(true);
  }
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy();
  await page.screenshot({path:`/tmp/analytics-${theme}-${path.split('?')[0].replaceAll('/','-')}.png`,fullPage:true});
 }
});

test('console routes share the reference content gutters', async ({page}) => {
  test.setTimeout(120000);
  await fixture(page);
  await page.route(origin+'/workspaces/*/usage', r=>r.fulfill({json:sampleUsage()}));
  await page.route(origin+'/me', async route => {
    const response = await route.fetch();
    await route.fulfill({response, json:{...await response.json(), platform_admin:true}});
  });
  await page.route(origin+'/workspaces/*/members', r=>r.fulfill({json:{members:[],pending_invites:[]}}));
  await page.route(origin+'/workspaces/*/audit?*', r=>r.fulfill({json:[]}));
  await page.route(origin+'/workspaces/*/bio', r=>r.fulfill({json:{page:null}}));
  await page.route(origin+'/admin/flags', r=>r.fulfill({json:{flags:[],events:[],read_only_mode:false}}));
  await page.route(origin+'/admin/flagged*', r=>r.fulfill({json:[]}));
  await login(page);
  for (const theme of ['light','dark']) {
    await page.evaluate(value=>localStorage.setItem('relaymark-theme',value),theme);
    for (const path of [
      '/dashboard','/links','/links/one','/analytics?code=one','/app/bio','/app/mcp',
      '/app/keys','/app/settings/members','/app/settings/audit','/account',
      '/settings','/settings#usage','/app/settings/webhooks','/app/settings/billing',
      '/app/admin/overview','/app/admin/customers','/flagged','/app/admin/flags',
      '/design','/api-keys','/app/members',
    ]) {
      await page.goto(path);
      await expect(page.locator('html')).toHaveClass(new RegExp(theme));
      const main = page.locator('#main-content > main[data-design="v2"]');
      await expect(main.locator('h1')).toBeVisible();
      for (const [width,height,padding] of [[390,844,16],[768,1024,24],[1440,900,32],[320,844,16]]) {
        await page.setViewportSize({width,height});
        const label = theme+' '+path+' '+width;
        const metrics = await main.evaluate(node => {
          const shell=node.parentElement!;
          const style=getComputedStyle(shell);
          const page=getComputedStyle(node);
          const box=shell.getBoundingClientRect();
          const first=node.firstElementChild!.getBoundingClientRect();
          const content=node.getBoundingClientRect();
          return {padding:style.padding, max:style.maxWidth, inner:page.padding,
            top:content.top-box.top, bottom:box.bottom-content.bottom,
            inset:first.left-box.left, left:box.left, overflow:document.documentElement.scrollWidth-innerWidth};
        });
        expect(metrics.padding,label).toBe(padding+'px');
        expect(metrics.max,label).toBe('1280px');
        expect(metrics.inner,label).toBe('0px');
        expect(metrics.left,label).toBe(width>=1024 ? 256 : 0);
        expect(metrics.inset,label).toBeGreaterThanOrEqual(padding);
        expect(metrics.top,label).toBeGreaterThanOrEqual(padding);
        expect(metrics.bottom,label).toBeGreaterThanOrEqual(padding);
        expect(metrics.overflow,label).toBeLessThanOrEqual(0);
      }
    }
  }
});

async function expectCurve(page:Page) {
  const line=page.getByRole('img',{name:/Daily clicks/}).locator('path');
  await expect(line).toBeVisible();
  expect(await line.evaluate(node=>node.getBoundingClientRect().height)).toBeGreaterThan(0);
}
for(const theme of ['light','dark']) test('historical demo traffic stays visible '+theme,async({page})=>{
  await page.addInitScript(t=>localStorage.setItem('relaymark-theme',t),theme);
  await page.clock.setFixedTime(new Date('2026-10-01T12:00:00Z'));
  await page.goto('/demo/analytics?code=sample01');
  await expect(page.getByText(/ending on the last recorded click/)).toBeVisible();
  await expectCurve(page);
  await page.setViewportSize({width:390,height:844});
  await expectCurve(page);
});

test('top performing links sort the loaded subset without changing its selector order',async({page})=>{
 await fixture(page,'active',[link,{...link,short_code:'most',click_count:31}]);
 await login(page);
 await page.goto('/analytics');
 const ranking=page.getByRole('table',{name:'Top performing links'});
 await expect(ranking.getByRole('row').nth(1)).toContainText('most');
 await expect(ranking.getByRole('row').nth(2)).toContainText('one');
 await expect(page.getByText(/across 2 loaded links/)).toBeVisible();
 await expect(page.getByLabel('Latest links').locator('option').nth(1)).toHaveText('one');
 await page.route(origin+'/urls?limit=100',r=>r.fulfill({json:[]}));
 await page.reload();
 await expect(page.getByText('No links to rank')).toBeVisible();
});
