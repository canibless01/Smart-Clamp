'use client';
import {useEffect,useState} from 'react';
import {apiFetch} from '@/lib/api';
import FormCheckRow from './FormCheckRow';
import ShortId,{shortReference} from './ShortId';
export default function ReportSchedule({devices}:{devices:any[]}){
 const eligible=devices.filter(device=>device.access?.can_issue_report);
 const [selected,setSelected]=useState(''),[data,setData]=useState<any>(null),[enabled,setEnabled]=useState(false),[error,setError]=useState(''),[busy,setBusy]=useState(false),[refresh,setRefresh]=useState(0),[message,setMessage]=useState('');
 const id=eligible.some(device=>device.id===selected)?selected:eligible[0]?.id;
 useEffect(()=>{if(!id)return;const controller=new AbortController();setData(null);setError('');setMessage('');apiFetch(`/devices/${id}/report-schedule`,{signal:controller.signal}).then(result=>{if(!controller.signal.aborted){setData(result);setEnabled(result.schedule.enabled);}}).catch(e=>{if(!controller.signal.aborted)setError(e.message);});return()=>controller.abort();},[id,refresh]);
 if(!eligible.length)return null;
 const errors:Record<string,string>={scope_changed:'Ownership or residence changed. Review this device and enable a new schedule if appropriate.',report_resident_scope:'This period includes a different or incomplete residency. Start a new schedule for a full month.',report_signing_unavailable:'Report generation is temporarily unavailable. Your schedule is saved, but no report has been marked complete.',profile_required:'Complete your account profile before scheduling reports.',not_found:'Your access to this device changed. Review your devices before continuing.'};
 const date=(value:string|null)=>value?new Date(value).toLocaleString('en-NG',{timeZone:'Africa/Lagos'}):'—';
 return <section className="card" style={{marginTop:24}} aria-labelledby="monthly-report-heading"><h2 id="monthly-report-heading">Monthly private summaries</h2><p>Get a signed summary at Lagos month-end. Your first summary starts when you opt in; later summaries cover the full calendar month. This does not share your measurements publicly. Optional email and push use your separate notification preferences.</p>
  <p><a className="text-link" href="#report-now">Need a report now? Choose a completed period above.</a></p>
  <label>Summary device<select className="input" value={id} disabled={busy} onChange={e=>setSelected(e.target.value)}>{eligible.map(device=><option key={device.id} value={device.id}>{device.name||device.room_label||'SmartClamp'} · {shortReference(device.id)}</option>)}</select></label><p>Device reference: <ShortId value={id}/></p>
  {error&&<p role="alert">{error}</p>}{message&&<p role="status">{message}</p>}
  {!data&&!error&&<p role="status">Loading report schedule…</p>}
  {data&&<form className="resource-form" onSubmit={async event=>{event.preventDefault();setBusy(true);setError('');setMessage('');try{const result=await apiFetch(`/devices/${id}/report-schedule`,{method:'POST',body:JSON.stringify({enabled,expected_version:data.schedule.version})});setData(result);setEnabled(result.schedule.enabled);setMessage(result.schedule.enabled?'Monthly summaries enabled. No report is claimed until the worker completes it.':'Monthly summaries disabled. Previously issued reports are retained.');}catch(e){setError(e instanceof Error?e.message:'Unable to save report schedule.');}finally{setBusy(false);}}}>
    <FormCheckRow><input type="checkbox" checked={enabled} disabled={busy} onChange={e=>setEnabled(e.target.checked)}/><span>Generate monthly private summaries for this device</span></FormCheckRow>
    <p>Saved schedule: {data.schedule.enabled?'On':'Off'}. {data.schedule.enabled?<>Next report covers {date(data.schedule.period_start)} to {date(data.schedule.next_period_end)} (Lagos, end exclusive).</>:'No new reports are scheduled.'}</p>
    <p>Last summary generated: {date(data.schedule.last_completed_at)}. {data.schedule.last_error&&(errors[data.schedule.last_error]||'Report generation has not completed. Your previous reports remain available; refresh or contact support.')}</p>
    {data.schedule.last_report_id&&<a className="text-link" href={`/reports?report=${encodeURIComponent(data.schedule.last_report_id)}`}>Open last completed summary</a>}
    <p className="quiet-note">Enabling starts from now, not earlier residents’ history. The first month is labelled as partial. Ownership or residence changes pause the schedule. Missing measurements remain unknown.</p>
    <div className="resource-actions"><button className="btn btn-primary" disabled={busy}>{busy?'Saving…':'Save monthly schedule'}</button><button type="button" className="btn btn-secondary" disabled={busy} onClick={()=>setRefresh(value=>value+1)}>Refresh schedule</button><a className="text-link" href="/settings">Notification preferences</a></div>
  </form>}
  {!data&&error&&<button type="button" className="btn btn-secondary" onClick={()=>setRefresh(value=>value+1)}>Retry schedule</button>}
 </section>;
}
