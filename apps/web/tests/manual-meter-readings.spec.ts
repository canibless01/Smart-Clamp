import {test,expect} from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
const meter='00000000-0000-4000-8000-000000000001';
for(const width of [390,768,1440]) test(`manual meter record and safe retry at ${width}px`,async({page})=>{
 await page.setViewportSize({width,height:844});await page.addInitScript(()=>localStorage.setItem('smartclamp_token','ui-contract-token'));
 let calls=0;const keys:string[]=[];
 await page.route('**/api/v1/**',async route=>{
  const req=route.request(),url=new URL(req.url());
  if(url.pathname.endsWith('/wallets'))return route.fulfill({json:{items:[{linked_meter_id:meter,meter_hint:'1234'}]}});
  if(url.pathname.endsWith('/manual-reading')&&req.method()==='POST'){
   keys.push(req.headers()['idempotency-key']);calls++;
   expect(req.postDataJSON().reading_kwh).toBe('0.000001');
   return calls===1?route.fulfill({status:503,json:{message:'Outcome uncertain. Retry this entry.'}}):route.fulfill({status:201,json:{id:'reading',status:'recorded',source:'manual'}});
  }
  if(url.pathname.endsWith('/manual-reading'))return route.fulfill({json:{items:calls>1?[{id:'reading',reading_kwh:'0.000001',recorded_at:'2025-01-01T00:00:00Z',created_at:'2025-01-01T00:00:00Z',source:'manual'}]:[],older_readings_not_shown:false,manual_entry_available:true}});
  return route.fulfill({json:{items:[],value:{},devices:[],allowed_actions:[],authorized_context:{role:'homeowner'}}});
 });
 await page.goto('/meters/readings');
 await expect(page.getByText('No manual readings recorded for this meter.')).toBeVisible();
 await page.getByLabel('Cumulative reading (kWh)').fill('0.000001');
 await page.getByLabel('When you read the meter (your local time)').fill('2025-01-01T01:00');
 await page.getByRole('button',{name:'Save manual reading'}).click();await expect(page.locator('.error-panel')).toContainText('Outcome uncertain');
 await page.getByRole('button',{name:'Save manual reading'}).click();await expect(page.getByText('Manual reading saved. It is not independently verified.')).toBeVisible();
 expect(keys[0]).toBeTruthy();expect(keys[1]).toBe(keys[0]);
 await expect(page.getByRole('region',{name:'Manual reading history'})).toContainText('0.000001 kWh · manual');
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 const results=await new AxeBuilder({page}).include('main').analyze();expect(results.violations.filter(v=>['serious','critical'].includes(v.impact||''))).toEqual([]);
});
test('paired reader blocks manual entry without hiding previous manual records',async({page})=>{
 await page.addInitScript(()=>localStorage.setItem('smartclamp_token','ui-contract-token'));
 await page.route('**/api/v1/**',route=>{const path=new URL(route.request().url()).pathname;
  if(path.endsWith('/wallets'))return route.fulfill({json:{items:[{linked_meter_id:meter,meter_hint:'1234'}]}});
  if(path.endsWith('/manual-reading'))return route.fulfill({json:{items:[{id:'old',reading_kwh:'2.000000',recorded_at:'2025-01-01T00:00:00Z',source:'manual'}],older_readings_not_shown:false,manual_entry_available:false}});
  return route.fulfill({json:{items:[],value:{},devices:[],allowed_actions:[],authorized_context:{role:'homeowner'}}});
 });
 await page.goto('/meters/readings');await expect(page.getByText('Manual entry is unavailable while an optical reader is paired.',{exact:false})).toBeVisible();
 await expect(page.getByRole('button',{name:'Save manual reading'})).toHaveCount(0);await expect(page.getByText('2.000000 kWh')).toBeVisible();
});
test('manual history pages and clears private state when session changes',async({page})=>{
 await page.addInitScript(()=>localStorage.setItem('smartclamp_token','ui-contract-token'));let revoked=false;
 await page.route('**/api/v1/**',route=>{const url=new URL(route.request().url());
  if(url.pathname.endsWith('/wallets'))return route.fulfill(revoked?{status:403,json:{message:'Access revoked'}}:{json:{items:[{linked_meter_id:meter,meter_hint:'1234'}]}});
  if(url.pathname.endsWith('/manual-reading'))return route.fulfill({json:{items:[{id:'r',reading_kwh:url.searchParams.has('cursor')?'8.000000':'9.000000',recorded_at:'2025-01-01T00:00:00Z',source:'manual'}],next_cursor:url.searchParams.has('cursor')?null:'next',manual_entry_available:true}});
  return route.fulfill({json:{items:[],value:{},devices:[],allowed_actions:[],authorized_context:{role:'homeowner'}}});
 });
 await page.goto('/meters/readings');await expect(page.getByText('9.000000 kWh')).toBeVisible();await page.getByRole('button',{name:'Older readings'}).click();await expect(page.getByText('8.000000 kWh')).toBeVisible();await page.getByRole('button',{name:'Newer readings'}).click();await expect(page.getByText('9.000000 kWh')).toBeVisible();
 revoked=true;await page.evaluate(()=>window.dispatchEvent(new Event('smartclamp:session-updated')));await expect(page.getByText('9.000000 kWh')).toHaveCount(0);await expect(page.getByText('Access revoked')).toBeVisible();
});
test('meter-only history includes manual records in the usage workspace',async({page})=>{
 await page.addInitScript(()=>localStorage.setItem('smartclamp_token','ui-contract-token'));
 await page.route('**/api/v1/**',route=>{const path=new URL(route.request().url()).pathname;
  if(path.endsWith('/wallets'))return route.fulfill({json:{items:[{linked_meter_id:meter,meter_hint:'1234'}]}});
  if(path.endsWith('/manual-reading'))return route.fulfill({json:{items:[{id:'r',reading_kwh:'7.000000',recorded_at:'2025-01-01T00:00:00Z',source:'manual'}],next_cursor:null,manual_entry_available:true}});
  return route.fulfill({json:{items:[],value:{},devices:[],allowed_actions:[],authorized_context:{role:'homeowner'}}});
 });
 await page.goto('/history');await expect(page.getByText('No device measurements yet.')).toBeVisible();await expect(page.getByText('7.000000 kWh')).toBeVisible();await expect(page.getByText('No usage or bill is calculated from them.',{exact:false})).toBeVisible();
});
