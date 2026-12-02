import {test,expect} from '@playwright/test';
import fs from 'node:fs';
const file=process.env.SMARTCLAMP_BROWSER_FIXTURE;
test('real signed QA readings: older pages, date bounds and mobile exact records',async({page})=>{
 test.skip(!file,'Requires isolated Auth/API fixture with --history');const f=JSON.parse(fs.readFileSync(file!,'utf8'));test.skip(!f.history_owner,'Requires --history fixture');
 await page.goto('/login');await page.getByLabel('Phone number').fill(f.history_owner.phone);await page.getByLabel('Password',{exact:true}).fill(f.history_owner.password);await page.getByRole('button',{name:'Log in',exact:true}).click();await expect(page).toHaveURL(/dashboard/);
 await page.goto('/history');const section=page.locator('section').filter({has:page.getByRole('heading',{name:'Electrical readings',exact:true})}).last();
 await expect(section.getByText('Page 1 · 100 observations.',{exact:false})).toBeVisible();
 await section.getByRole('button',{name:'Older records',exact:true}).click();await expect(section.getByText('Page 2 · 5 observations.',{exact:false})).toBeVisible();
 await section.getByText('Measurement records',{exact:true}).click();await expect(section.getByRole('table')).toBeVisible();
 await section.getByRole('button',{name:'Newer records',exact:true}).click();await expect(section.getByText('Page 1 · 100 observations.',{exact:false})).toBeVisible();
 await section.getByLabel('From date (Lagos)',{exact:true}).fill('2000-01-01');await section.getByLabel('Until date (exclusive, Lagos)',{exact:true}).fill('2000-01-02');await section.getByRole('button',{name:'Apply dates',exact:true}).click();await expect(section.getByText('Page 1 · 0 observations.',{exact:false})).toBeVisible();await expect(section.getByRole('button',{name:'Older records',exact:true})).toBeDisabled();
 await section.getByRole('button',{name:'Latest readings',exact:true}).click();await expect(section.getByText('Page 1 · 100 observations.',{exact:false})).toBeVisible();
 for(const width of [390,768,1440]){await page.setViewportSize({width,height:width===390?844:900});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy();}
});
