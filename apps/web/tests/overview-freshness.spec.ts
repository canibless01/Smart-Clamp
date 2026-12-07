import { test, expect } from '@playwright/test';

test('dashboard marks old and invalid observation times without calling them live', async ({ page }) => {
  const id = '00000000-0000-4000-8000-000000000001';
  let observed: string | null = '2020-01-02T12:00:00Z', clock = 'trusted';
  await page.addInitScript(() => localStorage.setItem('smartclamp_token', 'ui-contract-token'));
  await page.route('**/api/v1/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith('/users/me/live')) return route.fulfill({ status: 503, json: {} });
    const data = { authorized_context: { id, role: 'homeowner' }, allowed_actions: [], usage_history: [], electrical_history: [],
      devices: [{ id, role: 'house_full', capabilities: ['metering'], connectivity: 'stale', supply_state: 'unknown',
        measurement: { value: 400, observed_at: observed, quality: 'valid' }, electrical: { voltage_v: 230, current_a: 2, clock_quality: clock, observed_at: observed }, relay: { observed: null }, wallet: null }] };
    return route.fulfill({ json: path.endsWith('/alerts') ? { items: [] } : path.endsWith('/preferences') ? { value: {} } : data });
  });
  await page.goto('/dashboard/homeowner');
  const note = page.locator('.overview-note:not(.channel-note)');
  await expect(note).toContainText('Last reported observation:');
  await expect(note.locator('time')).toHaveAttribute('datetime', '2020-01-02T12:00:00Z');
  await expect(note).toContainText('not confirmed live readings');
  await expect(page.getByRole('region', { name: 'Real power instrument' })).toContainText('Last recorded');
  clock = 'estimated'; await page.getByRole('button', { name: 'Refresh', exact: true }).click();
  await expect(note).toContainText('timestamp is unverified');
  observed = 'invalid-date'; await page.getByRole('button', { name: 'Refresh', exact: true }).click();
  await expect(note).toContainText('has not supplied a valid observation time');
  await expect(note.locator('time')).toHaveCount(0);
});
