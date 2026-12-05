import { test, expect } from '@playwright/test';

test('UI contract: reports distinguish overlapping, absent and genuine zero consumption', async ({ page }) => {
  const id = '00000000-0000-4000-8000-000000000001';
  await page.addInitScript(() => localStorage.setItem('smartclamp_token', 'ui-contract-token'));
  await page.route('**/api/v1/**', async route => {
    const path = new URL(route.request().url()).pathname;
    let data: any = { authorized_context: { id, role: 'homeowner' }, devices: [] };
    if (path.endsWith('/reports')) data = { items: [] };
    else if (path.includes('/reports/')) {
      const kind = path.split('/').pop();
      const overlap = kind === 'overlap', zero = kind === 'zero';
      data = { id: kind, environment: 'isolated_qa', signature_valid: true, revoked: true, sha256: 'test', key_id: 'test', qualification: 'Test fixture',
        snapshot: { period_start: '2026-01-01T00:00:00Z', period_end: '2026-01-02T00:00:00Z',
          consumption_status: overlap ? 'overlapping_intervals' : zero ? 'measured_intervals_only' : 'unavailable',
          // Old unavailable snapshots may have stored a fabricated zero: never display it.
          measured_consumption_mwh: overlap ? null : 0,
          coverage: { observation_count: overlap ? 2 : 0, eligible_intervals: overlap ? 2 : zero ? 1 : 0,
            counter_interval_ms: overlap ? null : zero ? 60000 : 0, requested_period_ms: 86400000 },
          readings: [], limitations: [] } };
    } else if (path.endsWith('/alerts')) data = { items: [] };
    else if (path.endsWith('/preferences')) data = { value: {} };
    await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(data) });
  });
  for (const kind of ['overlap', 'empty', 'zero']) {
    await page.goto('/reports?report=' + kind);
    const report = page.locator('.measurement-report');
    await expect(report).toBeVisible();
    await expect(report.getByText('Consumption in eligible measured intervals: ' + (kind === 'zero' ? '0.000 kWh' : 'Unavailable'), { exact: true })).toBeVisible();
    if (kind === 'overlap') {
      await expect(report.getByText('Overlapping measurement intervals require review', { exact: false })).toBeVisible();
      await expect(report.getByText('Unavailable counter-interval coverage.', { exact: false })).toBeVisible();
    }
    for (const width of [390, 768, 1440]) {
      await page.setViewportSize({ width, height: 844 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    }
  }
});
