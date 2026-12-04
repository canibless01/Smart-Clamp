'use client';
import {useState} from 'react';
import {apiFetch} from '@/lib/api';
export default function BillingExportButton({kind}:{kind:'electricity'|'platform'|'shared'}){
 const [busy,setBusy]=useState(false),[error,setError]=useState('');
 async function download(){setBusy(true);setError('');try{const csv=await apiFetch('/users/me/billing-export.csv?kind='+kind);if(typeof csv!=='string')throw new Error('The history export could not be read.');const url=URL.createObjectURL(new Blob([csv.startsWith('\ufeff')?csv:'\ufeff'+csv],{type:'text/csv;charset=utf-8'}));const link=document.createElement('a');link.href=url;link.download='smartclamp-'+kind+'-history.csv';document.body.appendChild(link);link.click();link.remove();window.setTimeout(()=>URL.revokeObjectURL(url),1000);}catch(e){setError(e instanceof Error?e.message:'Your history could not be exported.');}finally{setBusy(false);}}
 return <div><button className="btn btn-secondary" type="button" aria-label={'Download '+kind+' history CSV'} disabled={busy} onClick={()=>void download()}>{busy?'Preparing CSV…':'Export CSV'}</button>{error&&<p role="alert">{error}</p>}</div>;
}
