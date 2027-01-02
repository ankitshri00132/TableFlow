"use client";

import { useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import { dateInNoida, message, slotTime, type Availability, type Slot, type Terms } from "@/lib/reservations";

const phoneInstruction = "Enter exactly 10 digits (0–9) after +91.";

export function ContactFields() {
  return <>
    <label htmlFor="booking-name">Fictional guest name</label>
    <input id="booking-name" name="name" required maxLength={80} autoComplete="off" />
    <label htmlFor="booking-phone">Fictional phone</label>
    <div className="booking-phone">
      <span aria-hidden="true">+91</span>
      <input id="booking-phone" name="phone" type="tel" inputMode="numeric" required
        pattern="[0-9]{10}" aria-describedby="booking-phone-help" autoComplete="off"
        onInvalid={event => event.currentTarget.setCustomValidity(phoneInstruction)}
        onInput={event => event.currentTarget.setCustomValidity("")} />
    </div>
    <small id="booking-phone-help">{phoneInstruction}</small>
    <label htmlFor="booking-notes">Seating or accessibility request (optional)</label>
    <textarea id="booking-notes" name="notes" maxLength={240} autoComplete="off" />
    <label className="booking-check"><input type="checkbox" name="acknowledged" required />I have reviewed the booking terms.</label>
  </>;
}

export function BookingTerms({ terms }: { terms: Terms }) {
  return <ul>
    <li>{terms.dining_minutes} minutes at the table, followed by a {terms.reset_minutes}-minute reset.</li>
    <li>Contact staff before your start time to cancel. Staff review non-arrival after {terms.grace_minutes} minutes.</li>
    <li>Seating requests are subject to staff confirmation.</li>
  </ul>;
}

export function SlotSearch({ path, busy, selectSlot }: {
  path: string; busy: boolean; selectSlot: (data: Availability, slot: Slot, party: number) => void;
}) {
  const [day, setDay] = useState(dateInNoida);
  const [party, setParty] = useState(2);
  const [result, setResult] = useState<Availability | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setResult(null);
    try {
      setResult(await api<Availability>(path + "?" + new URLSearchParams({ date: day, party_size: String(party) })));
    } catch (cause) { setError(message(cause)); }
    finally { setLoading(false); }
  }

  return <section className="panel booking-panel">
    <h2>Find a time</h2>
    <form onSubmit={search} className="booking-form">
      <label htmlFor="booking-date">Date in Noida</label>
      <input id="booking-date" type="date" min={dateInNoida()} value={day} required disabled={busy || loading}
        onChange={e => { setDay(e.target.value); setResult(null); }} />
      <label htmlFor="booking-party">Guests</label>
      <input id="booking-party" type="number" min={1} max={100} value={party || ""} required disabled={busy || loading}
        onChange={e => { setParty(Number(e.target.value)); setResult(null); }} />
      <button className="button" disabled={busy || loading}>{loading ? "Searching…" : "Search times"}</button>
    </form>
    {error && <p className="error" role="alert">{error}</p>}
    {result && (result.oversized
      ? <p role="status">For parties over six, speak to staff about custom timing. +91 XXXXX XXXXX is a fictional, nonfunctional contact placeholder.</p>
      : <div className="booking-results">
          <p role="status">{result.slots.some(slot => slot.available) ? "Choose an available start. Times are in Asia/Kolkata." : "No suitable tables for this date. Try another date or a smaller party."}</p>
          {Object.entries(Object.groupBy(result.slots, slot => slot.service_start)).map(([start, slots]) => {
            if (!slots?.length) return null;
            return <div key={start}><h3>{slotTime(start)}–{slotTime(slots[0].service_end)}</h3><div className="booking-slots">
              {slots.map(slot => <button key={slot.starts_at} type="button" className="button secondary"
                disabled={busy || !slot.available} onClick={() => selectSlot(result, slot, party)}>
                {slotTime(slot.starts_at)}{slot.available ? "" : " · Unavailable"}
              </button>)}
            </div></div>;
          })}
        </div>)}
  </section>;
}

