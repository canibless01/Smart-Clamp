import {test,expect} from '@playwright/test';
for(const width of [390,768,1440]) test(`login displays temporary throttling at ${width}px`,async({page})=>{
 await page.setViewportSize({width,height:844});
 await page.route('**/api/v1/auth/options',route=>route.fulfill({json:{google_enabled:false}}));
 await page.route('**/api/v1/auth/login',route=>route.fulfill({status:429,headers:{'Retry-After':'20'},json:{code:'rate_limited',message:'Too many sign-in requests. Try again in 20 seconds. Your account is not permanently locked.',retry_after_seconds:20}}));
 await page.goto('/login');await page.getByLabel('Phone number or email').fill('example@example.test');await page.getByLabel('Password',{exact:true}).fill('a-password');
 await page.getByRole('form',{name:'Log in'}).getByRole('button',{name:'Log in'}).click();
 await expect(page.getByText('Too many sign-in requests.',{exact:false})).toContainText('not permanently locked');
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
});
