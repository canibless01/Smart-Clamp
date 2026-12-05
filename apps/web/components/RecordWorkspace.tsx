"use client";
import { useState, useEffect, useCallback, useRef } from "react";
import {useWorkspaceLive} from "./WorkspaceLiveProvider";
import ShortId from "./ShortId";
import AppShell from "./AppShell";
import { apiFetch } from "@/lib/api";
export default function RecordWorkspace({
  title,
  description,
  endpoint,
  role,
  children,
  refreshSeconds=0,
  keepContentWhileRefreshing=false,
}: {
  title: string;
  description: string;
  endpoint: string;
  role?: string;
  refreshSeconds?: number;
  keepContentWhileRefreshing?: boolean;
  children: (data: any, reload: () => void) => React.ReactNode;
}) {
  const live=useWorkspaceLive();
  const [data, setData] = useState<any>(null),
    [loading, setLoading] = useState(true),
    [error, setError] = useState("");
  const activeRequest=useRef<AbortController|null>(null);
  const load = useCallback(async (quiet=false) => {
    if(quiet&&activeRequest.current)return;
    activeRequest.current?.abort();
    const controller=new AbortController();activeRequest.current=controller;
    if(!quiet)setLoading(true);
    setError("");
    try {
      const value=await apiFetch(endpoint,{signal:controller.signal});
      if(!controller.signal.aborted)setData(value);
    } catch (e) {
      if(!controller.signal.aborted){
        setError(e instanceof Error ? e.message : "Unable to connect.");
        setData(null);
      }
    } finally {
      if(activeRequest.current===controller){activeRequest.current=null;setLoading(false);}
    }
  }, [endpoint]);
  useEffect(() => {
    void load();
    const refreshed = () => void load();
    window.addEventListener("smartclamp:session-updated", refreshed);
    return () => {activeRequest.current?.abort();activeRequest.current=null;window.removeEventListener("smartclamp:session-updated", refreshed);};
  }, [load]);
  useEffect(()=>{
    if(!Number.isFinite(refreshSeconds)||refreshSeconds<=0)return;
    const update=()=>{if(document.visibilityState==='visible')void load(true);};
    const timer=setInterval(update,Math.max(1000,refreshSeconds*1000));
    document.addEventListener('visibilitychange',update);
    return()=>{clearInterval(timer);document.removeEventListener('visibilitychange',update);};
  },[load,refreshSeconds]);
  useEffect(()=>{if(!live.snapshot)return;if(endpoint==='/users/me/context'){setData(live.snapshot.context);setLoading(false);}if(endpoint==='/alerts'){setData({items:live.snapshot.notifications});setLoading(false);}},[live.snapshot,endpoint]);

  return (
    <AppShell role={role}>
      <div className="overview-heading">
        <div>
          <h1>{title}</h1>
          <p>{description}</p>
        </div>
        <button
          className="btn btn-secondary"
          onClick={() => void load()}
          disabled={loading}
        >
          {loading ? "Updating…" : "Refresh"}
        </button>
      </div>
      {error && (
        <div className="error-panel" role="alert">
          {error}{" "}
          <a href="/login" className="text-link">
            Log in
          </a>
        </div>
      )}
      {loading && !(keepContentWhileRefreshing && data) ? (
        <p role="status">Loading your records…</p>
      ) : (
        data && children(data, () => void load())
      )}
    </AppShell>
  );
}
export function RecordTable({
  columns,
  items,
}: {
  columns: {
    key: string;
    label: string;
    render?: (r: any) => React.ReactNode;
  }[];
  items: any[];
}) {
  return items.length ? (
    <div className="data-table-wrap">
      <table>
        <thead>
          <tr>
            {columns.map((c) => (
              <th scope="col" key={c.key}>
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {items.map((r, i) => (
            <tr key={r.id || i}>
              {columns.map((c) => (
                <td key={c.key} data-label={c.label} aria-label={!c.render&&typeof r[c.key]==='string'&&/^[0-9a-f]{8}-[0-9a-f-]{27}$/i.test(r[c.key])?r[c.key]:undefined}>
                  {c.render ? c.render(r) : (typeof r[c.key]==='string' && /^[0-9a-f]{8}-[0-9a-f-]{27}$/i.test(r[c.key]) ? <ShortId value={r[c.key]}/> : (r[c.key] ?? 'Not recorded'))}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : (
    <p>No records yet. New records will appear here once received.</p>
  );
}
