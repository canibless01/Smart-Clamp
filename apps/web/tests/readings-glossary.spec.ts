import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

for (const width of [390, 768, 1440]) {
  test(`reading glossary explains measurement limits at ${width}px`, async ({page}) => {
    await page.setViewportSize({width, height: 844});
    await page.goto('/faqs#readings-glossary');
    const glossary = page.getByRole('region', {name: 'A glossary of readings'});
    await expect(glossary.getByText('Voltage advisory band', {exact: true})).toBeVisible();
    await expect(glossary).toContainText('not an installation safety limit');
    await expect(glossary).toContainText('not usage for a selected period');
    await expect(glossary).toContainText('unknown or unavailable, not zero');
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    const result = await new AxeBuilder({page}).include('#readings-glossary').analyze();
    expect(result.violations.filter(v => ['serious','critical'].includes(v.impact || ''))).toEqual([]);
  });
}
test('installation help links to the glossary', async ({page}) => {
  await page.goto('/install');
  await page.getByRole('link', {name:'Understand your readings'}).click();
  await expect(page).toHaveURL(/\/faqs#readings-glossary$/);
  await expect(page.getByRole('heading', {name:'A glossary of readings'})).toBeVisible();
});
