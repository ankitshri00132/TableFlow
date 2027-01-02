"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { ApiError, api, mutate, type Identity } from "@/lib/api";
import { BookingTerms, ContactFields, SlotSearch } from "@/components/reservation-fields";
import {
  bookingTime, contactFrom, dateInNoida, message, retryKey, selection,
  type Availability, type Contact, type Reservation, type Retry, type Slot, type Terms,
} from "@/lib/reservations";

type Policy = { version: number; terms: Terms | null; approved_terms: Terms; demo_enabled: boolean };

export function BookingPolicyEditor({ branch }: { branch: string }) {
  const path = "/branches/" + branch + "/booking-policies";
  const [policy, setPolicy] = useState<Policy | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [pending, setPending] = useState(false);
  const retry = useRef<Retry | null>(null);
  async function load() {
    try { setPolicy(await api<Policy>(path + "/current")); setError(""); }
    catch (cause) { setError(message(cause)); }
  }
  useEffect(() => {
    api<Policy>(path + "/current").then(setPolicy).catch(cause => setError(message(cause)));
  }, [path]);

  async function publish(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!policy || pending) return;
    setPending(true); setNotice(""); setError("");
    const body = { expected_version: policy.version, terms: policy.approved_terms };
    retry.current = retryKey(retry.current, path, body);
    try {
      const saved = await mutate<{ version: number; terms: Terms }>(path, body, "POST", retry.current.key);
      setPolicy({ ...policy, ...saved }); setNotice("Booking policy published."); retry.current = null;
    } catch (cause) { setError(message(cause)); }
    finally { setPending(false); }
  }
  return <section className="panel booking-panel">
    <h2>Booking policy</h2>
    {error && <p role="alert" className="error">{error}</p>}
    {notice && <p role="status">{notice}</p>}
    {policy && <>
      <p>{policy.version ? "Published version " + policy.version : "No policy has been published."}</p>
      <p>Approved local demo terms. Up to six guests, starts every 30 minutes, 30 days ahead with a 30-minute lead. Holds expire after 10 minutes.</p>
      <BookingTerms terms={policy.approved_terms} />
      <form className="booking-form" onSubmit={publish}>
        <label className="booking-check"><input type="checkbox" required />Publish these terms for future reservations.</label>
        <button className="button" disabled={!policy.demo_enabled || pending}>Publish booking policy</button>
      </form>
      {!policy.demo_enabled && <p>Enable the local reservation demo on the server to publish.</p>}
    </>}
    <button type="button" className="button secondary" disabled={pending} onClick={() => void load()}>Refresh booking policy</button>
  </section>;
}

type Detail = Reservation & { contact: Omit<Contact, "acknowledged"> | null };
type Page = { items: Reservation[]; has_more: boolean };

function Desk({ branch }: { branch: string }) {
  const path = "/branches/" + branch + "/reservations";
  const [day, setDay] = useState(dateInNoida);
  const [status, setStatus] = useState("");
  const [offset, setOffset] = useState(0);
  const [records, setRecords] = useState<Page | null>(null);
  const [detail, setDetail] = useState<Detail | null>(null);
  const [slot, setSlot] = useState<{ data: Availability; slot: Slot; party: number } | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [pending, setPending] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const retry = useRef<Retry | null>(null);

  useEffect(() => {
    let current = true;
    const query = new URLSearchParams({ date: day, offset: String(offset) });
    if (status) query.set("status", status);
    api<Page>(path + "?" + query).then(result => { if (current) setRecords(result); })
      .catch(cause => { if (current) setError(message(cause)); });
    return () => { current = false; };
  }, [path, day, offset, status, refresh]);

  async function inspect(handle: string) {
    setError("");
    try { setDetail(await api<Detail>(path + "/" + handle)); }
    catch (cause) { setError(message(cause)); }
  }

  async function send(target: string, body: unknown, success: string) {
    if (pending) return;
    setError(""); setNotice(""); setPending(true);
    retry.current = retryKey(retry.current, target, body);
    try {
      const result = await mutate<Reservation>(target, body, "POST", retry.current.key);
      retry.current = null;
      setSlot(null); setDetail(null); setNotice(success + " " + (result.reference ?? ""));
      setRefresh(prev => prev + 1);
    } catch (cause) { setError(message(cause)); }
    finally { setPending(false); }
  }

  function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (slot) void send(path, { ...selection(slot.data, slot.slot, slot.party),
      contact: contactFrom(event.currentTarget) }, "Phone reservation confirmed.");
  }
  function transition(event: FormEvent<HTMLFormElement>, action: "cancel" | "no-show") {
    event.preventDefault();
    if (!detail) return;
    const fields = new FormData(event.currentTarget);
    const body = action === "cancel" ? { reason: fields.get("reason") } :
      { guest_did_not_arrive: fields.has("absent") };
    void send(path + "/" + detail.handle + "/" + action, { ...body, expected_version: detail.version },
      action === "cancel" ? "Reservation cancelled." : "No-show recorded.");
  }

  return <>
    {error && <p role="alert" className="error">{error}</p>}{notice && <p role="status">{notice}</p>}
    <section className="panel booking-panel">
      <h2>Reservation list</h2>
      <div className="booking-form">
        <label htmlFor="desk-date">Service date (Asia/Kolkata)</label>
        <input id="desk-date" type="date" value={day} onChange={e => { if (e.target.value) { setDay(e.target.value); setOffset(0); setRecords(null); setDetail(null); } }} />
        <label htmlFor="desk-status">Status</label>
        <select id="desk-status" value={status} onChange={e => { setStatus(e.target.value); setOffset(0); setRecords(null); }}>
          {["", "CONFIRMED", "HOLD", "EXPIRED", "CANCELLED", "NO_SHOW"].map(value => <option key={value} value={value}>{value.replaceAll("_", " ") || "All statuses"}</option>)}
        </select>
        <button className="button secondary" onClick={() => { setError(""); setRefresh(prev => prev + 1); }}>Refresh reservations</button>
      </div>
      {records ? records.items.length ? <ul className="booking-list">
        {records.items.map(row => <li key={row.handle}>
          <button className="button secondary" onClick={() => void inspect(row.handle)}>
            {bookingTime(row.starts_at)} · {row.party_size} guests · {row.table} · {row.state.replaceAll("_", " ")}
          </button>
        </li>)}
      </ul> : <p role="status">No reservations for this date and status.</p> : !error && <p role="status">Loading reservations…</p>}
      {offset > 0 && <button className="button secondary" onClick={() => { setOffset(offset - 30); setRecords(null); }}>Previous page</button>}
      {records?.has_more && <button className="button secondary" onClick={() => { setOffset(offset + 30); setRecords(null); }}>Next page</button>}
    </section>
    {detail && <section className="panel booking-panel">
      <h2>Reservation details</h2><p>{bookingTime(detail.starts_at)} · {detail.table} · {detail.state.replaceAll("_", " ")}</p>
      <p className="booking-reference">{detail.reference}</p>
      {detail.contact && <dl><dt>Guest</dt><dd>{detail.contact.name}</dd><dt>Phone</dt><dd>{detail.contact.phone}</dd>
        {detail.contact.notes && <><dt>Request</dt><dd>{detail.contact.notes}</dd></>}</dl>}
      {detail.state === "CONFIRMED" && <>
        {Date.parse(detail.server_time) < Date.parse(detail.starts_at) ?
          <form className="booking-form" onSubmit={event => transition(event, "cancel")}>
            <label htmlFor="cancel-reason">Cancellation reason</label><select id="cancel-reason" name="reason" required defaultValue="">
              <option value="" disabled>Choose a reason</option><option value="GUEST_REQUEST">Guest request</option>
              <option value="RESTAURANT_CANCELLATION">Restaurant cancellation</option><option value="BOOKING_ERROR">Booking error</option>
            </select><button className="button secondary" disabled={pending}>Cancel reservation</button>
          </form> :
          <form className="booking-form" onSubmit={event => transition(event, "no-show")}>
            <label className="booking-check"><input type="checkbox" name="absent" required />Guest did not arrive.</label>
            <button className="button secondary" disabled={pending ||
              Date.parse(detail.server_time) < Date.parse(detail.starts_at) + detail.terms.grace_minutes * 60000}>Mark no-show</button>
            <button className="button secondary" type="button" onClick={() => void inspect(detail.handle)}>Refresh booking status</button>
          </form>}
      </>}
      <button className="button secondary" type="button" onClick={() => setDetail(null)}>Close details</button>
    </section>}
    <h2>Standard phone booking</h2>
    {slot ? <section className="panel booking-panel"><h3>Review phone reservation</h3>
      <p>{bookingTime(slot.slot.starts_at)} · Asia/Kolkata · {slot.party} guests</p><BookingTerms terms={slot.data.terms} />
      <form className="booking-form" onSubmit={create}><ContactFields />
        <button className="button" disabled={pending}>Confirm phone reservation</button>
      </form><button className="button secondary" disabled={pending} onClick={() => { setSlot(null); retry.current = null; }}>Choose another time</button>
    </section> : <SlotSearch path={path + "/availability"} busy={pending}
      selectSlot={(data, available, party) => setSlot({ data, slot: available, party })} />}
  </>;
}

export function StaffReservations() {
  const router = useRouter();
  const [identity, setIdentity] = useState<Identity | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api<Identity>("/me").then(setIdentity).catch(cause => {
      if (cause instanceof ApiError && cause.status === 401) router.replace("/staff/login");
      else setError(message(cause));
    });
  }, [router]);
  const scope = identity?.scopes[0];
  return <main id="main" className="staff-content">
    <nav className="staff-nav" aria-label="Staff navigation"><Link href="/staff">Workspace</Link><Link href="/staff/settings">Restaurant settings</Link></nav>
    <header className="page-intro"><p className="eyebrow">Juniper Table · Noida</p><h1>Reservations</h1><p>Local demo. Use fictional guest details.</p></header>
    {error && <p role="alert" className="error">{error}</p>}
    {!identity && !error && <p role="status">Checking staff access…</p>}
    {identity && (scope && ["owner", "manager"].includes(scope.role)
      ? <Desk branch={scope.branch_id} /> : <p role="alert" className="error">Your role cannot access reservations.</p>)}
  </main>;
}

