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
 if(event.alertType!=='low_credit'&&event.alertType!=='credit_empty')return [];
 const device=devices.find(item=>item.id===details.device_id),wallet=device?.wallet;
 if(device?.access?.can_view_finances!==true||typeof wallet?.id!=='string'||!uuid.test(wallet.id))return [];
 const actions=[{label:'Buy units',href:'/billing?wallet='+encodeURIComponent(wallet.id)}];
 if(device.access?.can_control===true&&Array.isArray(device.capabilities)&&device.capabilities.includes('relay'))actions.push({label:'Set a usage budget',href:'/devices/'+encodeURIComponent(device.id)+'/automation'});
 return actions;
}
