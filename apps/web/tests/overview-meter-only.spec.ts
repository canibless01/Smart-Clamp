import {test,expect} from '@playwright/test';
const meter='00000000-0000-4000-8000-000000000001';
for(const width of [390,768,1440])test(`meter-only dashboard does not invent device instruments at ${width}px`,async({page})=>{
 await page.setViewportSize({width,height:844});await page.addInitScript(()=>localStorage.setItem('smartclamp_token','test-token'));
 await page.route('**/api/v1/**',route=>{const path=new URL(route.request().url()).pathname;
  if(path.endsWith('/wallets'))return route.fulfill({json:{items:[{linked_meter_id:meter,meter_hint:'1234'}]}});
  if(path.endsWith('/manual-reading'))return route.fulfill({json:{items:[{id:'r',reading_kwh:'1.000000',recorded_at:'2025-01-01T00:00:00Z',source:'manual'}],next_cursor:null,manual_entry_available:true}});
  if(path.endsWith('/users/me/live'))return route.fulfill({status:503,json:{}});
  return route.fulfill({json:{items:[],value:{},devices:[],allowed_actions:[],authorized_context:{role:'homeowner'}}});
 });
 await page.goto('/dashboard/homeowner');await expect(page.getByText('Connect your home.')).toBeVisible();
 await expect(page.getByRole('region',{name:'Real power instrument',exact:true})).toHaveCount(0);
 await page.getByText('Manual meter records',{exact:true}).click();await expect(page.getByText('1.000000 kWh')).toBeVisible();await expect(page.getByText('not automatically measured',{exact:false})).toBeVisible();
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
});
test('current-only declaration shows one honest absence notice and no fabricated channels',async({page})=>{
 await page.addInitScript(()=>localStorage.setItem('smartclamp_token','test-token'));const now=new Date().toISOString();
 await page.route('**/api/v1/**',route=>{const path=new URL(route.request().url()).pathname;
  if(path.endsWith('/users/me/live'))return route.fulfill({status:503,json:{}});
  return route.fulfill({json:{items:[],value:{},authorized_context:{role:'homeowner'},allowed_actions:[],usage_history:[],electrical_history:[],devices:[{id:meter,capabilities:['metering'],channel_manifest:{channels:{current_a:{range:[0,10]}}},measurement:{value:null,quality:'valid',observed_at:now},electrical:{current_a:2,clock_quality:'trusted'},relay:{observed:null},wallet:null}]}});
 });
 await page.goto('/dashboard/homeowner');await expect(page.getByText('The current device declaration does not include',{exact:false})).toHaveCount(1);
 await expect(page.getByText('The current device declaration does not include',{exact:false})).toContainText('voltage');
 await expect(page.getByRole('region',{name:'Current instrument',exact:true})).toBeVisible();
 await expect(page.getByRole('region',{name:'Voltage instrument',exact:true})).toHaveCount(0);
 await expect(page.getByRole('region',{name:'Real power instrument',exact:true})).toHaveCount(0);
});
