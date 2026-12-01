import { test, expect } from '@playwright/test';
test('injected server exception renders the real boundary without private details',async({page})=>{
 test.skip(process.env.SYSTEM_ERROR_FIXTURE !== 'true', 'Copy e2e/fixtures/system-error-page.tsx into an isolated build only; never add a production fault route.');
 await page.route('https://challenges.cloudflare.com/**',route=>route.fulfill({contentType:'application/javascript',body:'window.turnstile={render:(el,o)=>{o.callback("fixture");return "test"},remove:()=>{}}'}));
 await page.goto('/login');await page.getByLabel('Email',{exact:true}).fill('owner@example.test');await page.getByLabel('Password',{exact:true}).fill('test-password-only');await page.getByRole('button',{name:'Sign in',exact:true}).click();await expect(page).toHaveURL(/dashboard$/);
 await page.goto('/fixture-system-error');await expect(page.getByRole('heading',{name:'Something went wrong'})).toBeVisible();await expect(page.locator('main')).not.toContainText('PRIVATE_BOUNDARY_FIXTURE_DETAIL');await expect(page.locator('main')).not.toContainText('digest');await page.getByRole('button',{name:'Try again'}).click();await expect(page.getByRole('heading',{name:'Something went wrong'})).toBeVisible();
});
