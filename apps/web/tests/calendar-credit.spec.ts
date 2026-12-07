import {test,expect} from '@playwright/test';
const id='00000000-0000-4000-8000-000000000001';
const period={period_start:'2026-12-01T00:00:00+01:00',period_end:'2026-12-02T00:00:00+01:00',measured_mwh:1000000,coverage:.5,covered_ms:43200000,unknown_ms:43200000,period_ms:86400000,overlapping_intervals:false,intervals:1};
test('calendar data is labelled as recorded with coverage and unknown peak',async({page})=>{
 await page.addInitScript(()=>localStorage.setItem('smartclamp_token','ui-contract-token'));
 await page.route('**/api/v1/**',async route=>{const path=new URL(route.request().url()).pathname;let data:any={authorized_context:{id,role:'homeowner'},devices:[{id,profile:'house_full',capabilities:['metering']}],allowed_actions:[]};
 if(path.endsWith('/live'))return route.fulfill({status:503,json:{}});
 if(path.endsWith('/supply-history'))return route.fulfill({status:503,json:{message:'No voltage data'}});
 if(path.endsWith('/history-summary'))data={daily:[period],monthly:[{...period,measured_mwh:null,coverage:null,overlapping_intervals:true}],observed_peak:null,qualification:'Missing and boundary-crossing time remains unknown.'};
 else if(path.endsWith('/usage-comparison'))data={current:period,previous:period,complete_comparison:false,difference_mwh:null,limitations:[]};
 else if(path.endsWith('/events')||path.endsWith('/alerts'))data={items:[],next_cursor:null};
 else if(path.endsWith('/preferences'))data={value:{}};
 await route.fulfill({json:data});});
 await page.goto('/history');const region=page.getByRole('region',{name:'Recorded calendar history'});await expect(region.getByText('50.0%')).toBeVisible();await expect(region).toContainText('No eligible recorded power sample');await region.getByRole('button',{name:'Months'}).click();await expect(region).toContainText('Unknown · conflicting intervals');await expect(region).toContainText('Missing and boundary-crossing time remains unknown.');
 for(const width of [390,768,1440]){await page.setViewportSize({width,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);}
});
test('credit estimate remains unavailable without policy and is not loaded for a viewer',async({page})=>{
 let financial=true,requests=0;
 await page.addInitScript(()=>localStorage.setItem('smartclamp_token','ui-contract-token'));
 await page.route('**/api/v1/**',async route=>{const path=new URL(route.request().url()).pathname;if(path.endsWith('/live'))return route.fulfill({status:503,json:{}});if(path.endsWith('/credit-estimate')){requests++;return route.fulfill({json:{days_remaining:null,reason:'policy_unconfigured',period:null,qualification:'This is not a cutoff prediction.'}});}
 const wallet=financial?{id,available:0,reserved:0,available_mwh:0,unit:'kobo',ledger_version:1,updated_at:'2026-12-05T00:00:00Z'}:null;
 const data={authorized_context:{id,role:'homeowner'},allowed_actions:[],usage_history:[],electrical_history:[],devices:[{id,role:'house_full',capabilities:['metering'],connectivity:'stale',supply_state:'unknown',measurement:{value:null},electrical:{},relay:{observed:null},wallet,access:{can_view_finances:financial}}]};return route.fulfill({json:path.endsWith('/alerts')?{items:[]}:path.endsWith('/preferences')?{value:{}}:data});});
 await page.goto('/dashboard/homeowner');await page.getByText('Estimate credit duration').click();await expect(page.getByText('Estimate rules have not been configured.')).toBeVisible();await expect(page.getByText('This is not a cutoff prediction.')).toBeVisible();expect(requests).toBeGreaterThan(0);for(const width of [390,768,1440]){await page.setViewportSize({width,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);}
 const before=requests;
 financial=false;await page.getByRole('button',{name:'Refresh',exact:true}).click();await expect(page.getByText('Estimate credit duration')).toHaveCount(0);expect(requests).toBe(before);
});
