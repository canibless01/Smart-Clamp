import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test('UI contract: current-only history stays useful and keeps real older channels visible', async ({ page }) => {
  const id = '00000000-0000-4000-8000-000000000001', at = Date.now();
  let historical = false;
  await page.addInitScript(() => localStorage.setItem('smartclamp_token', 'ui-contract-token'));
  await page.route('**/api/v1/**', async route => {
    const path = new URL(route.request().url()).pathname;
    let data: any = { authorized_context: { id, role: 'homeowner' }, devices: [{ id, role: 'house_full', capabilities: ['metering'], channel_manifest: { version: 1, channels: { current_a: { unit: 'A' } } } }], allowed_actions: [] };
    if (path.endsWith('/events')) data = { items: [{ id: 'reading', occurred_at_ms: at, current_ma: 2000, voltage_mv: historical ? 230000 : null, real_power_mw: historical ? 0 : null, import_mwh: null, quality: 'valid', clock_quality: 'trusted' }], next_cursor: null };
    else if (path.endsWith('/supply-history') || path.endsWith('/usage-comparison')) return route.fulfill({ status: 503, contentType: 'application/json', body: JSON.stringify({ message: 'Not part of this isolated UI fixture.' }) });
    else if (path.endsWith('/alerts')) data = { items: [] };
    else if (path.endsWith('/preferences')) data = { value: {} };
    await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(data) });
  });
  await page.goto('/history');
  await expect(page.getByText('The latest device declaration does not include voltage, real power, cumulative energy.', { exact: false })).toBeVisible();
  const trends = page.getByRole('region', { name: 'Electrical trends' });
  await expect(trends.getByRole('heading', { name: 'Current', exact: true })).toBeVisible();
  await expect(trends.getByRole('heading', { name: 'Voltage', exact: true })).toHaveCount(0);
  await expect(trends.getByRole('heading', { name: 'Power', exact: true })).toHaveCount(0);
  await page.getByText('Measurement records', { exact: true }).click();
  await expect(page.getByRole('columnheader', { name: 'Current', exact: true })).toBeVisible();
  await expect(page.getByRole('cell', { name: '2 A', exact: true })).toBeVisible();
  for (const width of [390, 768, 1440]) {
    await page.setViewportSize({ width, height: 844 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    const toolbar = trends.locator('.trend-toolbar');
    const title = await toolbar.getByRole('heading', { name: 'Electrical trends' }).boundingBox();
    const controls = await toolbar.locator('.trend-ranges').boundingBox();
    expect(title && controls).toBeTruthy();
    expect(title!.x + title!.width <= controls!.x || title!.y + title!.height <= controls!.y).toBe(true);
    expect(await toolbar.getByRole('button', { name: '1h', exact: true }).evaluate(el => getComputedStyle(el).whiteSpace)).toBe('nowrap');
  }
  await page.setViewportSize({ width: 390, height: 844 });
  if (process.env.HISTORY_UI_CAPTURE) await page.screenshot({ path: 'test-results/history-current-review.png', fullPage: true });
  const results = await new AxeBuilder({ page }).include('[aria-labelledby="measurement-history-heading"]').analyze();
  expect(results.violations.filter(v => ['critical', 'serious'].includes(v.impact || ''))).toEqual([]);
  historical = true;
  await page.getByRole('button', { name: 'Refresh first page' }).click();
  await expect(trends.getByRole('heading', { name: 'Voltage', exact: true })).toBeVisible();
  await expect(trends.getByRole('heading', { name: 'Power', exact: true })).toBeVisible();
  await page.getByText('Measurement records', { exact: true }).click();
  await expect(page.locator('td[data-label="Voltage"]')).toHaveText('230 V');
  await expect(page.locator('td[data-label="Measured power"]')).toHaveText('0 W');
});
