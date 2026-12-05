import {test,expect} from '@playwright/test';
test('UI contract: room monitoring refreshes from the server without losing focus and clears revoked data',async({page})=>{
 const id='00000000-0000-4000-8000-000000000001';let requests=0,blocked=false;
 await page.clock.install();await page.addInitScript(()=>localStorage.setItem('smartclamp_token','ui-contract-token'));
 await page.route('**/api/v1/**',async route=>{const u=new URL(route.request().url());if(u.pathname.endsWith('/buildings/'+id+'/rooms')){requests++;return route.fulfill({status:blocked?403:200,contentType:'application/json',body:JSON.stringify(blocked?{code:'forbidden',message:'Building access was revoked.'}:{items:[]})});}
 if(u.pathname.endsWith('/users/me/context'))return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify({authorized_context:{id,role:'landlord'},devices:[]})});
 return route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({message:'Unavailable in this room-refresh fixture.'})});});
 await page.goto('/dashboard/landlord/buildings/'+id+'/rooms');const room=page.getByLabel('Room name',{exact:true});await expect(room).toBeVisible();await room.fill('Unsubmitted room name');const initial=requests;await page.clock.fastForward(15000);await expect.poll(()=>requests).toBe(initial+1);await expect(room).toHaveValue('Unsubmitted room name');await expect(room).toBeFocused();
 await page.evaluate(()=>Object.defineProperty(document,'visibilityState',{configurable:true,get:()=> 'hidden'}));const beforeHidden=requests;await page.clock.fastForward(30000);expect(requests).toBe(beforeHidden);
 blocked=true;await page.evaluate(()=>{Object.defineProperty(document,'visibilityState',{configurable:true,get:()=> 'visible'});document.dispatchEvent(new Event('visibilitychange'));});await expect(page.getByRole('alert').filter({hasText:'Building access was revoked.'})).toBeVisible();await expect(page.getByLabel('Room name',{exact:true})).toHaveCount(0);
});
