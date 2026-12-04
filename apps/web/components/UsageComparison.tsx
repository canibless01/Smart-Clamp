"use client";
import {useEffect,useState,useId} from 'react';
import {apiFetch,formatKwh} from '@/lib/api';
export default function UsageComparison({deviceId}:{deviceId:string}){
 const periodId=useId();
 const [days,setDays]=useState('7'),[data,setData]=useState<any>(null),[error,setError]=useState('');
 useEffect(()=>{const controller=new AbortController();setData(null);setError('');void apiFetch(`/devices/${deviceId}/usage-comparison?days=${days}`,{signal:controller.signal}).then(value=>{if(!controller.signal.aborted)setData(value);}).catch(e=>{if(!controller.signal.aborted)setError(e.message);});return()=>controller.abort();},[deviceId,days]);
 const periods=data?[{label:'Current period',value:data.current},{label:'Previous equal period',value:data.previous}]:[];
 const maximum=Math.max(1,...periods.map(p=>p.value.measured_mwh??0));
 return <section className="card" aria-labelledby="usage-comparison-heading"><div className="section-heading"><h2 id="usage-comparison-heading">Compare measured usage</h2><div><label htmlFor={periodId}>Usage comparison period</label><select id={periodId} className="input" value={days} onChange={e=>setDays(e.target.value)}><option value="1">Past 24 hours</option><option value="7">Past 7 days</option><option value="30">Past 30 days</option></select></div></div>
 {error?<p role="alert">{error}</p>:!data?<p role="status">Loading measured usage…</p>:<>
 <div className="room-load-list">{periods.map(({label,value})=><div className="room-load-row" key={label}><div className="room-load-label"><strong>{label}</strong><span>{value.measured_mwh===null?'—':formatKwh(value.measured_mwh)}</span></div><div className={'room-load-track '+(value.measured_mwh===null?'is-missing':'')} role="img" aria-label={label+': '+(value.measured_mwh===null?'measured usage unavailable':formatKwh(value.measured_mwh)+' received measured usage')}>{value.measured_mwh!==null&&<span style={{width:100*value.measured_mwh/maximum+'%'}}/>}</div><p>{value.coverage===null?'Coverage unavailable':(value.coverage*100).toFixed(1)+'% measured coverage'} · {value.intervals} recorded intervals{value.overlapping_intervals?' · Conflicting intervals need investigation':''}</p></div>)}</div>
 <p role="status">{data.complete_comparison?'Whole-period change: '+formatKwh(data.difference_mwh):'Coverage is incomplete. A whole-period increase or decrease cannot be confirmed.'}</p>
 <details className="instrument-data"><summary>Comparison sources and exact values</summary><p>{data.limitations.join(' ')}</p><div className="table-wrap"><table><thead><tr><th>Period (Lagos)</th><th>Received usage (mWh)</th><th>Covered time (ms)</th><th>Unknown time (ms)</th></tr></thead><tbody>{periods.map(({label,value})=><tr key={label}><td data-label="Period (Lagos)">{label}: {new Date(value.period_start).toLocaleString('en-NG',{timeZone:'Africa/Lagos'})} – {new Date(value.period_end).toLocaleString('en-NG',{timeZone:'Africa/Lagos'})}</td><td data-label="Received usage (mWh)">{value.measured_mwh??'Unknown'}</td><td data-label="Covered time (ms)">{value.covered_ms??'Unknown'}</td><td data-label="Unknown time (ms)">{value.unknown_ms??'Unknown'}</td></tr>)}</tbody></table></div></details>
 </>}
 </section>;
}
