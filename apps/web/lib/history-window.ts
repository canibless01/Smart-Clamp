const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
export type HistoryWindow={deviceId:string;from_ms:number;to_ms:number};
export function historyWindow(query:URLSearchParams):HistoryWindow|null{
 if(['device','from_ms','to_ms'].some(key=>query.getAll(key).length!==1))return null;
 const deviceId=query.get('device')||'',a=query.get('from_ms')||'',b=query.get('to_ms')||'';
 if(!uuid.test(deviceId)||!/^\d{1,15}$/.test(a)||!/^\d{1,15}$/.test(b))return null;
 const from_ms=Number(a),to_ms=Number(b);
 if(!Number.isSafeInteger(from_ms)||!Number.isSafeInteger(to_ms)||from_ms<0||to_ms<=from_ms||to_ms>253402300799999||to_ms-from_ms>31*86400000)return null;
 return {deviceId,from_ms,to_ms};
}
export function eventHistoryHref(deviceId:unknown,observedAt:unknown):string|null{
 if(typeof deviceId!=='string'||!uuid.test(deviceId)||typeof observedAt!=='string')return null;
 const at=Date.parse(observedAt);if(!Number.isSafeInteger(at)||at<0||at>253402300799999-300001)return null;
 return '/history?'+new URLSearchParams({device:deviceId,from_ms:String(Math.max(0,at-300000)),to_ms:String(at+300001)});
}
