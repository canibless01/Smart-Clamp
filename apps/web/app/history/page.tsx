"use client";
import ManualMeterReadings from "@/components/ManualMeterReadings";
import {historyWindow,type HistoryWindow} from "@/lib/history-window";
import {historyChannels} from "@/lib/history-channels";
import UsageComparison from "@/components/UsageComparison";
import CalendarHistory from "@/components/CalendarHistory";
import SupplyHistory from "@/components/SupplyHistory";
import {useWorkspaceLive} from "@/components/WorkspaceLiveProvider";
import {ElectricalTrends} from '@/components/EnergyInstruments';
import { useState, useEffect } from "react";
import RecordWorkspace, { RecordTable } from "@/components/RecordWorkspace";
import { apiFetch, formatKwh } from "@/lib/api";
function Readings({ id,manifest,initialRange={} }: { id: string;manifest:unknown;initialRange?:{from_ms?:number;to_ms?:number} }) {
  const live=useWorkspaceLive(),observation=live.snapshot?.context.devices?.find((device:any)=>device.id===id)?.measurement;
  const [items,setItems]=useState<any[]>([]),[error,setError]=useState(''),[loading,setLoading]=useState(true);
  const [start,setStart]=useState(''),[end,setEnd]=useState(''),[range,setRange]=useState<{from_ms?:number;to_ms?:number}>(initialRange);
  const [cursors,setCursors]=useState<(string|null)[]>([null]),[pageIndex,setPageIndex]=useState(0),[next,setNext]=useState<string|null>(null),[refresh,setRefresh]=useState(0);
  const changeKey=pageIndex===0&&range.from_ms===undefined&&observation?String(observation.observed_at)+'|'+String(observation.value)+'|'+String(observation.quality):'';
  const cursor=cursors[pageIndex],channelView=historyChannels(manifest,items);
  useEffect(()=>{
    const controller=new AbortController();setLoading(true);setError('');
    const query=new URLSearchParams({limit:'100'});
    if(cursor)query.set('cursor',cursor);
    if(range.from_ms!==undefined){query.set('from_ms',String(range.from_ms));query.set('to_ms',String(range.to_ms));}
    apiFetch(`/devices/${id}/events?${query}`,{signal:controller.signal}).then(data=>{if(!controller.signal.aborted){setItems(data.items);setNext(data.next_cursor);}}).catch(e=>{if(!controller.signal.aborted)setError(e.message);}).finally(()=>{if(!controller.signal.aborted)setLoading(false);});
    return()=>controller.abort();
  },[id,cursor,range,refresh,changeKey]);
  function apply(event:React.FormEvent){
    event.preventDefault();const from=Date.parse(start+'T00:00:00+01:00'),to=Date.parse(end+'T00:00:00+01:00');
    if(!Number.isFinite(from)||!Number.isFinite(to)||from>=to){setError('Choose a start date before the exclusive end date.');return;}
    setCursors([null]);setPageIndex(0);setRange({from_ms:from,to_ms:to});
  }
  return <section className="card history-readings" aria-labelledby="measurement-history-heading">
    <h2 id="measurement-history-heading">Electrical readings</h2>
    {range.from_ms!==undefined&&<p role="status">Selected window: {new Date(range.from_ms).toLocaleString('en-NG',{timeZone:'Africa/Lagos'})} – {new Date(range.to_ms!).toLocaleString('en-NG',{timeZone:'Africa/Lagos'})} (Lagos, end exclusive). Access is checked again when loading readings.</p>}
    <form className="form-grid" onSubmit={apply}>
      <label>From date (Lagos)<input className="input" type="date" required value={start} onChange={e=>setStart(e.target.value)}/></label>
      <label>Until date (exclusive, Lagos)<input className="input" type="date" required value={end} onChange={e=>setEnd(e.target.value)}/></label>
      <div className="resource-actions"><button className="btn btn-secondary" disabled={loading}>Apply dates</button><button type="button" className="btn btn-secondary" disabled={loading} onClick={()=>{setStart('');setEnd('');setCursors([null]);setPageIndex(0);setRange({});}}>Latest readings</button></div>
    </form>
    {error&&<p role="alert">{error}</p>}
    {loading?<p role="status">Loading measurements…</p>:!error&&<>
      {channelView.metrics.length>0?<ElectricalTrends key={id+':'+(cursor??'first')+':'+String(range.from_ms)} zoomable metrics={channelView.metrics} samples={items.filter(r=>r.occurred_at_ms!=null).slice().reverse().map(r=>({at:r.occurred_at_ms,voltage:r.quality==='valid'&&r.clock_quality==='trusted'&&r.voltage_mv!=null?r.voltage_mv/1000:null,current:r.quality==='valid'&&r.clock_quality==='trusted'&&r.current_ma!=null?r.current_ma/1000:null,power:r.quality==='valid'&&r.clock_quality==='trusted'&&r.real_power_mw!=null?r.real_power_mw/1000:null}))}/>:<p>No electrical trend channels are declared or recorded on this page.</p>}
      <details className="instrument-data"><summary>Measurement records</summary><RecordTable items={items} columns={[
        {key:'occurred_at_ms',label:'Time (Lagos)',render:r=>r.occurred_at_ms==null?'Unknown':new Date(r.occurred_at_ms).toLocaleString('en-NG',{timeZone:'Africa/Lagos'})},
        ...(channelView.fields.includes('voltage_mv')?[{key:'voltage_mv',label:'Voltage',render:(r:any)=>r.voltage_mv==null?'Unavailable':`${r.voltage_mv/1000} V`}]:[]),
        ...(channelView.fields.includes('current_ma')?[{key:'current_ma',label:'Current',render:(r:any)=>r.current_ma==null?'Unavailable':`${r.current_ma/1000} A`}]:[]),
        ...(channelView.fields.includes('real_power_mw')?[{key:'real_power_mw',label:'Measured power',render:(r:any)=>r.real_power_mw==null?'Unavailable':`${r.real_power_mw/1000} W`}]:[]),
        ...(channelView.fields.includes('import_mwh')?[{key:'import_mwh',label:'Cumulative import',render:(r:any)=>r.import_mwh==null?'Unavailable':formatKwh(r.import_mwh)}]:[]),
        {key:'quality',label:'Quality'},{key:'clock_quality',label:'Clock confidence'}
      ]}/></details>
      <p role="status">Page {pageIndex+1} · {items.length} observations. Charts show this page only. Cumulative counters are not period totals; missing intervals remain unknown.{range.from_ms!==undefined?' Records with unknown timestamps cannot be assigned to these dates.':''}</p>
    </>}
    <div className="resource-actions" aria-label="Measurement pagination">
      <button type="button" className="btn btn-secondary" disabled={loading||pageIndex===0} onClick={()=>setPageIndex(i=>i-1)}>Newer records</button>
      <button type="button" className="btn btn-secondary" disabled={loading||!!error||!next} onClick={()=>{if(next){setCursors(current=>[...current.slice(0,pageIndex+1),next]);setPageIndex(i=>i+1);}}}>Older records</button>
      <button type="button" className="btn btn-secondary" disabled={loading} onClick={()=>{setCursors([null]);setPageIndex(0);setRefresh(v=>v+1);}}>Refresh first page</button>
    </div>
  </section>;
}
export default function Page() {
  const [selected, setSelected] = useState("");
  const [linkedWindow,setLinkedWindow]=useState<HistoryWindow|null>(null),[windowReady,setWindowReady]=useState(false);
  useEffect(()=>{const parsed=historyWindow(new URLSearchParams(window.location.search));setLinkedWindow(parsed);if(parsed)setSelected(parsed.deviceId);setWindowReady(true);},[]);
  return (
    <RecordWorkspace
      title="Usage history"
      description="Measurements received from your linked devices, within your authorized occupancy."
      endpoint="/users/me/context"
    >
      {(data) => {
        const chosen=data.devices.find((d:any)=>d.id===selected)??data.devices[0];
        const chosenId=chosen?.id,channels=historyChannels(chosen?.channel_manifest,[]);
        return data.devices.length ? (
          <>
            <label>
              SmartClamp
              <select
                className="input"
                value={chosenId}
                onChange={(e) => setSelected(e.target.value)}
              >
                {data.devices.map((d: any) => (
                  <option key={d.id} value={d.id}>
                    {d.role} · {d.id}
                  </option>
                ))}
              </select>
            </label>
            {!channels.known?<p className="quiet-note">This device has not supplied a channel declaration. Unavailable values do not establish which sensors are fitted.</p>:channels.missing.length>0&&<p className="quiet-note">The latest device declaration does not include {channels.missing.join(', ')}. Earlier readings may come from a different configuration; a declaration does not prove calibration or present operation.</p>}
            <SupplyHistory deviceId={chosenId}/>
            <UsageComparison deviceId={chosenId}/>
            <CalendarHistory key={chosenId} deviceId={chosenId}/>
            {windowReady&&<Readings key={chosenId} id={chosenId} manifest={chosen?.channel_manifest} initialRange={linkedWindow&&linkedWindow.deviceId===chosenId?{from_ms:linkedWindow.from_ms,to_ms:linkedWindow.to_ms}:{}} />}
            <ManualMeterReadings />
            <div className="resource-actions"><a className="btn btn-secondary" href="/reports">Create a signed report or CSV export</a></div>
          </>
        ) : (
          <>
          <ManualMeterReadings />
          <div className="workspace-empty">
            <h2>No device measurements yet.</h2>
            <a className="btn btn-primary" href="/devices/link">
              Link SmartClamp
            </a>
          </div>
          </>
        )
      }}
    </RecordWorkspace>
  );
}
