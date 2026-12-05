// Real browser screenshots of the isolated product walkthrough. No DOM restyling or synthetic screenshots.
import {createRequire} from 'node:module';
import {mkdir,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
const require=createRequire(new URL('../apps/web/package.json',import.meta.url)),{chromium,expect}=require('@playwright/test');
const folder=fileURLToPath(new URL('../docs/pitch/2026-12-05/',import.meta.url));await mkdir(folder+'screenshots/',{recursive:true});
const browser=await chromium.launch({executablePath:process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH||undefined,args:['--no-sandbox']});
const page=await browser.newPage({viewport:{width:1440,height:2400},deviceScaleFactor:2,reducedMotion:'reduce'}),origin=process.env.UI_BASE_URL||'http://127.0.0.1:3100';
const slides=[];
async function reset(mobile=false){await page.setViewportSize(mobile?{width:390,height:844}:{width:1440,height:2400});await page.goto(origin+'/demo');await page.evaluate(()=>document.fonts.ready);await page.getByRole('region',{name:'Voltage instrument',exact:true}).waitFor();}
async function quiet(){const toast=page.locator('.experience-toast');if(await toast.count()){const acknowledge=toast.getByRole('button',{name:'Acknowledge',exact:true}),dismiss=toast.getByRole('button',{name:'Dismiss',exact:true});if(await acknowledge.count())await acknowledge.click();else if(await dismiss.count())await dismiss.click();await toast.waitFor({state:'detached'});}}
async function capture(name,selectors){await page.evaluate(()=>window.scrollTo(0,0));const boxes=[];for(const selector of selectors){const box=await page.locator(selector).boundingBox();if(!box)throw Error('Missing capture region: '+selector);boxes.push(box);}const x=Math.floor(Math.min(...boxes.map(b=>b.x))),y=Math.floor(Math.min(...boxes.map(b=>b.y))),right=Math.ceil(Math.max(...boxes.map(b=>b.x+b.width))),bottom=Math.ceil(Math.max(...boxes.map(b=>b.y+b.height)));const file='screenshots/'+name+'.png';await page.screenshot({path:folder+file,clip:{x,y,width:right-x,height:bottom-y},animations:'disabled'});return file;}
function slide(title,caption,images,labels=[]){slides.push({title,caption,images,labels});}
try{
 await reset();await page.locator('.demo-sidebar a').first().screenshot({path:folder+'screenshots/brand.png'});
 slide('Power and credit, within reach','The daily actions come first: room power, remaining units and a direct top-up action.',[await capture('01-daily-controls',['.demo-priority','.demo-main > .supply-flow'])]);
 slide('See the electrical picture','Voltage, current and real-power instruments sit alongside their recorded trends.',[await capture('02-electrical-monitoring',['.demo-gauge-row','.demo-main > .electrical-trends'])]);
 await page.getByRole('combobox',{name:'Supply scenario',exact:true}).selectOption('outage');await quiet();
 slide('Know when supply is absent','Grid availability and relay position stay separate: an ON switch does not prove incoming supply.',[await capture('03-supply-absent',['.demo-state','.demo-priority','.demo-main > .supply-flow'])]);
 await page.getByRole('combobox',{name:'Supply scenario',exact:true}).selectOption('low');await quiet();const low=await capture('04a-low-voltage',['.demo-gauge-row']);
 await page.getByRole('combobox',{name:'Supply scenario',exact:true}).selectOption('high');await quiet();const high=await capture('04b-high-voltage',['.demo-gauge-row']);
 slide('Make voltage warnings visible','The walkthrough illustrates low and high voltage. Production protection limits require installation-specific configuration.',[low,high],['Low-voltage scenario','High-voltage scenario']);
 await reset();await page.getByRole('button',{name:'Buy electricity',exact:true}).click();await page.getByRole('button',{name:'Buy units',exact:true}).click();await expect(page.locator('[aria-label="Purchase history"]')).toContainText('kWh');await quiet();
 slide('Buy units for your own room','A tenant purchase credits the selected room; sharing a central meter does not require buying together.',[await capture('05-individual-purchase',['.demo-main > section.card'])]);
 await page.getByRole('checkbox',{name:'Allocate this joint purchase across rooms',exact:true}).check();await page.getByRole('button',{name:'Buy units',exact:true}).click();await quiet();
 slide('Share a new purchase when needed','Optional joint allocation divides the new purchase across rooms without moving existing balances.',[await capture('06-joint-allocation',['.demo-main > section.card'])]);
 await reset();await page.getByRole('combobox',{name:'Workspace',exact:true}).selectOption('landlord');await page.getByRole('button',{name:'Rooms & usage',exact:true}).click();
 slide('Monitor the building room by room','The landlord view compares room measurements without taking over tenant wallets or power controls.',[await capture('07-landlord-rooms',['.demo-main > section.card'])]);
 await reset();await page.getByRole('button',{name:'Power control',exact:true}).click();await page.getByRole('switch',{name:'Room power',exact:true}).click();const pending=await capture('08a-control-pending',['.qa-receipt-actions','.demo-notice','.demo-main > section.card']);
 await page.getByRole('button',{name:'Inject feedback',exact:true}).click();await quiet();const confirmed=await capture('08b-control-feedback',['.demo-notice','.demo-main > section.card']);
 slide('Power requests stay pending','The walkthrough keeps the previous relay state while a request is waiting for feedback.',[pending]);
 slide('Feedback changes the displayed state','This screen uses explicit isolated-QA feedback; it is not a signed physical-device receipt.',[confirmed]);
 await reset(true);await page.getByRole('navigation',{name:'Mobile workspace navigation',exact:true}).waitFor();await page.screenshot({path:folder+'screenshots/09a-mobile-actions.png',animations:'disabled'});await page.locator('.demo-gauge-row').scrollIntoViewIfNeeded();await page.screenshot({path:folder+'screenshots/09b-mobile-instruments.png',animations:'disabled'});
 slide('The same journey on mobile','Bottom navigation keeps daily actions available while users move between controls and measurements.',['screenshots/09a-mobile-actions.png','screenshots/09b-mobile-instruments.png'],['Daily actions','Measurements']);
 await writeFile(folder+'captures.json',JSON.stringify({date:'2026-12-05',source_commit:execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim(),route:'/demo',source:'Actual local browser screenshots; isolated QA sample data; no real charges or hardware actions.',slides},null,2)+'\n');
 console.log('Captured '+slides.length+' pitch pages in '+folder);
}finally{await browser.close();}
