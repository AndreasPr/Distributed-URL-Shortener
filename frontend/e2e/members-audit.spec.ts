import {test,expect,type Page} from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
const api='http://127.0.0.1:3199',w1='00000000-0000-0000-0000-000000000001',w2='00000000-0000-0000-0000-000000000002',self='00000000-0000-0000-0000-000000000010';
const teammate='00000000-0000-0000-0000-000000000011';
test.beforeEach(async({page})=>{
 await page.route('https://challenges.cloudflare.com/**',route=>route.fulfill({contentType:'application/javascript',body:'window.turnstile={render:(el,o)=>{o.callback("fixture");return "test"},remove:()=>{}}'}));
});
async function login(page:Page) {
 await page.goto('/login');await page.getByLabel('Email',{exact:true}).fill('owner@example.test');await page.getByLabel('Password',{exact:true}).fill('test-password-only');await page.getByRole('button',{name:'Sign in',exact:true}).click();await expect(page).toHaveURL(/dashboard$/);
}
async function fixture(page:Page,role='owner') {
 let currentRole=role;
 let rows=[{user_id:self,role:'owner',display_name:'Workspace owner',email:'owner@example.test',created_at:'2026-11-27T12:34:00'},{user_id:teammate,role:'member',display_name:'Teammate',email:'member@example.test',created_at:'2026-11-27T12:34:00'}];
 const pending:{email:string;role:string;created_at:string}[]=[];
 const changes:{method:string;body:unknown}[]=[];const audits:string[]=[];
 await page.route(`${api}/me`,async route=>{const response=await route.fetch();await route.fulfill({response,json:{...await response.json(),role:currentRole}});});
 await page.route(`${api}/workspaces/*/members`,route=>{
  if(route.request().method()==='POST') {
   const body=route.request().postDataJSON();changes.push({method:'POST',body});
   pending.push({...body,created_at:'2026-11-27T12:34:00'});return route.fulfill({status:201,json:{...body,status:'pending'}});
  }
  const isTeam=route.request().url().includes(w2);
  return route.fulfill({json:{members:isTeam?[]:rows.map(row=>['owner','admin'].includes(currentRole)?row:{...row,email:null,display_name:null}),pending_invites:isTeam?[]:pending}});
 });
 await page.route(`${api}/workspaces/*/members/*`,route=>{
  const method=route.request().method(),body=method==='PATCH'?route.request().postDataJSON():null;
  changes.push({method,body});
  if(route.request().url().endsWith(self)) return route.fulfill({status:409,json:{detail:'Cannot remove or demote the last owner'}});
  if(method==='DELETE') rows=rows.filter(row=>row.user_id!==teammate);
  else rows=rows.map(row=>row.user_id===teammate?{...row,role:body.role}:row);
  return route.fulfill({status:204});
 });
 await page.route(`${api}/workspaces/*/audit?*`,route=>{
  audits.push(route.request().url());
  return route.fulfill({json:route.request().url().includes(w2)?[]:[{id:1,action:'key.created',actor_id:self,target:'42',created_at:'2026-11-27T12:34:00'},{id:2,action:'future.action',actor_id:'former-user-id',target:'raw',created_at:'2026-11-27T12:35:00'}]});
 });
 return {changes,audits,setRole:(value:string)=>{currentRole=value;}};
}
test('owner records invite, confirms role and removal, sees last-owner explanation',async({page})=>{
 const state=await fixture(page);await login(page);await page.goto('/app/members');await expect(page).toHaveURL(/\/app\/settings\/members$/);
 await expect(page.getByText('Invitations are recorded, but no email is sent and accepting an invite is not available yet.')).toBeVisible();
 await page.getByRole('button',{name:'Invite Member',exact:true}).click();await page.getByLabel('Email',{exact:true}).fill('new@example.test');await page.getByLabel('Invitation role').selectOption('viewer');await page.getByRole('button',{name:'Record invitation'}).click();
 await expect(page.getByText('Invitation recorded. No email has been sent.')).toBeVisible();expect(state.changes[0]).toEqual({method:'POST',body:{email:'new@example.test',role:'viewer'}});
 const role=page.getByLabel('Role for Teammate');await role.selectOption('admin');await expect(page.getByRole('dialog')).toContainText('change role to admin');
 const close = await page.getByRole('dialog').getByRole('button',{name:'Close',exact:true}).boundingBox();expect(close?.height).toBeGreaterThanOrEqual(44);expect(close?.width).toBeGreaterThanOrEqual(44);
 await page.getByRole('button',{name:'Cancel',exact:true}).click();await expect(role).toBeFocused();expect(state.changes).toHaveLength(1);
 await role.selectOption('admin');await page.getByRole('button',{name:'Confirm role change'}).click();await expect(role).toHaveValue('admin');
 await page.getByRole('button',{name:'Remove Teammate'}).click();await page.getByRole('button',{name:'Confirm removal'}).click();await expect(page.getByText('Teammate',{exact:true})).toHaveCount(0);await expect(page.getByRole('heading',{name:'Active Members'})).toBeFocused();
 await page.getByRole('button',{name:'Remove Workspace owner'}).click();await expect(page.getByRole('dialog')).toContainText('(this is you)');await page.getByRole('button',{name:'Confirm removal'}).click();await expect(page.getByRole('dialog').getByRole('alert')).toHaveText('Cannot remove or demote the last owner');
});
test('admin has read-only members and real audit labels, UTC and limit',async({page})=>{
 const state=await fixture(page,'admin');await login(page);await page.goto('/app/settings/members');await expect(page.getByText('Your membership list is read-only.',{exact:false})).toBeVisible();
 await expect(page.getByRole('button',{name:'Invite Member'})).toHaveCount(0);await expect(page.getByRole('button',{name:'Record invitation'})).toHaveCount(0);await expect(page.getByLabel('Role for Teammate')).toHaveCount(0);await page.getByLabel('Workspace',{exact:true}).click();await expect(page.getByRole('menuitem',{name:'Create Workspace'})).toHaveCount(0);await page.keyboard.press('Escape');
 await page.getByRole('link',{name:'Audit',exact:true}).click();await expect(page.getByRole('table',{name:'Workspace audit events'})).toContainText('API key created');await expect(page.getByText('future.action',{exact:true})).toBeVisible();
 await expect(page.getByText('27 Nov 2026, 12:34 UTC')).toBeVisible();await page.getByLabel('Events to show').selectOption('25');await expect.poll(()=>state.audits.at(-1)).toContain('limit=25');
});
for(const role of ['member','viewer']) test(`${role} has identity-safe list and no audit requests`,async({page})=>{
 const state=await fixture(page,role);await login(page);await page.goto('/app/settings/members');await expect(page.getByText('Your membership list is read-only.',{exact:false})).toBeVisible();
 await expect(page.getByRole('table')).not.toContainText('owner@example.test');await expect(page.getByRole('button',{name:'Invite Member'})).toHaveCount(0);await expect(page.getByRole('button',{name:'Record invitation'})).toHaveCount(0);
 await page.getByRole('link',{name:'Audit',exact:true}).click();await expect(page.getByText('Only workspace owners and admins can read the audit log.',{exact:false})).toBeVisible();await expect(page.getByRole('table')).toHaveCount(0);expect(state.audits).toHaveLength(0);
});
for(const path of ['members','audit']) test(`workspace switch clears ${path} state`,async({page})=>{
 await fixture(page);await login(page);await page.goto(`/app/settings/${path}`);
 if(path==='members') {await page.getByRole('button',{name:'Invite Member',exact:true}).click();await page.getByLabel('Email',{exact:true}).fill('unfinished@example.test');await page.keyboard.press('Escape');await page.getByRole('button',{name:'Remove Teammate'}).click();await page.keyboard.press('Escape');}
 else {await expect(page.getByText('API key created')).toBeVisible();await page.getByLabel('Events to show').selectOption('100');}
 await page.getByLabel('Workspace',{exact:true}).click();await page.getByRole('menuitem',{name:/Team/}).click();
 await expect(page.getByText(path==='members'?'No members available':'No audit events yet')).toBeVisible();
 if(path==='members'){await page.getByRole('button',{name:'Invite Member',exact:true}).click();await expect(page.getByLabel('Email',{exact:true})).toHaveValue('');}
 else await expect(page.getByLabel('Events to show')).toHaveValue('50');
});
test('workspace create suggests slug, reports conflict and switches after success',async({page})=>{
 await fixture(page);let attempts=0,created=false;
 await page.route(`${api}/workspaces`,route=>{
  if(route.request().method()==='POST') {attempts++;if(attempts===1)return route.fulfill({status:409,json:{detail:'Workspace slug already exists'}});created=true;return route.fulfill({status:201,json:{id:w2,name:'New Team',slug:'new-team',plan:'free',created_at:'2026-11-27T12:34:00'}});}
  return route.fulfill({json:[{id:w1,name:'Personal',slug:'personal'},...(created?[{id:w2,name:'New Team',slug:'new-team'}]:[])]});
 });
 await login(page);await page.getByLabel('Workspace',{exact:true}).click();await expect(page.getByRole('menuitem').last()).toHaveText('Create Workspace');await expect(page.getByRole('menuitem').last().locator('svg.lucide-plus')).toBeVisible();await page.getByRole('menuitem',{name:'Create Workspace'}).click();await page.getByLabel('Workspace name').fill('New Team');await expect(page.getByLabel('Slug',{exact:true})).toHaveValue('new-team');
 await page.getByRole('button',{name:'Create workspace',exact:true}).click();await expect(page.getByRole('alert')).toHaveText('Workspace slug already exists');
 await page.getByRole('button',{name:'Create workspace',exact:true}).click();await expect(page.getByRole('dialog')).toHaveCount(0);await expect(page.getByLabel('Workspace',{exact:true})).toHaveAttribute('value',w2);
});
test('members request error is explicit and retry recovers',async({page})=>{
 await fixture(page);let failed=true;
 await page.route(`${api}/workspaces/${w1}/members`,route=>failed?route.fulfill({status:500,json:{detail:'unavailable'}}):route.fallback());
 await login(page);await page.goto('/app/settings/members');await expect(page.locator('main').getByRole('alert')).toBeVisible();failed=false;await page.getByRole('button',{name:'Retry',exact:true}).click();await expect(page.getByText('Teammate',{exact:true})).toBeVisible();
});
for(const path of ['members','audit']) for(const theme of ['light','dark']) for(const width of (path==='members'?[1280,360,320]:[1280,360])) test(`${path} accessible ${theme} at ${width}`,async({page})=>{
 await page.setViewportSize({width,height:900});await page.addInitScript(value=>localStorage.setItem('relaymark-theme',value),theme);
 await fixture(page);await login(page);await page.goto(`/app/settings/${path}`);await expect(page.getByRole('table')).toBeVisible();
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
 expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations).toEqual([]);
});
test('self demotion refreshes shared permissions and hides management controls',async({page})=>{
 const state=await fixture(page);
 await page.route(`${api}/workspaces/${w1}/members/${self}`,route=>{state.setRole('member');return route.fulfill({status:204});});
 await login(page);await page.goto('/app/settings/members');await page.getByLabel('Role for Workspace owner').selectOption('member');await expect(page.getByRole('dialog')).toContainText('(this is you)');
 await page.getByRole('button',{name:'Confirm role change'}).click();await expect(page.getByText('Your membership list is read-only.',{exact:false})).toBeVisible();await expect(page.getByRole('button',{name:'Invite Member'})).toHaveCount(0);await expect(page.getByRole('button',{name:'Record invitation'})).toHaveCount(0);
});
test('self removal reloads workspaces and selects a remaining membership',async({page})=>{
 await fixture(page);let removed=false;
 await page.route(`${api}/workspaces/${w1}/members/${self}`,route=>{removed=true;return route.fulfill({status:204});});
 await page.route(`${api}/workspaces`,route=>route.fulfill({json:removed?[{id:w2,name:'Team',slug:'team'}]:[{id:w1,name:'Personal',slug:'personal'},{id:w2,name:'Team',slug:'team'}]}));
 await login(page);await page.goto('/app/settings/members');await page.getByRole('button',{name:'Remove Workspace owner'}).click();await page.getByRole('button',{name:'Confirm removal'}).click();
 await expect(page.getByLabel('Workspace',{exact:true})).toHaveAttribute('value',w2);await expect(page.getByText('No members available')).toBeVisible();
});
test('self removal without a remaining workspace explains access loss',async({page})=>{
 await fixture(page);let removed=false;
 await page.route(`${api}/workspaces/${w1}/members/${self}`,route=>{removed=true;return route.fulfill({status:204});});
 await page.route(`${api}/workspaces`,route=>removed?route.fulfill({status:404,json:{detail:'Workspace not found'}}):route.fallback());
 await login(page);await page.goto('/app/settings/members');await page.getByRole('button',{name:'Remove Workspace owner'}).click();await page.getByRole('button',{name:'Confirm removal'}).click();
 await expect(page.getByText('You no longer belong to this workspace. Select another workspace to continue.')).toBeVisible();await expect(page.getByRole('button',{name:'Invite Member'})).toHaveCount(0);await expect(page.getByRole('button',{name:'Record invitation'})).toHaveCount(0);
});
test('audit failure is not mistaken for an empty history',async({page})=>{
 await fixture(page);let fail=true;
 await page.route(`${api}/workspaces/*/audit?*`,route=>fail?route.fulfill({status:403,json:{detail:'Forbidden'}}):route.fallback());
 await login(page);await page.goto('/app/settings/audit');await expect(page.locator('main').getByRole('alert')).toContainText('You do not have permission');await expect(page.getByText('No audit events yet')).toHaveCount(0);
 fail=false;await page.getByRole('button',{name:'Retry',exact:true}).click();await expect(page.getByText('API key created')).toBeVisible();
});
test('onboarding is memory-only, resets on workspace switch and explains viewer role',async({page,context})=>{
 const state=await fixture(page);await context.grantPermissions(['clipboard-read','clipboard-write']);await login(page);
 await page.getByRole('button',{name:'Copy personal-code',exact:true}).click();await expect(page.getByLabel('First-run checklist').getByLabel('Completed',{exact:true})).toHaveCount(1);
 state.setRole('viewer');await page.getByLabel('Workspace',{exact:true}).click();await page.getByRole('menuitem',{name:/Team/}).click();
 await expect(page.getByLabel('First-run checklist')).toContainText('Your viewer role can read links and analytics, but cannot create links.');
 await expect(page.getByLabel('First-run checklist').getByLabel('Completed',{exact:true})).toHaveCount(0);
});
