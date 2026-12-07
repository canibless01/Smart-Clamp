"use client";
import {useEffect,useRef,useState} from 'react';
import {apiFetch} from '@/lib/api';
import {hasSession} from '@/lib/session';
import ShortId from '@/components/ShortId';

type Device = {id:string;role:string};
export default function ConnectionDeviceCheck(){
 const [devices,setDevices]=useState<Device[]>([]),[chosen,setChosen]=useState(''),[checked,setChecked]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const [last,setLast]=useState<string|null>(null),[detailLoaded,setDetailLoaded]=useState(false);
 const current=useRef<AbortController|null>(null);
 function clear(){current.current?.abort();current.current=null;setDevices([]);setChosen('');setLast(null);setDetailLoaded(false);setBusy(false);setChecked(false);setError('');}
 useEffect(()=>{window.addEventListener('smartclamp:session-updated',clear);return()=>{window.removeEventListener('smartclamp:session-updated',clear);current.current?.abort();};},[]);
 async function loadDevices(){
  if(!hasSession()){clear();setError('Log in to check devices available to your account.');return;}
  current.current?.abort();const controller=new AbortController();current.current=controller;setBusy(true);setError('');setDevices([]);setChosen('');setLast(null);setDetailLoaded(false);setChecked(false);
  try{const response=await apiFetch('/users/me/context',{signal:controller.signal});if(!controller.signal.aborted){setDevices(Array.isArray(response.devices)?response.devices:[]);setChecked(true);}}
  catch(e){if(!controller.signal.aborted)setError(e instanceof Error?e.message:'Device access could not be checked.');}
  finally{if(current.current===controller){current.current=null;setBusy(false);}}
 }
 async function loadDevice(id:string){
  current.current?.abort();setChosen(id);setLast(null);setDetailLoaded(false);setError('');if(!id){setBusy(false);return;}
  const controller=new AbortController();current.current=controller;setBusy(true);
  try{const response=await apiFetch(`/devices/${encodeURIComponent(id)}`,{signal:controller.signal});if(!controller.signal.aborted){setLast(typeof response.last_seen_at==='string'?response.last_seen_at:null);setDetailLoaded(true);}}
  catch(e){if(!controller.signal.aborted){setError(e instanceof Error?e.message:'Device contact could not be checked.');setLast(null);}}
  finally{if(current.current===controller){current.current=null;setBusy(false);}}
 }
 const time=last?Date.parse(last):NaN,valid=Number.isFinite(time)&&time<=Date.now();
 return <section className="card" aria-labelledby="your-device-check"><h2 id="your-device-check">Check a device in your account</h2><p>This optional check requires sign-in. It shows recorded server contact, not a live test of your device or electrical supply.</p>
  <button className="btn btn-secondary" disabled={busy} onClick={()=>void loadDevices()}>{busy&&!chosen?'Checking…':'Load my devices'}</button>{error&&<p role="alert">{error} <a href="/login" className="text-link">Log in</a></p>}
  {checked&&!devices.length&&<p>No accessible devices were returned for this account.</p>}
  {devices.length>0&&<label>Choose a device<select className="input" value={chosen} disabled={busy} onChange={e=>void loadDevice(e.target.value)}><option value="">Select a device</option>{devices.map(d=><option key={d.id} value={d.id}>{d.role?.replace(/_/g,' ')||'Device'} · {d.id}</option>)}</select></label>}
  {chosen&&<p>Device reference: <ShortId value={chosen}/></p>}
  {busy&&chosen&&<p role="status">Checking recorded contact…</p>}
  {detailLoaded&&<p role="status">{valid?<>Last recorded server contact: <time dateTime={last!}>{new Date(time).toLocaleString('en-NG',{timeZone:'Africa/Lagos'})}</time> (Lagos).</>:'No valid past server contact time is available.'} This does not establish current connectivity, electricity supply, or physical relay state.</p>}
 </section>;
}
