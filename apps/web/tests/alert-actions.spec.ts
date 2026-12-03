import {test,expect} from '@playwright/test';
import fs from 'node:fs';
import {experienceActions} from '../lib/experience-actions';
import {recordedEvent} from '../lib/experience-events';
const file=process.env.SMARTCLAMP_BROWSER_FIXTURE;
test('real scoped wallet: empty-credit action selects the right wallet and a stale target requires a fresh choice',async({page})=>{
 test.skip(!file,'Requires --actions isolated fixture');const f=JSON.parse(fs.readFileSync(file!,'utf8'));test.skip(!f.action_owner,'Requires --actions fixture');
 await page.goto('/login');await page.getByLabel('Phone number').fill(f.action_owner.phone);await page.getByLabel('Password',{exact:true}).fill(f.action_owner.password);await page.getByRole('button',{name:'Log in',exact:true}).click();await expect(page).toHaveURL(/dashboard/);
 await page.goto('/alerts');await expect(page.getByRole('link',{name:'Buy units',exact:true})).toBeVisible();await expect(page.getByRole('link',{name:'Set a usage budget',exact:true})).toHaveAttribute('href',`/devices/${f.action_device_id}/automation`);
 await page.getByRole('link',{name:'Buy units',exact:true}).click();await expect(page.getByRole('combobox',{name:'Payment destination',exact:true})).toHaveValue(f.action_wallet_id);
 await page.goto('/billing?wallet=00000000-0000-4000-8000-000000000000');await expect(page.getByRole('heading',{name:'Choose your payment destination',exact:true})).toBeVisible();await expect(page.getByRole('button',{name:'Get itemized quote',exact:true})).toHaveCount(0);
 await page.getByRole('combobox',{name:'Payment destination',exact:true}).selectOption(f.action_first_wallet_id);await expect(page.getByRole('button',{name:'Get itemized quote',exact:true})).toBeVisible();await expect(page.getByRole('combobox',{name:'Payment destination',exact:true})).toHaveValue(f.action_first_wallet_id);
 for(const width of [390,768,1440]){await page.setViewportSize({width,height:900});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy();}
});
test('real private report: completion notification leads directly to its authenticated summary',async({page})=>{
 test.skip(!file,'Requires --reports fixture');const f=JSON.parse(fs.readFileSync(file!,'utf8'));test.skip(!f.report_owner,'Requires --reports fixture');
 await page.goto('/login');await page.getByLabel('Phone number').fill(f.report_owner.phone);await page.getByLabel('Password',{exact:true}).fill(f.report_owner.password);await page.getByRole('button',{name:'Log in',exact:true}).click();await expect(page).toHaveURL(/dashboard/);
 await page.goto('/alerts');await expect(page.getByRole('link',{name:'Open summary',exact:true})).toHaveAttribute('href',`/reports?report=${f.scheduled_report_id}`);await page.getByRole('link',{name:'Open summary',exact:true}).click();await expect(page.getByRole('heading',{name:'Issued monthly measurement summary',exact:true})).toBeVisible();
});

test('action guards: read-only and monitoring-only scopes never gain unsupported controls',()=>{
 const device='11111111-1111-4111-8111-111111111111',wallet='22222222-2222-4222-8222-222222222222';
 const event=recordedEvent({id:'notice',template_key:'wallet.zero',created_at:'2026-12-03T00:00:00Z',payload:{alert_type:'credit_empty',device_id:device}});
 const target={id:device,wallet:{id:wallet},access:{can_view_finances:false,can_control:true},capabilities:['relay']};
 expect(experienceActions(event,[target])).toEqual([]);
 expect(experienceActions(event,[{...target,access:{can_view_finances:true,can_control:false}}]).map(action=>action.label)).toEqual(['Buy units']);
 expect(experienceActions(event,[{...target,access:{can_view_finances:true,can_control:true},capabilities:['metering']}]).map(action=>action.label)).toEqual(['Buy units']);
 expect(experienceActions({...event,source:'isolated_qa'},[{...target,access:{can_view_finances:true,can_control:true}}])).toEqual([]);
 const malformed=recordedEvent({id:'bad',template_key:'report.monthly_ready',created_at:'2026-12-03T00:00:00Z',payload:{report_id:'https://untrusted.example'}});expect(experienceActions(malformed,[])).toEqual([]);
});
