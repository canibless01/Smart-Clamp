"use client";
import {useId,useState} from 'react';
import {scheduleDays,scheduleRow,repeatWeeklyWindow,type ScheduleRow} from '@/lib/schedule-preview';
function WindowFields({value,index,change,remove}:{value:ScheduleRow;index:number;change:(value:ScheduleRow)=>void;remove:()=>void}){
 const id=useId(),days=[...scheduleDays,'Next Monday'];
 return <fieldset className="form-grid"><legend>Window {index+1}</legend>
 <div><label htmlFor={id+'-start-day'}>Start day</label><select id={id+'-start-day'} value={value.startDay} onChange={e=>change({...value,startDay:Number(e.target.value)})}>{scheduleDays.map((day,i)=><option value={i} key={day}>{day}</option>)}</select></div>
 <div><label htmlFor={id+'-start-time'}>Start time</label><input id={id+'-start-time'} type="time" value={value.startTime} onChange={e=>change({...value,startTime:e.target.value})}/></div>
 <div><label htmlFor={id+'-end-day'}>End day</label><select id={id+'-end-day'} value={value.endDay} onChange={e=>change({...value,endDay:Number(e.target.value)})}>{days.map((day,i)=><option value={i} key={day}>{day}</option>)}</select></div>
 <div><label htmlFor={id+'-end-time'}>End time</label><input id={id+'-end-time'} type="time" value={value.endTime} onChange={e=>change({...value,endTime:e.target.value})}/></div>
 <button type="button" className="btn btn-secondary" onClick={remove}>Remove window {index+1}</button>
 </fieldset>;
}
export default function ScheduleWindowEditor({rows,onChange}:{rows:ScheduleRow[];onChange:(rows:ScheduleRow[])=>void}){
 const [error,setError]=useState('');
 const repeat=(days:number[])=>{try{onChange(repeatWeeklyWindow(rows[0],days).map(scheduleRow));setError('');}catch(e){setError(e instanceof Error?e.message:'Check the window before repeating.');}};
 return <>{rows.map((value,index)=><WindowFields key={index} value={value} index={index} change={next=>{setError('');onChange(rows.map((v,i)=>i===index?next:v));}} remove={()=>{setError('');onChange(rows.filter((_,i)=>i!==index));}}/>)}{rows.length===1&&<div className="resource-actions"><button type="button" className="btn btn-secondary" onClick={()=>repeat(scheduleDays.map((_,i)=>i))}>Repeat daily</button><button type="button" className="btn btn-secondary" onClick={()=>repeat([0,1,2,3,4])}>Repeat Monday–Friday</button></div>}{error&&<p role="status">{error}</p>}<button type="button" className="btn btn-secondary" disabled={rows.length>=8} onClick={()=>onChange([...rows,{startDay:0,startTime:'07:00',endDay:0,endTime:'22:00'}])}>Add allowed window</button></>;
}
