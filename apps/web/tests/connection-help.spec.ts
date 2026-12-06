import { test, expect } from '@playwright/test';

for (const width of [390, 768, 1440]) {
  test(`connection check reports API readiness without claiming device or supply status at ${width}px`, async ({ page }) => {
    await page.setViewportSize({width, height: 844});
    await page.route('**/api/v1/health', route => route.fulfill({status: 200, contentType: 'application/json', body: JSON.stringify({status: 'api_ready'})}));
    await page.goto('/connection-help');
    await page.getByRole('button', {name: 'Check service connection'}).click();
    await expect(page.locator('.connection-result')).toContainText('reached the SmartClamp API');
    await expect(page.locator('.connection-result')).toContainText('does not confirm your device');
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  });
}
test('unready API is distinguished from an unverified response and a network failure', async ({page}) => {
  await page.goto('/connection-help');
  const button = page.getByRole('button', {name: 'Check service connection'});
  await page.route('**/api/v1/health', route => route.fulfill({status: 503, contentType: 'application/json', body: JSON.stringify({status: 'migration_required'})}));
  await button.click();
  await expect(page.locator('.connection-result')).toContainText('service reports it is not ready');
  await page.unroute('**/api/v1/health');
  await page.route('**/api/v1/health', route => route.fulfill({status: 200, contentType: 'text/html', body: '<html>proxy</html>'}));
  await button.click();
  await expect(page.locator('.connection-result')).toContainText('could not be verified');
  await page.unroute('**/api/v1/health');
  await page.route('**/api/v1/health', route => route.abort());
  await button.click();
  await expect(page.locator('.connection-result')).toContainText('couldn’t reach SmartClamp');
  await expect(page.locator('.connection-result')).toContainText('unconfirmed');
});
