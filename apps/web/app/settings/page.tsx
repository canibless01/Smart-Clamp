"use client";
import AccountSessions from "@/components/AccountSessions";
import ConsentHistory from "@/components/ConsentHistory";
import SensorySettings from "@/components/SensorySettings";
import FormCheckRow from "@/components/FormCheckRow";

import { useEffect, useState } from "react";
import RecordWorkspace from "@/components/RecordWorkspace";
import { apiFetch, logout } from "@/lib/api";
import EmailEnrollment from '@/components/EmailEnrollment';
import PhoneEnrollment from '@/components/PhoneEnrollment';
import PwaControls from '@/components/PwaControls';
export default function Page() {
  const [prefs, setPrefs] = useState<any>(null),
    [smsAvailable, setSmsAvailable] = useState(false),
    [emailAvailable,setEmailAvailable]=useState(false),
    [message, setMessage] = useState("");
  useEffect(() => {
    const refresh=()=>void apiFetch("/users/me/preferences")
      .then((d) => { setPrefs(d.value); setSmsAvailable(d.notification_channels?.sms === true);setEmailAvailable(d.notification_channels?.email===true); })
      .catch((e) => setMessage(e.message));
    refresh();window.addEventListener('smartclamp:preferences-updated',refresh);
    return()=>window.removeEventListener('smartclamp:preferences-updated',refresh);
  }, []);
  return (
    <RecordWorkspace
      title="Your account"
      description="Your profile and saved preferences."
      endpoint="/users/me/context"
    >
      {(data) => (
        <>
          <section className="card">
            <h2>Profile</h2>
            <dl>
              <dt>Name</dt>
              <dd>{data.authorized_context.full_name}</dd>
              <dt>Phone</dt>
              <dd>{data.authorized_context.phone || 'Not verified'}</dd>
              <dt>Email</dt>
              <dd>{data.authorized_context.email || 'Not linked'}</dd>
              <dt>Workspace</dt>
              <dd>{data.authorized_context.role}</dd>
              <dt>Plan</dt>
              <dd>{data.authorized_context.subscription_tier}</dd>
            </dl>
            <a className="btn btn-secondary" href="/support">
              Request an account change
            </a>
          </section>
          <div className="resource-actions" style={{marginTop:16}}><a className="btn btn-secondary" href="/settings/subscription">Platform plan & billing</a><a className="btn btn-secondary" href="/reports">Measurement reports</a></div>
          {!data.authorized_context.phone && <PhoneEnrollment/>}
          {!data.authorized_context.email && <div id="verified-email"><EmailEnrollment/></div>}
          <section className="card" style={{ marginTop: 24 }}>
            <h2>Preferences</h2>
            {prefs && (
              <form
                className="resource-form"
                onSubmit={async (e) => {
                  e.preventDefault();
                  try {
                    await apiFetch("/users/me/preferences", {
                      method: "PATCH",
                      body: JSON.stringify({language:prefs.language || 'en',sms_enabled:prefs.sms_enabled === true,email_enabled:prefs.email_enabled === true,utility_notices_enabled:prefs.utility_notices_enabled === true}),
                    });
                    setMessage("Preferences saved.");
                  } catch (e) {
                    setMessage(
                      e instanceof Error ? e.message : "Unable to save.",
                    );
                  }
                }}
              >
                <label>
                  Language
                  <select
                    className="input"
                    value={prefs.language || "en"}
                    onChange={(e) =>
                      setPrefs({ ...prefs, language: e.target.value })
                    }
                  >
                    <option value="en">English</option>
                  </select>
                </label>
                <p>
                  In-app notifications are available. {smsAvailable ? "SMS is available for account events. Provider acceptance does not confirm handset delivery." : "SMS is unavailable until the delivery provider is activated."} {emailAvailable?"Optional account email notices are available; provider acceptance does not confirm inbox delivery.":"Email notices are awaiting provider configuration."} Browser notifications are managed below.
                </p>
                <FormCheckRow><input type="checkbox" checked={prefs.sms_enabled === true} disabled={!smsAvailable} onChange={e => setPrefs({ ...prefs, sms_enabled: e.target.checked })} /> Send account events to my phone by SMS</FormCheckRow>
                <FormCheckRow><input type="checkbox" checked={prefs.utility_notices_enabled === true} onChange={e=>setPrefs({...prefs,utility_notices_enabled:e.target.checked})}/> Allow service notices from the reviewed utility organization assigned to my device</FormCheckRow>
                <FormCheckRow><input type="checkbox" checked={prefs.email_enabled === true} disabled={!emailAvailable || !data.authorized_context.email} onChange={e=>setPrefs({...prefs,email_enabled:e.target.checked})}/> Send account events to my verified email</FormCheckRow>
                {!data.authorized_context.email && <p>A verified account email is needed for email notices.</p>}
                <button className="btn btn-primary">Save preferences</button>
              </form>
            )}
            {message && <p role="status">{message}</p>}
          </section>
          <section className="card"><h2>Devices & shared access</h2><p>Manage family viewers and expiring guests from your SmartClamp.</p><div className="resource-actions">{data.devices.map((device:any,index:number)=><a key={device.id} className="btn btn-secondary" href={`/devices/${device.id}`}>SmartClamp {index+1} · installation & access</a>)}{!data.devices.length&&<p>Link a device to manage access.</p>}</div></section>
          <AccountSessions/>
          <section className="card"><h2>Appliances & guidance</h2><p>Keep a private user-entered appliance list and review configured checklists. Nameplate ratings are not measured consumption.</p><a className="btn btn-secondary" href="/settings/appliances">Manage my appliances</a></section>
          <ConsentHistory/>
          <SensorySettings/>
          <PwaControls/>
          <div className="resource-actions">
            <a className="btn btn-secondary" href="/devices/link">
              Link another SmartClamp
            </a>
            <a className="btn btn-secondary" href="/pricing#compare">
              Explore plans
            </a>
            <button className="btn btn-secondary" onClick={() => void logout()}>
              Log out
            </button>
          </div>
        </>
      )}
    </RecordWorkspace>
  );
}
