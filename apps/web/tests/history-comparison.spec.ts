import {test,expect} from '@playwright/test';
import {historyWindow,eventHistoryHref} from '../lib/history-window';
const id='00000000-0000-4000-8000-000000000001',at=Date.parse('2026-12-04T10:00:00Z');
test('UI contract: measured comparison shows partial coverage and event links load exact bounded device readings',async({page})=>{
 const requests:string[]=[];const period={period_start:'2026-11-27T10:00:00Z',period_end:'2026-12-04T10:00:00Z',measured_mwh:1234567,covered_ms:30000,unknown_ms:604770000,coverage:30000/604800000,intervals:1,overlapping_intervals:false};
 await page.addInitScript(()=>localStorage.setItem('smartclamp_token','ui-contract-token'));
 await page.route('**/api/v1/**',async route=>{const u=new URL(route.request().url());requests.push(u.pathname+u.search);let data:any={authorized_context:{id,role:'homeowner'},devices:[{id,profile:'house_full',capabilities:['metering']}],allowed_actions:[]};
 if(u.pathname.endsWith('/live'))return route.fulfill({status:200,contentType:'text/event-stream',body:'event: snapshot\ndata: '+JSON.stringify({context:data,notifications:[{id:'event-1',channel:'in_app',template_key:'device.voltage',created_at:'2026-12-04T10:01:00Z',payload:{alert_type:'over_voltage',device_id:id,observed_at:'2026-12-04T10:00:00Z',message:'Voltage above the advisory band.'}}]})+'\n\n'});
 if(u.pathname.endsWith('/alerts'))data={items:[{id:'event-1',channel:'in_app',template_key:'device.voltage',created_at:'2026-12-04T10:01:00Z',payload:{alert_type:'over_voltage',device_id:id,observed_at:'2026-12-04T10:00:00Z',message:'Voltage above the advisory band.'}}]};
 else if(u.pathname.endsWith('/usage-comparison'))data={current:period,previous:{...period,measured_mwh:null,covered_ms:0,unknown_ms:604800000,coverage:0,intervals:0},complete_comparison:false,difference_mwh:null,limitations:['Missing intervals are unknown, not zero.']};
 else if(u.pathname.endsWith('/events'))data={items:[],next_cursor:null};
 else if(u.pathname.endsWith('/supply-history'))return route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({message:'No voltage sensor is declared in this UI fixture.'})});
 else if(u.pathname.endsWith('/preferences'))data={value:{}};
 await route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(data)});});
 await page.goto('/alerts');const link=page.getByRole('link',{name:'View readings around this event',exact:true});await expect(link).toBeVisible();await expect(link).toHaveAttribute('href',`/history?device=${id}&from_ms=${at-300000}&to_ms=${at+300001}`);await link.click();await expect(page.getByText('Selected window:',{exact:false})).toBeVisible();await expect.poll(()=>requests.some(s=>s.includes('/events?')&&s.includes('from_ms='+String(at-300000))&&s.includes('to_ms='+String(at+300001)))).toBe(true);
 const comparison=page.getByRole('region',{name:'Compare measured usage',exact:true});await expect(comparison).toBeVisible();await expect(comparison.getByText('1.235 kWh',{exact:true})).toBeVisible();await expect(comparison.getByText('—',{exact:true})).toBeVisible();await expect(comparison.getByText('Coverage is incomplete.',{exact:false})).toBeVisible();await comparison.getByLabel('Usage comparison period',{exact:true}).selectOption('30');await expect.poll(()=>requests.some(s=>s.endsWith('/usage-comparison?days=30'))).toBe(true);
 await comparison.getByText('Comparison sources and exact values',{exact:true}).click();await expect(comparison.getByRole('cell',{name:'1234567',exact:true})).toBeVisible();await expect(comparison.getByRole('cell',{name:'Unknown',exact:true})).toBeVisible();
 for(const width of [390,768,1440]){await page.setViewportSize({width,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);}
});

test('UI contract: routine notices use mark read and invalid event times never link to readings',async({page})=>{
 await page.addInitScript(()=>localStorage.setItem('smartclamp_token','ui-contract-token'));
 await page.route('**/api/v1/**',async route=>{const url=route.request().url();await route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(url.endsWith('/alerts')?{items:[{id:'routine',channel:'in_app',created_at:'2026-12-04T10:00:00Z',payload:{alert_type:'relay_changed',device_id:id,observed_at:'invalid',message:'Recorded relay receipt.'}}]}:url.endsWith('/preferences')?{value:{}}:{authorized_context:{id,role:'homeowner'},devices:[{id}],allowed_actions:[]})});});
 await page.goto('/alerts');await expect(page.getByRole('button',{name:'Mark read',exact:true})).toBeVisible();await expect(page.getByRole('button',{name:'Remind me in 15 min',exact:true})).toHaveCount(0);await expect(page.getByRole('link',{name:'View readings around this event',exact:true})).toHaveCount(0);
});

test('history windows reject invalid references, duplicate bounds and unbounded event ranges',async()=>{
 expect(historyWindow(new URLSearchParams({device:id,from_ms:'0',to_ms:'600001'}))).toEqual({deviceId:id,from_ms:0,to_ms:600001});
 for(const q of [new URLSearchParams({device:'not-a-device',from_ms:'0',to_ms:'100'}),new URLSearchParams({device:id,from_ms:'100',to_ms:'100'}),new URLSearchParams({device:id,from_ms:'0',to_ms:String(32*86400000)}),new URLSearchParams(`device=${id}&from_ms=0&from_ms=1&to_ms=100`)])expect(historyWindow(q)).toBeNull();
 expect(eventHistoryHref(id,'invalid')).toBeNull();expect(eventHistoryHref('javascript:alert(1)','2026-12-04T10:00:00Z')).toBeNull();expect(eventHistoryHref(id,'1960-01-01T00:00:00Z')).toBeNull();
});
