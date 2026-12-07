"use client";
import {useEffect,useState} from 'react';
import {apiFetch,formatKwh} from '@/lib/api';
export default function CalendarHistory({deviceId}:{deviceId:string}){
 const [data,setData]=useState<any>(null),[error,setError]=useState(''),[period,setPeriod]=useState<'daily'|'monthly'>('daily');
 useEffect(()=>{const c=new AbortController();setData(null);setError('');apiFetch(`/devices/${deviceId}/history-summary`,{signal:c.signal}).then(v=>{if(c.signal.aborted)return;if(!Array.isArray(v?.daily)||!Array.isArray(v?.monthly)){setError('Calendar history is unavailable.');return;}setData(v);}).catch(e=>{if(!c.signal.aborted)setError(e instanceof Error?e.message:'Calendar history is unavailable.');});return()=>c.abort();},[deviceId]);
 return <section className="card" aria-labelledby="calendar-history-heading"><h2 id="calendar-history-heading">Recorded calendar history</h2><p>Completed Lagos days and months only; incomplete coverage is not a full-period total.</p>
 <div className="resource-actions"><button type="button" className="btn btn-secondary" aria-pressed={period==='daily'} onClick={()=>setPeriod('daily')}>Days</button><button type="button" className="btn btn-secondary" aria-pressed={period==='monthly'} onClick={()=>setPeriod('monthly')}>Months</button></div>
 {error?<p role="alert">{error}</p>:!data?<p role="status">Loading calendar history…</p>:<><div className="table-wrap"><table><thead><tr><th>Period start (Lagos)</th><th>Recorded usage</th><th>Measured coverage</th></tr></thead><tbody>{data[period].map((row:any)=><tr key={row.period_start}><td data-label="Period start (Lagos)">{new Date(row.period_start).toLocaleDateString('en-NG',{timeZone:'Africa/Lagos',day:'numeric',month:'short',year:'numeric'})}</td><td data-label="Recorded usage">{row.measured_mwh==null?'—':formatKwh(row.measured_mwh)}</td><td data-label="Measured coverage">{row.coverage==null?'Unknown':`${(100*row.coverage).toFixed(1)}%`}{row.overlapping_intervals?' · conflicting intervals':''}</td></tr>)}</tbody></table></div>
 <p>{data.observed_peak?`Highest recorded power sample in the last seven completed days: ${data.observed_peak.real_power_mw/1000} W, ${new Date(data.observed_peak.occurred_at_ms).toLocaleString('en-NG',{timeZone:'Africa/Lagos'})} (Lagos).`:'No eligible recorded power sample in the last seven completed days.'}</p><p>{data.qualification}</p></>}
 </section>;
}
