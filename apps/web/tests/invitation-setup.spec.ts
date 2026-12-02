import {test,expect} from '@playwright/test';
import fs from 'node:fs';
const file=process.env.SMARTCLAMP_BROWSER_FIXTURE;
async function invitation(page:any,f:any){
 const headers={'Idempotency-Key':crypto.randomUUID(),Authorization:`Bearer ${f.owner.token}`};
 const building=await page.request.post('/api/v1/buildings',{headers,data:{name:`Invitation QA ${Date.now()}`,address:'Isolated QA only',meter_type:'with_meter'}});expect(building.status()).toBe(201);
 const room=await page.request.post(`/api/v1/buildings/${(await building.json()).building_id}/rooms`,{headers,data:{label:'New tenant room'}});expect(room.status()).toBe(201);
 const response=await page.request.post(`/api/v1/rooms/${(await room.json()).room_id}/invitations`,{headers,data:{}});expect(response.status()).toBe(201);return (await response.json()).invite_link;
}
test('real auth/database: invited signup stays tenant and explicitly joins after consent',async({page})=>{
 test.skip(!file,'Requires isolated Auth/API');const f=JSON.parse(fs.readFileSync(file!,'utf8'));
 await page.goto(await invitation(page,f));await expect(page).toHaveURL(/\/join$/);await page.getByRole('link',{name:'Create a tenant account',exact:true}).click();
 await expect(page.getByText('Joining a room · tenant setup.',{exact:false})).toBeVisible();await expect(page.getByRole('group',{name:'Choose your setup'})).toHaveCount(0);
 await page.getByLabel('Full name').fill('Invited QA tenant');await page.getByLabel('Phone number or email').fill(`invited-browser-${Date.now()}@example.test`);await page.getByLabel('Password',{exact:true}).fill('QA-browser-invitation-42');await page.getByRole('checkbox').check();await page.getByRole('button',{name:'Create my account',exact:true}).click();
 await expect(page).toHaveURL(/\/join$/);await expect(page.getByRole('button',{name:'Join my room',exact:true})).toBeVisible();await expect(page.getByText('You have joined your room.',{exact:true})).toHaveCount(0);
 await page.getByRole('button',{name:'Join my room',exact:true}).click();await expect(page.getByText('You have joined your room.',{exact:true})).toBeVisible();await page.getByRole('link',{name:'Open my dashboard',exact:true}).click();await expect(page).toHaveURL(/dashboard\/tenant/);
});
test('real external identity: invited profile completion keeps tenant setup and returns to join',async({page})=>{
 test.skip(!file,'Requires isolated Auth/API');const f=JSON.parse(fs.readFileSync(file!,'utf8'));test.skip(!f.pending_email,'Requires unprofiled external identity');
 await page.goto(await invitation(page,f));await page.getByRole('link',{name:'Log in',exact:true}).last().click();await page.getByLabel('Phone number').fill(f.pending_email.email);await page.getByLabel('Password',{exact:true}).fill(f.pending_email.password);await page.getByRole('button',{name:'Log in',exact:true}).click();
 await expect(page).toHaveURL(/account\/complete-profile/);await expect(page.getByText('Joining a room · tenant setup.',{exact:false})).toBeVisible();await expect(page.getByLabel('Your setup')).toHaveCount(0);
 await page.getByLabel('Full name').fill('External invited QA');await page.getByRole('checkbox').check();await page.getByRole('button',{name:'Complete my profile',exact:true}).click();await expect(page).toHaveURL(/\/join$/);await page.getByRole('button',{name:'Join my room',exact:true}).click();await expect(page.getByText('You have joined your room.',{exact:true})).toBeVisible();
 for(const width of [390,768,1440]){await page.setViewportSize({width,height:900});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy();}
});
