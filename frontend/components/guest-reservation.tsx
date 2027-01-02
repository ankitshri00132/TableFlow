"use client";

import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { ApiError, api } from "@/lib/api";
import {
  bookingTime, contactFrom, message, publicBranch, retryKey, selection,
  type Availability, type Reservation, type Retry, type Slot,
} from "@/lib/reservations";
import { BookingTerms, ContactFields, SlotSearch } from "@/components/reservation-fields";

type GuestSession = { csrf_token: string; items: Reservation[] };

export function GuestReservation() {
  const [row, setRow] = useState<Reservation | null>(null);
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [seconds, setSeconds] = useState(0);
  const [clockOffset, setClockOffset] = useState(0);
  const token = useRef("");
  const retry = useRef<Retry | null>(null);
  const working = useRef(false);
  const show = useCallback((booking: Reservation | null) => {
    setClockOffset(booking ? Date.parse(booking.server_time) - Date.now() : 0);
    setRow(booking);
  }, []);

  const recover = useCallback(async () => {
    try {
      const result = await api<GuestSession>(publicBranch + "/reservations/session");
      token.current = result.csrf_token;
      show(result.items.find(item => item.state === "HOLD") ??
        result.items.find(item => item.state === "CONFIRMED") ?? null);
      setReady(true);
      setError("");
    } catch (cause) { setError(message(cause)); }
  }, [show]);

  useEffect(() => {
    const timer = window.setTimeout(() => void recover(), 0);
    return () => window.clearTimeout(timer);
  }, [recover]);
  useEffect(() => {
    if (row?.state !== "HOLD" || !row.expires_at) return;
    const current = row;
    const expires = Date.parse(row.expires_at);
    async function refresh() {
      if (working.current) return;
      try { show(await api<Reservation>(publicBranch + "/reservations/" + current.handle)); }
      catch (cause) { setError(message(cause)); }
    }
    function tick() {
      setSeconds(Math.max(0, Math.ceil((expires - Date.now() - clockOffset) / 1000)));
    }
    const initial = window.setTimeout(tick, 0);
    const interval = window.setInterval(tick, 1000);
    const timeout = window.setTimeout(() => void refresh(), Math.max(0, expires - Date.now() - clockOffset + 500));
    window.addEventListener("focus", refresh);
    return () => {
      window.clearInterval(interval); window.clearTimeout(timeout); window.clearTimeout(initial);
      window.removeEventListener("focus", refresh);
    };
  }, [row, clockOffset, show]);

  async function send(path: string, body: unknown) {
    if (working.current) return;
    working.current = true;
    const intent = retryKey(retry.current, path, body);
    retry.current = intent;
    setBusy(true); setError("");
    try {
      const saved = await api<Reservation>(publicBranch + "/reservations/" + path, {
        method: "POST", body: JSON.stringify(body),
        headers: { "Content-Type": "application/json", "X-CSRF-Token": token.current, "Idempotency-Key": intent.key },
      });
      show(saved);
      retry.current = null;
    } catch (cause) {
      if (cause instanceof ApiError && cause.status >= 400 && cause.status < 500 && cause.status !== 429) {
        retry.current = null;
        if (cause.code === "hold_expired" || cause.code === "hold_inactive") {
          try { if (row) show(await api<Reservation>(publicBranch + "/reservations/" + row.handle)); }
          catch { /* Keep the visible error and allow a manual refresh. */ }
        }
      }
      setError(message(cause));
    } finally { working.current = false; setBusy(false); }
  }

  function confirm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (row) void send(row.handle + "/confirm", contactFrom(event.currentTarget));
  }
  function choose(data: Availability, slot: Slot, party: number) { void send("holds", selection(data, slot, party)); }

  return <main id="main" className="public-content booking-content">
    <header className="page-intro"><p className="eyebrow">Juniper Table · Noida</p><h1>Reserve a table</h1>
      <p>Local reservation demo. Use fictional details. No payment is collected.</p>
    </header>
    {error && <p role="alert" className="error">{error}</p>}
    {!ready && (error ? <button className="button secondary" onClick={() => void recover()}>Check demo availability</button> : <p role="status">Checking availability…</p>)}
    {ready && !row && <SlotSearch path={publicBranch + "/availability"} busy={busy} selectSlot={choose} />}
    {row?.state === "HOLD" && <section className="panel booking-panel">
      <h2>Review your hold</h2><p>{bookingTime(row.starts_at)} · Asia/Kolkata · {row.party_size} guests</p>
      <p>Time remaining <strong>{Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, "0")}</strong></p>
      <BookingTerms terms={row.terms} />
      <form className="booking-form" onSubmit={confirm}><ContactFields />
        <button className="button" disabled={busy || !seconds}>Confirm demo reservation</button>
      </form>
      <button className="button secondary" disabled={busy} onClick={() => void send(row.handle + "/release", {})}>Choose another time</button>
    </section>}
    {row?.state === "CONFIRMED" && <section className="panel booking-panel" aria-live="polite">
      <h2>Reservation confirmed</h2><p>{bookingTime(row.starts_at)} · Asia/Kolkata · {row.party_size} guests</p>
      <p>Reference <strong className="booking-reference">{row.reference}</strong></p>
      <BookingTerms terms={row.terms} />
      <p>You can revisit this confirmation in this browser during your demo session.</p>
      <button className="button secondary" onClick={() => show(null)}>Book another table</button>
    </section>}
    {row && ["EXPIRED", "CANCELLED", "NO_SHOW"].includes(row.state) && <section className="panel booking-panel">
      <p role="status">{row.state === "EXPIRED" ? "This hold expired." : "This booking is no longer active."}</p>
      <button className="button" onClick={() => show(null)}>Search again</button>
    </section>}
  </main>;
}

