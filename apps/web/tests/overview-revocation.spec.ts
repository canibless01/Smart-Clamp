import { test, expect } from '@playwright/test';

const id = '00000000-0000-4000-8000-000000000001';
function snapshot(amount: number) {
  const at = new Date().toISOString();
  return { authorized_context: { id, role: 'homeowner' }, allowed_actions: [], usage_history: [], electrical_history: [],
    devices: [{ id, role: 'house_full', capabilities: ['metering'], connectivity: 'online', supply_state: 'unknown',
      measurement: { value: null, observed_at: at, quality: 'valid' }, electrical: { voltage_v: null, current_a: null, clock_quality: 'trusted', observed_at: at },
      relay: { observed: null }, wallet: { available: amount, reserved: 0, available_mwh: null } }] };
}

test('overview clears private values on denied access and ignores a later stale stream snapshot', async ({ page }) => {
  let mode: 'ok' | 'temporary' | 'denied' = 'ok';
  let releaseStream!: () => void;
  const streamReady = new Promise<void>(resolve => { releaseStream = resolve; });
  await page.addInitScript(() => localStorage.setItem('smartclamp_token', 'ui-contract-token'));
  await page.route('**/api/v1/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith('/users/me/live')) {
      await streamReady;
      return route.fulfill({ status: 200, contentType: 'text/event-stream', body: 'event: snapshot\ndata: ' + JSON.stringify({ context: snapshot(987654), notifications: [] }) + '\n\n' }).catch(() => {});
    }
    if (path.endsWith('/dashboard/homeowner')) return route.fulfill({ status: mode === 'ok' ? 200 : mode === 'denied' ? 403 : 503, json: mode === 'ok' ? snapshot(987654) : { message: 'Unavailable' } });
    if (path.endsWith('/users/me/context')) return route.fulfill({ json: snapshot(987654) });
    return route.fulfill({ json: path.endsWith('/alerts') ? { items: [] } : { value: {} } });
  });
  await page.goto('/dashboard/homeowner');
  const wallet = page.locator('.wallet-card');
  await expect(wallet).toContainText('9,876.54');
  mode = 'temporary'; await page.getByRole('button', { name: 'Refresh', exact: true }).click();
  await expect(page.locator('.error-panel[role="alert"]')).toContainText('Existing values may be out of date');
  await expect(wallet).toContainText('9,876.54');
  mode = 'denied'; await page.getByRole('button', { name: 'Refresh', exact: true }).click();
  await expect(page.locator('.error-panel[role="alert"]')).toContainText('overview is unavailable for this account');
  await expect(wallet).toHaveCount(0);
  releaseStream();
  await expect(page.locator('[data-live-connection="reconnecting"], [data-live-connection="synced"]')).toBeVisible();
  await expect(wallet).toHaveCount(0);
  mode = 'ok'; await page.getByRole('button', { name: 'Refresh', exact: true }).click();
  await expect(wallet).toContainText('9,876.54');
});

test('newest overview request wins if an older request completes later', async ({ page }) => {
  let release!: () => void, calls = 0, holdNext = false, heldCount = 0;
  const held = new Promise<void>(resolve => { release = resolve; });
  await page.addInitScript(() => localStorage.setItem('smartclamp_token', 'ui-contract-token'));
  await page.route('**/api/v1/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith('/users/me/live')) return route.fulfill({ status: 503, json: {} });
    if (path.endsWith('/dashboard/homeowner')) {
      calls++;
      if (holdNext) { holdNext = false; heldCount++; await held; return route.fulfill({ json: snapshot(111111) }).catch(() => {}); }
      return route.fulfill({ json: snapshot(222222) });
    }
    if (path.endsWith('/users/me/context')) return route.fulfill({ json: snapshot(222222) });
    return route.fulfill({ json: path.endsWith('/alerts') ? { items: [] } : { value: {} } });
  });
  await page.goto('/dashboard/homeowner');
  await expect(page.locator('.wallet-card')).toContainText('2,222.22');
  holdNext = true;
  await page.evaluate(() => window.dispatchEvent(new Event('smartclamp:session-updated')));
  await expect.poll(() => heldCount).toBe(1);
  const previousCalls = calls;
  await page.evaluate(() => window.dispatchEvent(new Event('smartclamp:session-updated')));
  await expect.poll(() => calls).toBeGreaterThan(previousCalls);
  await expect(page.locator('.wallet-card')).toContainText('2,222.22');
  release();
  await expect(page.locator('.wallet-card')).toContainText('2,222.22');
  await expect(page.locator('.wallet-card')).not.toContainText('1,111.11');
});
