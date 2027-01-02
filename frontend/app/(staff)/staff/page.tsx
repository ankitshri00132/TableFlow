"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { api, ApiError, mutate, type Identity } from "@/lib/api";

export default function Staff() {
  const router = useRouter();
  const [identity, setIdentity] = useState<Identity | null>(null);
  const [error, setError] = useState("");
  const [result, setResult] = useState("");
  const [busy, setBusy] = useState(false);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    api<Identity>("/me").then((actor) => { if (active) { setIdentity(actor); setError(""); } })
      .catch((cause: Error) => {
        if (!active) return;
        if (cause instanceof ApiError && cause.status === 401) router.replace("/staff/login");
        else setError(cause.message);
      });
    return () => { active = false; };
  }, [router, attempt]);

  async function signOut() {
    setBusy(true); setError("");
    try { await mutate("/auth/logout"); setIdentity(null); router.replace("/staff/login"); }
    catch (cause) { setError(cause instanceof Error ? cause.message : "Could not sign out. Try again."); }
    finally { setBusy(false); }
  }
  async function checkAccess() {
    if (!identity) return;
    setBusy(true); setResult("");
    try {
      const check = await api<{ message: string }>(`/branches/${identity.scopes[0].branch_id}/access-check`);
      setResult(check.message);
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) {
        setIdentity(null); router.replace("/staff/login");
      } else setResult(cause instanceof Error ? cause.message : "Access check unavailable.");
    } finally { setBusy(false); }
  }

  return (
    <main id="main" className="workspace">
      <div className="workspace-top">
        <div><p className="eyebrow">Juniper Table · Staff</p><h1>Your workspace.</h1><p className="muted">Restaurant configuration prototype</p></div>
        {identity && <button className="button secondary" disabled={busy} onClick={signOut}>Sign out</button>}
      </div>
      {error && <div role="alert" className="error"><p>{error}</p><button className="button secondary" onClick={() => setAttempt(attempt + 1)}>Try again</button></div>}
      {!identity && !error && <p role="status">Checking your staff access…</p>}
      {identity && ["owner", "manager"].includes(identity.scopes[0].role) && <nav className="staff-nav" aria-label="Configuration shortcuts"><Link href="/staff/reservations">Reservations</Link><Link href="/staff/menu">Menu management</Link><Link href="/staff/settings">Restaurant settings</Link></nav>}
      {identity && <div className="workspace-grid">
        <section className="panel" aria-labelledby="identity-heading">
          <h2 id="identity-heading">You&apos;re signed in</h2>
          <dl><dt>Staff account</dt><dd>{identity.email}</dd><dt>Restaurant</dt><dd>{identity.scopes[0].branch_name}</dd><dt>Role</dt><dd>{identity.scopes[0].role}</dd><dt>Branch timezone</dt><dd>Asia/Kolkata</dd><dt>Session policy</dt><dd>Eight hours, with server-side expiry</dd></dl>
        </section>
        <section className="panel" aria-labelledby="access-heading">
          <h2 id="access-heading">A foundation you can check</h2>
          <p className="muted small">This check requires an owner account with access to this branch. The backend verifies both permissions.</p>
          <button className="button" disabled={busy} onClick={checkAccess}>Check owner access</button>
          <p role="status" className="result">{result}</p>
          <p className="auth-note">Menu and restaurant configuration are available to authorized roles. Reservations, booking policies, live service and payments are future milestones.</p>
        </section>
      </div>}
    </main>
  );
}
