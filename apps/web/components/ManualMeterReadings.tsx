"use client";
import { useEffect, useRef, useState } from "react";
import { apiFetch } from "@/lib/api";

type Meter = { linked_meter_id: string; meter_hint: string };
type Reading = { id: string; reading_kwh: string; recorded_at: string; created_at: string; source: string };
export default function ManualMeterReadings() {
  const [meters,setMeters]=useState<Meter[]>([]),[selected,setSelected]=useState(''),[loading,setLoading]=useState(true);
  const [reading,setReading]=useState(''),[when,setWhen]=useState(''),[busy,setBusy]=useState(false);
  const [items,setItems]=useState<Reading[]>([]),[next,setNext]=useState<string|null>(null),[cursors,setCursors]=useState<(string|null)[]>([null]),[pageIndex,setPageIndex]=useState(0),[entryAvailable,setEntryAvailable]=useState(false),[historyLoading,setHistoryLoading]=useState(false);
  const [error,setError]=useState(''),[historyError,setHistoryError]=useState(''),[notice,setNotice]=useState(''),[revision,setRevision]=useState(0);
  const requestKey=useRef<string|null>(null),saveAbort=useRef<AbortController|null>(null),historyAbort=useRef<AbortController|null>(null);
  const [sessionRevision,setSessionRevision]=useState(0);
  useEffect(()=>{const changedSession=()=>{historyAbort.current?.abort();saveAbort.current?.abort();saveAbort.current=null;requestKey.current=null;setBusy(false);setReading('');setWhen('');setMeters([]);setSelected('');setItems([]);setNext(null);setCursors([null]);setPageIndex(0);setEntryAvailable(false);setError('');setHistoryError('');setNotice('');setLoading(true);setSessionRevision(n=>n+1);};window.addEventListener('smartclamp:session-updated',changedSession);return()=>{window.removeEventListener('smartclamp:session-updated',changedSession);saveAbort.current?.abort();historyAbort.current?.abort();};},[]);
  useEffect(()=>{let active=true;const controller=new AbortController();apiFetch('/wallets',{signal:controller.signal}).then(data=>{if(!active)return;const own=data.items.filter((m:any)=>m.linked_meter_id);setMeters(own);setSelected(own[0]?.linked_meter_id||'');}).catch(e=>{if(active)setError(e.message||'Could not load meters.');}).finally(()=>{if(active)setLoading(false);});return()=>{active=false;controller.abort();};},[sessionRevision]);
  useEffect(()=>{if(!selected)return;const controller=new AbortController();historyAbort.current=controller;setItems([]);setNext(null);setEntryAvailable(false);setHistoryError('');setHistoryLoading(true);
    apiFetch(`/meters/${selected}/manual-reading${cursors[pageIndex]?'?cursor='+encodeURIComponent(cursors[pageIndex]!):''}`,{signal:controller.signal}).then(data=>{if(!controller.signal.aborted){setItems(data.items);setNext(data.next_cursor||null);setEntryAvailable(data.manual_entry_available===true);}}).catch(e=>{if(!controller.signal.aborted)setHistoryError(e.message||'Could not load readings.');}).finally(()=>{if(!controller.signal.aborted)setHistoryLoading(false);});return()=>controller.abort();},[selected,revision,cursors,pageIndex]);
  function changed(){requestKey.current=null;setNotice('');}
  async function save(e:React.FormEvent){e.preventDefault();if(busy||!selected||!entryAvailable)return;const date=new Date(when);if(!Number.isFinite(date.getTime())||date.getTime()>Date.now()){setError('Choose a valid observation time that is not in the future.');return;}
    setBusy(true);setError('');setNotice('');if(!requestKey.current)requestKey.current=crypto.randomUUID();
    const controller=new AbortController();saveAbort.current=controller;
    try{await apiFetch(`/meters/${selected}/manual-reading`,{method:'POST',signal:controller.signal,headers:{'Idempotency-Key':requestKey.current},body:JSON.stringify({reading_kwh:reading,recorded_at:date.toISOString()})});if(controller.signal.aborted)return;requestKey.current=null;setReading('');setWhen('');setNotice('Manual reading saved. It is not independently verified.');setCursors([null]);setPageIndex(0);setRevision(n=>n+1);}
    catch(err){if(!controller.signal.aborted)setError(err instanceof Error?err.message:'Unable to save. Retry the same entry to recover an uncertain result.');}
    finally{if(saveAbort.current===controller){saveAbort.current=null;setBusy(false);}}
  }
  return <section aria-labelledby="manual-meter-heading"><h2 id="manual-meter-heading">Manual meter readings</h2><p>Record the cumulative number you read on your linked meter. Entries are customer-entered, not automatically measured, independently verified or a live balance. No usage or bill is calculated from them.</p>
    <p>Photo attachments and inclusion in disputes or reports are not yet available. If saving fails with an uncertain outcome, retry the unchanged entry before editing or leaving this page.</p>
    {error&&<p className="error-panel" role="alert">{error}</p>}{notice&&<p role="status">{notice}</p>}
    {loading?<p role="status">Loading linked meters…</p>:!meters.length&&!error?<section className="card"><h2>No linked meter available</h2><a href="/meters/link" className="btn btn-secondary">Link a meter account</a></section>:!meters.length?null:<>
      <section className="card"><h2>Record a reading</h2>
      <label>Meter<select className="input" value={selected} disabled={busy} onChange={e=>{setEntryAvailable(false);setItems([]);setNext(null);setCursors([null]);setPageIndex(0);setSelected(e.target.value);changed();setError('');}}>{meters.map(m=><option key={m.linked_meter_id} value={m.linked_meter_id}>Meter ending {m.meter_hint}</option>)}</select></label>
      {!historyLoading&&!historyError&&!entryAvailable&&<p>Manual entry is unavailable while an optical reader is paired. Existing entries remain visible below.</p>}
      {entryAvailable&&<form className="resource-form" onSubmit={save}>
        <p>Use up to 12 whole digits and 6 decimal places, with a dot as the decimal separator.</p><label>Cumulative reading (kWh)<input className="input" inputMode="decimal" required pattern="[0-9]{1,12}([.][0-9]{1,6})?" value={reading} disabled={busy} onChange={e=>{setReading(e.target.value);changed();}} /></label>
        <label>When you read the meter (your local time)<input className="input" type="datetime-local" required value={when} disabled={busy} onChange={e=>{setWhen(e.target.value);changed();}} /></label>
        <button className="btn btn-primary" disabled={busy}>{busy?'Saving…':'Save manual reading'}</button>
      </form>}</section>
      <section className="card" aria-labelledby="manual-history-heading"><h2 id="manual-history-heading">Manual reading history</h2>
        {historyError&&<p role="alert">{historyError}</p>}{historyLoading?<p role="status">Loading readings…</p>:!historyError&&!items.length?<p>No manual readings recorded for this meter.</p>:<ul>{items.map(item=><li key={item.id}><strong>{item.reading_kwh} kWh</strong> · manual · observed {new Date(item.recorded_at).toLocaleString('en-NG',{timeZone:'Africa/Lagos'})} (Lagos)</li>)}</ul>}
        <p>Page {pageIndex+1}. Only this page is shown; access is checked again for each page.</p>
        <div className="resource-actions" aria-label="Manual reading pagination"><button type="button" className="btn btn-secondary" disabled={historyLoading||pageIndex===0} onClick={()=>setPageIndex(n=>n-1)}>Newer readings</button><button type="button" className="btn btn-secondary" disabled={historyLoading||!!historyError||!next} onClick={()=>{if(next){setCursors(c=>[...c.slice(0,pageIndex+1),next]);setPageIndex(n=>n+1);}}}>Older readings</button>
        <button type="button" className="btn btn-secondary" disabled={historyLoading} onClick={()=>{setCursors([null]);setPageIndex(0);setRevision(n=>n+1);}}>Refresh readings</button></div>
      </section>
    </>}
  </section>;
}
