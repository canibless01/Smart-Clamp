export type WeeklyWindow={start:number;end:number};
export type ScheduleRow={startDay:number;startTime:string;endDay:number;endTime:string};
export const scheduleDays=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];
export function scheduleMinute(day:number,time:string){if(!Number.isInteger(day)||day<0||day>7||!/^([01]\d|2[0-3]):[0-5]\d$/.test(time))throw new Error('Choose valid start and end times.');const [h,m]=time.split(':').map(Number);return day*1440+h*60+m;}
export function weeklyWindows(rows:ScheduleRow[]):WeeklyWindow[]{if(rows.length>8)throw new Error('Choose at most eight allowed windows.');const windows=rows.map(r=>({start:scheduleMinute(r.startDay,r.startTime),end:scheduleMinute(r.endDay,r.endTime)})).sort((a,b)=>a.start-b.start);let last=0;for(const w of windows){if(w.start<last||w.start>=w.end||w.end>10080)throw new Error('Allowed windows must not overlap or end before they start.');last=w.end;}return windows;}
export function scheduleRow(value:WeeklyWindow):ScheduleRow{const time=(v:number)=>String(Math.floor(v%1440/60)).padStart(2,'0')+':'+String(v%60).padStart(2,'0');return {startDay:Math.floor(value.start/1440),startTime:time(value.start),endDay:Math.floor(value.end/1440),endTime:time(value.end)};}
export function dayWindows(windows:WeeklyWindow[],day:number){const start=day*1440,end=start+1440;return windows.filter(w=>w.start<end&&w.end>start).map(w=>({start:Math.max(w.start,start)-start,end:Math.min(w.end,end)-start}));}
export function scheduleTime(value:number){return value===1440?'24:00':String(Math.floor(value/60)).padStart(2,'0')+':'+String(value%60).padStart(2,'0');}
export function repeatWeeklyWindow(row:ScheduleRow,startDays:number[]):WeeklyWindow[]{
 const source=weeklyWindows([row])[0],duration=source.end-source.start,minute=source.start%1440;
 if(duration>1440)throw new Error('Repeat supports a window up to 24 hours. Edit longer windows individually.');
 if(!startDays.length||new Set(startDays).size!==startDays.length||startDays.some(d=>!Number.isInteger(d)||d<0||d>6))throw new Error('Choose distinct days in this week.');
 const parts:WeeklyWindow[]=[];
 for(const day of startDays){const start=day*1440+minute,end=start+duration;parts.push({start,end:Math.min(10080,end)});if(end>10080)parts.push({start:0,end:end-10080});}
 parts.sort((a,b)=>a.start-b.start);const merged:WeeklyWindow[]=[];
 for(const part of parts){const last=merged.at(-1);if(last&&part.start<=last.end)last.end=Math.max(last.end,part.end);else merged.push({...part});}
 if(merged.length>8)throw new Error('This repeat exceeds the supported eight windows.');return merged;
}
