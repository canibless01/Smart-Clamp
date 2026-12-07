import {test,expect} from '@playwright/test';
const id='00000000-0000-4000-8000-000000000001';
for(const width of [390,768,1440]) test(`device contact is scoped and does not imply supply at ${width}px`,async({page})=>{
 await page.setViewportSize({width,height:844});await page.addInitScript(()=>localStorage.setItem('smartclamp_token','test-token'));
 let denied=false;
 await page.route('**/api/v1/**',route=>{const path=new URL(route.request().url()).pathname;
  if(path.endsWith('/users/me/context'))return route.fulfill({json:{devices:[{id,role:'house_full'}]}});
  if(path.endsWith('/devices/'+id))return denied?route.fulfill({status:404,json:{message:'Device not found.'}}):route.fulfill({json:{last_seen_at:'2025-01-01T00:00:00Z'}});
  return route.fulfill({json:{items:[]}});
 });
 await page.goto('/connection-help');await page.getByRole('button',{name:'Load my devices'}).click();await page.getByLabel('Choose a device').selectOption(id);
 await expect(page.getByText('Last recorded server contact:',{exact:false})).toContainText('does not establish current connectivity');
 denied=true;await page.getByRole('button',{name:'Load my devices'}).click();await page.getByLabel('Choose a device').selectOption(id);
 await expect(page.getByText('Device not found.')).toBeVisible();await expect(page.getByText('Last recorded server contact:',{exact:false})).toHaveCount(0);
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
});
test('device check requires a session and makes no private request before explicit action',async({page})=>{
 let requests=0;await page.route('**/api/v1/users/me/context',r=>{requests++;return r.fulfill({status:401,json:{}})});
 await page.goto('/connection-help');await page.getByRole('button',{name:'Load my devices'}).click();await expect(page.getByText('Log in to check devices available to your account.')).toBeVisible();expect(requests).toBe(0);
});
