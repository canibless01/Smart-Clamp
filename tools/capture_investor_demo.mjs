// Actual browser captures of the isolated /demo route. Never publishes or seeds production.
import {createRequire} from 'node:module';
import {mkdir,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
const require=createRequire(new URL('../apps/web/package.json',import.meta.url));
const {chromium}=require('playwright');
const folder=fileURLToPath(new URL('../docs/investor-demo/screenshots/',import.meta.url));
await mkdir(folder,{recursive:true});
const browser=await chromium.launch({...(process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH?{executablePath:process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH}:{}),args:['--no-sandbox']});
const page=await browser.newPage({viewport:{width:1440,height:900},reducedMotion:'reduce'});
const origin=process.env.UI_BASE_URL||'http://127.0.0.1:3000';
const shots=[];
async function reset(width=1440){await page.setViewportSize({width,height:width===390?844:900});await page.goto(origin+'/demo');await page.evaluate(()=>document.fonts.ready);await page.getByRole('region',{name:'Voltage instrument',exact:true}).waitFor();}
async function shot(file,title){await page.screenshot({path:folder+file,type:'jpeg',quality:84,fullPage:true});shots.push({file,title,captured_at:new Date().toISOString(),viewport:page.viewportSize(),source:'Actual isolated-QA /demo browser capture; no real charges or hardware operation'});}
try{
 await reset();await shot('01-monitoring.jpg','Voltage, current and power arc gauges; room power and credit fuel bar');
 await page.getByRole('combobox',{name:'Supply scenario',exact:true}).selectOption('outage');await shot('02-no-supply.jpg','Supply lost: grid availability stays separate from relay position');
 await page.getByRole('combobox',{name:'Supply scenario',exact:true}).selectOption('low');await shot('03-low-voltage.jpg','Low-voltage warning and isolated simulated protection');
 await page.getByRole('combobox',{name:'Supply scenario',exact:true}).selectOption('high');await shot('04-high-voltage.jpg','High-voltage warning and isolated simulated protection');
 await reset();await page.getByRole('combobox',{name:'Workspace',exact:true}).selectOption('landlord');await page.getByRole('button',{name:'Rooms & usage',exact:true}).click();await shot('05-room-monitoring.jpg','Landlord room-load monitoring without tenant spending or switching rights');
 await reset();await page.getByRole('button',{name:'Buy electricity',exact:true}).click();await page.getByRole('button',{name:'Buy units',exact:true}).click();await shot('06-tenant-purchase.jpg','Individual purchase simulation and its room-specific receipt');
 await page.getByRole('checkbox',{name:'Allocate this joint purchase across rooms',exact:true}).check();await shot('07-joint-purchase-concept.jpg','Optional new-purchase allocation walkthrough; isolated sample credit only');
 await reset();await page.getByRole('button',{name:'Power control',exact:true}).click();await page.getByRole('switch',{name:'Room power',exact:true}).click();await shot('08-power-control.jpg','Pending switching request waits for explicit isolated QA feedback');
 await reset(390);await shot('09-monitoring-mobile.jpg','Mobile instruments with readable numerals and a sample-credit fuel bar');
 await writeFile(folder+'captures.json',JSON.stringify(shots,null,2)+'\n');
 const html='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SmartClamp instrument demo review</title><style>body{margin:0;background:#f5f8f2;color:#234b3d;font:16px system-ui}main{max-width:1440px;margin:auto;padding:24px}article{margin:28px 0;padding:20px;background:white;border:1px solid #dce5d6;border-radius:16px}img{width:100%;height:auto;display:block}a{color:inherit}</style><main><h1>SmartClamp instrument demo — 4 December 2026</h1><p>Actual browser screenshots. Isolated QA sample data; no real charges or device actions. Open the current frontend’s /demo route for the interactive version.</p>'+shots.map(s=>'<article><h2>'+s.title+'</h2><a href="screenshots/'+s.file+'"><img loading="lazy" src="screenshots/'+s.file+'" alt="'+s.title+'"></a></article>').join('')+'</main></html>';
 await writeFile(fileURLToPath(new URL('../docs/investor-demo/gallery.html',import.meta.url)),html);console.log('Captured '+shots.length+' current instrument-demo states.');
}finally{await browser.close();}
