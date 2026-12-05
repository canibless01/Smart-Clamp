import {test,expect} from '@playwright/test';
import {weeklyWindows,dayWindows,scheduleRow,scheduleMinute,repeatWeeklyWindow} from '../lib/schedule-preview';
const id='00000000-0000-4000-8000-000000000001';
test('weekly preview preserves overnight boundaries and rejects conflicting drafts',()=>{
 const windows=weeklyWindows([{startDay:0,startTime:'22:00',endDay:1,endTime:'06:00'},{startDay:6,startTime:'20:00',endDay:7,endTime:'00:00'}]);
 expect(dayWindows(windows,0)).toEqual([{start:1320,end:1440}]);expect(dayWindows(windows,1)).toEqual([{start:0,end:360}]);expect(dayWindows(windows,6)).toEqual([{start:1200,end:1440}]);expect(windows.reduce((n,w)=>n+w.end-w.start,0)).toBe(720);
 const daily=repeatWeeklyWindow({startDay:0,startTime:'22:00',endDay:1,endTime:'06:00'},[0,1,2,3,4,5,6]);expect(daily).toHaveLength(8);expect(daily.reduce((n,w)=>n+w.end-w.start,0)).toBe(56*60);expect(dayWindows(daily,0)).toEqual([{start:0,end:360},{start:1320,end:1440}]);
 expect(scheduleRow({start:9840,end:10080})).toEqual({startDay:6,startTime:'20:00',endDay:7,endTime:'00:00'});
 expect(()=>weeklyWindows([{startDay:0,startTime:'07:00',endDay:0,endTime:'20:00'},{startDay:0,startTime:'08:00',endDay:0,endTime:'09:00'}])).toThrow(/overlap/);expect(()=>scheduleMinute(0,'24:01')).toThrow();expect(()=>weeklyWindows([{startDay:6,startTime:'20:00',endDay:7,endTime:'00:01'}])).toThrow();
});
test('UI contract: customer template is a visual draft and never sends or confirms a device policy',async({page})=>{
 const posts:string[]=[];const template={id:'overnight',name:'Overnight example',description:'Editable example','windows':[{start:1320,end:1800}]};
 await page.addInitScript(()=>localStorage.setItem('smartclamp_token','ui-contract-token'));
 await page.route('**/api/v1/**',async route=>{const url=route.request().url();if(route.request().method()==='POST')posts.push(url);let data:any={authorized_context:{id,role:'homeowner'},devices:[],allowed_actions:[]};
 if(url.endsWith('/automation'))data={version:0,id:null,status:'not_configured',settings:{daily_mwh:0,monthly_mwh:0,extra_daily_mwh:0,extra_day:0,schedule_enabled:false,allowed_windows:[]},can_configure:true,can_disable:false,receipt:null,schedule_templates:[template],schedule_template_source:{source:'rule',version:3},physical_switching_confirmed:false};
 else if(url.endsWith('/devices/'+id))data={id,profile:'house_full',capabilities:['metering','relay']};else if(url.endsWith('/alerts'))data={items:[]};else if(url.endsWith('/preferences'))data={value:{}};
 await route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(data)});});
 await page.goto('/devices/'+id+'/automation');await page.getByRole('combobox',{name:'Start from a schedule template',exact:true}).selectOption('overnight');await expect(page.getByText('Overnight example loaded as a draft.',{exact:false})).toBeVisible();
 const preview=page.getByRole('region',{name:'Weekly schedule preview',exact:true});await expect(preview.getByRole('img',{name:'Monday: 22:00–24:00',exact:true})).toBeVisible();await expect(preview.getByRole('img',{name:'Tuesday: 00:00–06:00',exact:true})).toBeVisible();await expect(preview.getByText('Draft allowed time: 8 h per week.',{exact:false})).toBeVisible();await expect(page.getByText('not configured',{exact:true})).toBeVisible();expect(posts).toEqual([]);
 await page.getByLabel('Start time',{exact:true}).fill('23:00');await expect(preview.getByText('Draft allowed time: 7 h per week.',{exact:false})).toBeVisible();expect(posts).toEqual([]);
 await page.getByRole('button',{name:'Repeat daily',exact:true}).click();await expect(preview.getByText('Draft allowed time: 49 h per week.',{exact:false})).toBeVisible();expect(posts).toEqual([]);
 for(const width of [390,768,1440]){await page.setViewportSize({width,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);}
});

test('UI contract: administrator edits and publishes structured templates without JSON entry',async({page})=>{
 let published:any=null;let version=0;let value:any[]=[];
 const definition={key:'automation.schedule_templates',kind:'schedule_templates',label:'Approved weekly schedule templates',scopes:['global'],resolved:{value:[],configured_value:[],source:'default',version:0}};
 await page.addInitScript(()=>localStorage.setItem('smartclamp_token','ui-contract-token'));
 await page.route('**/api/v1/**',async route=>{const u=new URL(route.request().url());let data:any={authorized_context:{id,role:'internal_superadmin'},devices:[]};
 if(u.pathname.endsWith('/ops/settings/automation.schedule_templates')){
  if(route.request().method()==='POST'){published=route.request().postDataJSON();value=published.value;version++;data={id,version};}
  else data={latest_version:version,history:version?[{id,version,value,effective_from:'2020-01-01T00:00:00Z',reason:'Reviewed QA template.'}]:[],resolved:{value,configured_value:value,source:version?'rule':'default',version}};
 }else if(u.pathname.endsWith('/ops/settings'))data={items:[{key:'features.automation',kind:'bool',label:'Budget/schedule rollout',scopes:['global'],resolved:{value:false,source:'default',version:0}},definition],can_edit:true};else if(u.pathname.endsWith('/alerts'))data={items:[]};else if(u.pathname.endsWith('/preferences'))data={value:{}};
 await route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(data)});});
 await page.goto('/ops/settings');await page.getByRole('combobox',{name:/^Setting/}).selectOption('automation.schedule_templates');await page.getByRole('button',{name:'Load selected scope',exact:true}).click();await page.getByRole('button',{name:'Add schedule template',exact:true}).click();await page.getByLabel('Template identifier',{exact:true}).fill('monday_evening');await page.getByLabel('Template name',{exact:true}).fill('Monday evening');await page.getByLabel('Template description',{exact:true}).fill('An editable starting point.');await page.getByRole('button',{name:'Add allowed window',exact:true}).click();await page.getByLabel('Start time',{exact:true}).fill('18:00');await page.getByLabel('End time',{exact:true}).fill('22:00');
 await page.getByLabel('Reason for this reviewed change',{exact:true}).fill('Reviewed hours for this isolated UI test.');await page.getByRole('button',{name:'Publish reviewed setting',exact:true}).click();await expect(page.getByText('A new audited version was published.',{exact:true})).toBeVisible();expect(published.value).toEqual([{id:'monday_evening',name:'Monday evening',description:'An editable starting point.',windows:[{start:1080,end:1320}]}]);
 for(const width of [390,768,1440]){await page.setViewportSize({width,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);}
});
