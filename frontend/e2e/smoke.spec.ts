// Playwright smoke tests (requires @playwright/test installed).
// Run: npx playwright test
import { test, expect } from '@playwright/test';

test('dashboard loads', async ({ page }) => {
  await page.goto('/');
  await expect(page).toHaveTitle(/TreatyLedger/i);
});

test('rule management route', async ({ page }) => {
  await page.goto('/rules');
  await expect(page.locator('body')).toBeVisible();
});

test('reconciliation results route', async ({ page }) => {
  await page.goto('/reconciliation');
  await expect(page.locator('body')).toBeVisible();
});

test('exceptions route', async ({ page }) => {
  await page.goto('/exceptions');
  await expect(page.locator('body')).toBeVisible();
});

test('demo panel route', async ({ page }) => {
  await page.goto('/demo');
  await expect(page.locator('body')).toBeVisible();
});
