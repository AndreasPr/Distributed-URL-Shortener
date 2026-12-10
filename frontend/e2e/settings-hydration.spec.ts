import { test, expect } from '@playwright/test';

for (const theme of ['light', 'dark', 'system']) {
  test(`settings hydrates stored ${theme} preference without mismatch`, async ({ page }) => {
    const errors: string[] = [];
    page.on('console', message => {
      if (message.type() === 'error') errors.push(message.text());
    });
    page.on('pageerror', error => errors.push(error.message));
    await page.addInitScript(value => localStorage.setItem('relaymark-theme', value), theme);
    await page.goto('/demo/settings');
    await expect(page.getByRole('button', { name: theme, exact: true })).toHaveAttribute('aria-pressed', 'true');
    expect(errors.filter(message => /hydrat|server rendered|#418/i.test(message))).toEqual([]);
    const next = theme === 'dark' ? 'light' : 'dark';
    await page.getByRole('button', { name: next, exact: true }).click();
    await expect(page.getByRole('button', { name: next, exact: true })).toHaveAttribute('aria-pressed', 'true');
    await expect(page.getByRole('button', { name: theme, exact: true })).toHaveAttribute('aria-pressed', 'false');
    expect(await page.evaluate(() => localStorage.getItem('relaymark-theme'))).toBe(next);
  });
}
