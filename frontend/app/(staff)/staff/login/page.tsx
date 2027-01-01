"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { mutate } from "@/lib/api";

export default function Login() {
  const router = useRouter();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const data = new FormData(event.currentTarget);
    setBusy(true); setError("");
    try {
      await mutate("/auth/login", { email: data.get("email"), password: data.get("password") });
      router.replace("/staff");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Sign-in failed. Please try again.");
    } finally { setBusy(false); }
  }

  return (
    <main id="main" className="auth-main">
      <section className="auth-card" aria-labelledby="login-heading">
        <p className="eyebrow">For the people behind the table</p>
        <h1 id="login-heading">Welcome back.</h1>
        <p className="muted small">Sign in to your staff workspace.</p>
        {error && <p role="alert" className="error">{error}</p>}
        <form onSubmit={submit} aria-busy={busy}>
          <label htmlFor="email">Staff email</label>
          <input id="email" name="email" type="email" autoComplete="username" required maxLength={254} />
          <label htmlFor="password">Password</label>
          <input id="password" name="password" type="password" autoComplete="current-password" required maxLength={128} />
          <button className="button" disabled={busy} type="submit">{busy ? "Signing in…" : "Sign in"}</button>
        </form>
        <p className="auth-note">Staff accounts are provisioned by the owner. Contact the owner if you need access.<br />M1 foundation prototype · Fictional staff data only.</p>
      </section>
    </main>
  );
}
