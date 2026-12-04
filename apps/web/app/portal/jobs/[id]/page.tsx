"use client";
import { useState } from "react";
import RecordWorkspace, { RecordTable } from "@/components/RecordWorkspace";
import ShortId from "@/components/ShortId";
import { apiFetch } from "@/lib/api";

const labels: Record<string, string> = {
  assign: "Assign installer", start: "Start work", fail_diagnostics: "Record failed diagnostics",
  submit: "Submit for review", rma: "Request replacement review", close: "Close field work", reopen: "Reopen work",
};
export default function Page({ params }: { params: { id: string } }) {
  const [action, setAction] = useState("");
  const [assignee, setAssignee] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  return <RecordWorkspace title="Field work order" description="Assignment, diagnostic notes and review history." endpoint={`/jobs/${params.id}`}>
    {(data, reload) => {
      const selected = data.allowed_actions.includes(action) ? action : data.allowed_actions[0] || "";
      return <>
        <section className="card">
          <p className="eyebrow">{data.job.kind} · {data.job.priority}</p>
          <h2>{data.job.status.replace(/_/g, " ")}</h2>
          <p>Work order: <ShortId value={data.job.id}/></p>
          <p>Assigned installer: {data.job.assignee_id ? <ShortId value={data.job.assignee_id}/> : "Awaiting assignment"}</p>
          {data.device && <>
            <p>Device: <ShortId value={data.device.id}/> · {data.device.profile.replace(/_/g, " ")}</p>
            <p>Installation: {data.device.install_state} · Calibration: {data.device.calibration_status}</p>
            <p>Last contact: {data.device.last_seen_at ? new Date(data.device.last_seen_at).toLocaleString("en-NG", { timeZone: "Africa/Lagos" }) : "Never connected"}</p>
          </>}
          <p className="quiet-note">Submitting or closing field work records a review step. It does not qualify sensors, commission a relay, confirm a physical repair or authorize an installer payout. Installation commissioning still requires a qualified hardware process.</p>
        </section>
        {data.diagnostics && <section className="card" style={{marginTop:24}} aria-label="Device setup evidence">
          <h2>Device setup evidence</h2>
          <p role="status">{data.diagnostics.received_at ? (data.diagnostics.recent ? "Recent signed heartbeat" : "Last-recorded heartbeat")+" · "+new Date(data.diagnostics.received_at).toLocaleString("en-NG",{timeZone:"Africa/Lagos"}) : "Waiting for the first signed heartbeat"}</p>
          <dl className="grid-12">
            {[["adc_input_verified","ADC input verified"],["calibrated","Local calibration reported"],["waveform_valid","Sample window valid"],["contact_feedback","Physical feedback fitted"],["measurements_authorized","Recent measurement permission"]].map(([key,label])=><div key={key} style={{gridColumn:"span 6"}}><dt>{label}</dt><dd><span className={"instrument-dot "+(data.diagnostics.recent&&data.diagnostics.reported[key]===true?"":"is-muted")}/>{data.diagnostics.reported[key]===null?"Unknown":data.diagnostics.reported[key]?"Reported yes":"Reported no"}{!data.diagnostics.recent&&data.diagnostics.reported[key]!==null?" · last recorded":""}</dd></div>)}
            <div style={{gridColumn:"span 6"}}><dt>Raw current-sensor RMS</dt><dd>{data.diagnostics.reported.adc_rms_counts===null?"—":data.diagnostics.reported.adc_rms_counts.toFixed(2)+" ADC counts"}</dd></div>
          </dl>
          <h3>Declared channels</h3>
          {data.diagnostics.manifest?<><p>{Object.keys(data.diagnostics.manifest.channels).join(", ")||"No measurement channels declared"}</p><p>Declaration version {data.diagnostics.manifest.version} · Calibration reference: {data.diagnostics.manifest.calibration_version}</p></>:<p>No signed channel declaration received yet.</p>}
          <p className="quiet-note">{data.diagnostics.qualification} Current, voltage and relay state remain unknown until their own valid evidence arrives. No action here grants commissioning.</p>
        </section>}
        {notice && <p role="status">{notice}</p>}
        {!!selected && <section className="card" style={{ marginTop: 24 }}>
          <form className="resource-form" onSubmit={async e => {
            e.preventDefault(); setBusy(true); setError(""); setNotice("");
            try {
              await apiFetch(`/jobs/${params.id}/actions`, { method: "POST", body: JSON.stringify({
                action: selected, expected_version: data.job.version, note,
                ...(selected === "assign" ? { assignee_id: assignee } : {}),
              }) });
              setNote(""); setNotice("Work order updated. Its history and in-app notifications have been saved."); reload();
            } catch (e) { setError(e instanceof Error ? e.message : "Unable to update work order."); }
            finally { setBusy(false); }
          }}>
            <h2>Update work order</h2>
            <label htmlFor="job-action">Action</label><select id="job-action" className="input" value={selected} onChange={e => setAction(e.target.value)}>
              {data.allowed_actions.map((a: string) => <option key={a} value={a}>{labels[a]}</option>)}
            </select>
            {selected === "assign" && <label>Installer account ID<input className="input" required value={assignee} onChange={e => setAssignee(e.target.value)} /></label>}
            <label>Work and diagnostic notes<textarea className="input" required minLength={10} maxLength={4000} rows={5} value={note} onChange={e => setNote(e.target.value)} /></label>
            {error && <p role="alert">{error} Refresh the order if another person has updated it. Your notes are preserved.</p>}
            <button className="btn btn-primary" disabled={busy}>{busy ? "Saving…" : labels[selected]}</button>
          </form>
        </section>}
        <section className="card" style={{ marginTop: 24 }}>
          <h2>Recorded history</h2>
          <RecordTable items={data.events} columns={[
            { key: "action", label: "Action", render: r => r.action.replace(/_/g, " ") },
            { key: "to_status", label: "Result", render: r => r.to_status.replace(/_/g, " ") },
            { key: "note", label: "Notes" },
            { key: "created_at", label: "Recorded (Lagos)", render: r => new Date(r.created_at).toLocaleString("en-NG", { timeZone: "Africa/Lagos" }) },
          ]} />
        </section>
      </>;
    }}
  </RecordWorkspace>;
}
