import {test,expect} from '@playwright/test';
test('UI contract: resident can inspect paged shared-access activity without device or URL secrets',async({page})=>{
 const id='00000000-0000-4000-8000-000000000001',requests:string[]=[];
 await page.addInitScript(()=>localStorage.setItem('smartclamp_token','ui-contract-token'));
 await page.route('**/api/v1/**',async route=>{const u=new URL(route.request().url());requests.push(u.pathname+u.search);let data:any;
 if(u.pathname.endsWith('/viewer-access'))data={items:u.searchParams.has('before_id')?[{id:1,full_name:'Family account',created_at:'2026-12-03T10:00:00Z',route:'/api/v1/users/me/live',method:'GET'}]:[{id:2,full_name:'Guest account',created_at:'2026-12-04T10:00:00Z',route:'/api/v1/devices/<device_id>/events',method:'GET'}],next_cursor:u.searchParams.has('before_id')?null:'2',qualification:'Committed requests, not a count of human views.'};
 else if(u.pathname.endsWith('/viewers'))data={items:[]};
 else if(u.pathname.endsWith('/devices/'+id))data={id,profile:'house_full',capabilities:['metering'],install_state:'provisioned',calibration_status:'uncalibrated',last_seen_at:null,can_manage_viewers:true};
 else if(u.pathname.endsWith('/users/me/context'))data={authorized_context:{id,role:'homeowner'},devices:[]};
 else if(u.pathname.endsWith('/alerts'))data={items:[]};
 else if(u.pathname.endsWith('/preferences'))data={value:{}};
 else return route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({message:'Unavailable in this isolated UI contract fixture.'})});
 await route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(data)});});
 await page.goto('/devices/'+id);const panel=page.getByRole('region',{name:'Shared-access activity',exact:true});await expect(panel).toBeVisible();await expect(panel.getByText('Guest account',{exact:true})).toBeVisible();await expect(panel.getByText('Measurement history',{exact:true})).toBeVisible();await panel.getByRole('button',{name:'Older access records',exact:true}).click();await expect(panel.getByText('Family account',{exact:true})).toBeVisible();await expect(panel.getByText('Live workspace',{exact:true})).toBeVisible();await expect(panel.getByRole('button',{name:'Older access records',exact:true})).toBeDisabled();expect(requests.some(s=>s.endsWith('/viewer-access?before_id=2'))).toBe(true);
 for(const width of [390,768,1440]){await page.setViewportSize({width,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);}
 await panel.getByRole('button',{name:'Refresh access history',exact:true}).click();await expect(panel.getByText('Guest account',{exact:true})).toBeVisible();
});
