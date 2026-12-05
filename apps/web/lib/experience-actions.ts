import {eventHistoryHref} from './history-window';
import type {ExperienceEvent} from './experience-events';
export type ExperienceAction={label:string;href:string};
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
/** Navigation hints only. Destination APIs independently recheck current authority. */
export function experienceActions(event:ExperienceEvent,devices:any[]):ExperienceAction[]{
 if(event.source!=='recorded')return [];
 const details=event.details||{};
 if(['payment.allocation_review','payment.allocation_proposal','payment.allocation_resolved'].includes(String(details.template_key)))return [{label:'Review allocation',href:'/billing/reviews'}];
 if(details.template_key==='payment.shared_credit')return [{label:'View your credited share',href:'/billing#shared-purchase-receipts'}];
 if(details.template_key==='report.monthly_ready'&&typeof details.report_id==='string'&&uuid.test(details.report_id))return [{label:'Open summary',href:'/reports?report='+encodeURIComponent(details.report_id)}];
 if(['under_voltage','over_voltage','over_current','under_current','supply_lost','supply_restored','relay_changed','tamper'].includes(event.alertType)){
  const href=devices.some(item=>item.id===details.device_id)?eventHistoryHref(details.device_id,details.observed_at):null;
  const actions=href?[{label:'View readings around this event',href}]:[];
  const resident=devices.find(item=>item.id===details.device_id);
  if(event.alertType!=='relay_changed'&&resident?.access?.can_control===true&&typeof details.device_id==='string'&&uuid.test(details.device_id))actions.push({label:'Review appliance guidance',href:'/settings/appliances?'+new URLSearchParams({device:details.device_id,event:event.alertType})});
  return actions;
 }
 if(event.alertType!=='low_credit'&&event.alertType!=='credit_empty')return [];
 const device=devices.find(item=>item.id===details.device_id),wallet=device?.wallet;
 if(device?.access?.can_view_finances!==true||typeof wallet?.id!=='string'||!uuid.test(wallet.id))return [];
 const actions=[{label:'Buy units',href:'/billing?wallet='+encodeURIComponent(wallet.id)}];
 if(device.access?.can_control===true&&Array.isArray(device.capabilities)&&device.capabilities.includes('relay'))actions.push({label:'Set a usage budget',href:'/devices/'+encodeURIComponent(device.id)+'/automation'});
 return actions;
}
