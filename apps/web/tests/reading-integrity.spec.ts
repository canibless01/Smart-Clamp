import { test, expect } from '@playwright/test';
const id='00000000-0000-4000-8000-000000000001';
for(const width of [390,768,1440]) {
 test(`reading integrity is bounded and qualified at ${width}px`, async ({page})=>{
  await page.setViewportSize({width,height:844});
  await page.addInitScript(()=>localStorage.setItem('smartclamp_token','ui-contract-token'));
  await page.route('**/api/v1/**',route=>{
    const path=new URL(route.request().url()).pathname;
    if(path.endsWith('/trust'))return route.fulfill({json:{items:[],can_request_review:false,reading_integrity:{status:'consistent',checked_entries:100,has_more_visible_entries:true,limited_access_period:true,unchained_readings_present:true,qualification:'Only this bounded sample was checked. This chain has no independent head anchor; it cannot prove completeness, detect all deletions or certify measurement accuracy.'}}});
    if(path.endsWith('/devices/'+id))return route.fulfill({json:{id,profile:'house_full',install_state:'pending',calibration_status:'unknown',firmware_version:null,last_seen_at:null,capabilities:[],can_manage_viewers:false}});
    return route.fulfill({json:{value:{},items:[],authorized_context:{id:'actor',role:'homeowner'},devices:[],allowed_actions:[]}});
  });
  await page.goto('/devices/'+id);
  const panel=page.getByRole('heading',{name:'Reading-chain check'}).locator('..');
  await expect(panel).toContainText('100 entries checked');
  await expect(panel).toContainText('older visible entries not checked');
  await expect(panel).toContainText('limited to your access period');
  await expect(panel).toContainText('Some visible readings have no chain entry');
  await expect(panel).toContainText('cannot prove completeness');
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 });
}
