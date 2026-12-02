"use client";
import { hasSession } from "@/lib/session";
import { useEffect, useState } from "react";
import PublicShell from "@/components/PublicShell";
import { apiFetch } from "@/lib/api";
export default function Page() {
  const [token, setToken] = useState(""),
    [signedIn, setSignedIn] = useState(false),
    [status, setStatus] = useState(""),
    [busy, setBusy] = useState(false),
    [done, setDone] = useState(false);
  useEffect(() => {
    const invited = new URLSearchParams(location.search).get("token") || sessionStorage.getItem("smartclamp_invitation") || "";
    setToken(invited);
    if (invited) sessionStorage.setItem("smartclamp_invitation", invited);
    if(invited)history.replaceState(null,"","/join");
    setSignedIn(hasSession());
  }, []);
  return (
    <PublicShell>
      <div className="container marketing-page">
        <h1>Your room invitation</h1>
        <p>
          Accept to view the SmartClamp assigned to your room. Earlier
          residents’ readings remain private.
        </p>
        {!signedIn ? (
          <>
            <p>
              Log in with your tenant account, then return to this invitation.
            </p>
            <div className="resource-actions"><a className="btn btn-primary" href="/login">
              Log in
            </a>
            <a className="btn btn-secondary" href="/signup?setup=tenant">
              Create a tenant account
            </a>
            </div>
          </>
        ) : done ? (
          <>
            <p role="status">You have joined your room.</p>
            <a className="btn btn-primary" href="/dashboard/tenant">
              Open my dashboard
            </a>
          </>
        ) : (
          <button
            className="btn btn-primary"
            disabled={!token || busy}
            onClick={async () => {
              setBusy(true);
              setStatus("");
              try {
                await apiFetch("/invitations/accept", {
                  method: "POST",
                  body: JSON.stringify({ token }),
                });
                setDone(true);
                sessionStorage.removeItem("smartclamp_invitation");
                history.replaceState(null, "", "/join");
              } catch (e) {
                setStatus(e instanceof Error ? e.message : "Unable to accept.");
              } finally {
                setBusy(false);
              }
            }}
          >
            {busy ? "Joining…" : "Join my room"}
          </button>
        )}
        {!done&&token&&<button type="button" className="btn btn-secondary" disabled={busy} onClick={()=>{sessionStorage.removeItem('smartclamp_invitation');setToken('');location.assign(signedIn?'/settings':'/');}}>Continue without this invitation</button>}
        {status && <p role="alert">{status}</p>}
      </div>
    </PublicShell>
  );
}
