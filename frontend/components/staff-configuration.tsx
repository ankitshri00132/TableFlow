"use client";

import Link from "next/link";
import { BookingPolicyEditor } from "@/components/staff-reservations";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { api, ApiError, mutate, type Identity } from "@/lib/api";
import { days, money, rupeesToPaise, type Area, type Category, type DiningTable, type Exception, type Hours, type MenuItem, type Period, type Settings, type Weekly } from "@/lib/configuration";

type SaveProps = { path: string; version?: number; children: ReactNode; payload: (data: FormData) => object; onSaved: () => void; onRefresh: () => void; confirmArchive?: boolean };

function SaveForm({ path, version, children, payload, onSaved, onRefresh, confirmArchive }: SaveProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [conflict, setConflict] = useState(false);
  const replay = useRef({ hash: "", key: "" });
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const data = new FormData(event.currentTarget);
    if (confirmArchive && data.get("archived") === "on" && !window.confirm("Archive this record? It will be hidden from the public menu and preserved internally.")) return;
    setBusy(true); setError(""); setConflict(false);
    try {
      const body = { ...payload(data), ...(version !== undefined ? { expected_version: version } : {}) };
      const hash = JSON.stringify(body);
      if (replay.current.hash !== hash) replay.current = { hash, key: crypto.randomUUID() };
      await mutate(path, body, version === undefined ? "POST" : "PATCH", replay.current.key);
      replay.current = { hash: "", key: "" };
      onSaved();
    } catch (cause) {
      setConflict(cause instanceof ApiError && cause.status === 409);
      setError(cause instanceof Error ? cause.message : "Could not save. Try again.");
    } finally { setBusy(false); }
  }
  return <form onSubmit={submit} aria-busy={busy} className="editor-form">{error && <div role="alert" className="error"><p>{error}</p>{conflict && <button className="button secondary" type="button" onClick={onRefresh}>Refresh saved record and review</button>}</div>}{children}<button type="submit" className="button" disabled={busy}>{busy ? "Saving…" : "Save changes"}</button></form>;
}

function Text({ name, label, value = "", required = false, max = 100 }: { name: string; label: string; value?: string; required?: boolean; max?: number }) {
  return <label>{label}<input name={name} defaultValue={value} required={required} maxLength={max} /></label>;
}
function NumberField({ name, label, value = 0, min = 0, max = 10000 }: { name: string; label: string; value?: number; min?: number; max?: number }) {
  return <label>{label}<input name={name} type="number" defaultValue={value} min={min} max={max} step="1" required /></label>;
}
function Check({ name, label, value }: { name: string; label: string; value: boolean }) {
  return <label className="check-label"><input name={name} type="checkbox" defaultChecked={value} />{label}</label>;
}
const text = (data: FormData, name: string) => String(data.get(name) ?? "").trim();
const checked = (data: FormData, name: string) => data.get(name) === "on";
const numeric = (data: FormData, name: string) => Number(data.get(name));

async function all<T>(path: string): Promise<T[]> {
  const result: T[] = [];
  for (let offset = 0; ; offset += 100) {
    const page = await api<{ items: T[] }>(`${path}?limit=100&offset=${offset}`);
    result.push(...page.items);
    if (page.items.length < 100) return result;
  }
}

export function StaffConfiguration({ view }: { view: "menu" | "settings" }) {
  const router = useRouter();
  const [identity, setIdentity] = useState<Identity | null>(null);
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    api<Identity>("/me").then(actor => { if (active) { setIdentity(actor); setError(""); } }).catch(cause => {
      if (!active) return;
      if (cause instanceof ApiError && cause.status === 401) router.replace("/staff/login");
      else setError(cause instanceof Error ? cause.message : "Could not check access.");
    });
    return () => { active = false; };
  }, [attempt, router]);
  const scope = identity?.scopes[0];
  return <main id="main" className="staff-content"><nav className="staff-nav" aria-label="Staff navigation"><Link href="/staff">Workspace</Link>{scope && ["owner", "manager"].includes(scope.role) && <><Link href="/staff/menu">Menu management</Link><Link href="/staff/settings">Restaurant settings</Link></>}</nav><header className="page-intro"><p className="eyebrow">Juniper Table · Staff configuration</p><h1>{view === "menu" ? "Make the menu yours." : "Set the table."}</h1><p>Manage the Juniper Table menu and restaurant settings.</p></header>{error && <div role="alert" className="error"><p>{error}</p><button onClick={() => setAttempt(attempt + 1)}>Try access again</button></div>}{!identity && !error && <p role="status">Checking staff access…</p>}{scope && (!["owner", "manager"].includes(scope.role) ? <p role="alert" className="error">Your role cannot edit restaurant configuration.</p> : view === "menu" ? <MenuEditor branch={scope.branch_id} /> : <><SettingsEditor branch={scope.branch_id} owner={scope.role === "owner"} />{scope.role === "owner" && <BookingPolicyEditor branch={scope.branch_id} />}</>)}</main>;
}

function MenuEditor({ branch }: { branch: string }) {
  const base = `/branches/${branch}/menu`;
  const [categories, setCategories] = useState<Category[]>([]);
  const [items, setItems] = useState<MenuItem[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [selectedCategory, setSelectedCategory] = useState("");
  const [selectedItem, setSelectedItem] = useState("");
  const [archive, setArchive] = useState(false);
  const [search, setSearch] = useState("");
  useEffect(() => {
    let active = true;
    Promise.all([all<Category>(base + "/categories"), all<MenuItem>(base + "/items")]).then(([c, i]) => { if (active) { setCategories(c); setItems(i); setLoaded(true); setError(""); } }).catch(cause => { if (active) setError(cause.message); });
    return () => { active = false; };
  }, [base, attempt]);
  const refresh = () => setAttempt(a => a + 1);
  const saved = () => { setMessage("Changes saved. Public menu reflects the committed data on refresh."); refresh(); };
  const category = categories.find(c => c.id === selectedCategory);
  const item = items.find(i => i.id === selectedItem);
  if (error) return <div role="alert" className="error"><p>{error}</p><button onClick={refresh}>Reload menu editor</button></div>;
  if (!loaded) return <p role="status">Loading menu configuration…</p>;
  return <><p role="status">{message}</p><div className="admin-columns"><section className="panel"><h2>Categories</h2><label>Choose category to edit<select value={selectedCategory} onChange={e => setSelectedCategory(e.target.value)}><option value="">New category</option>{categories.map(c => <option value={c.id} key={c.id}>{c.name}{c.archived ? " (archived)" : ""}</option>)}</select></label><SaveForm key={`${category?.id ?? "new"}:${category?.version ?? 0}`} path={base + "/categories" + (category ? `/${category.id}` : "")} version={category?.version} onSaved={saved} onRefresh={refresh} confirmArchive={!category?.archived} payload={data => ({ name: text(data, "name"), sort_order: numeric(data, "sort_order"), archived: checked(data, "archived") })}><h3>{category ? "Edit category" : "Create category"}</h3><Text name="name" label="Category name" value={category?.name} required /><NumberField name="sort_order" label="Category display order" value={category?.sort_order} /><Check name="archived" label="Archived category" value={category?.archived ?? false} /><p className="muted small">Move or archive all child items before archiving a category. Names stay reserved.</p></SaveForm></section>
    <section className="panel"><h2>{item ? "Edit dish" : "Create dish"}</h2><label>Choose dish to edit<select value={selectedItem} onChange={e => setSelectedItem(e.target.value)}><option value="">New dish</option>{items.map(i => <option value={i.id} key={i.id}>{i.name}{i.archived ? " (archived)" : ""}</option>)}</select></label><SaveForm key={`${item?.id ?? "new"}:${item?.version ?? 0}`} path={base + "/items" + (item ? `/${item.id}` : "")} version={item?.version} onSaved={saved} onRefresh={refresh} confirmArchive={!item?.archived} payload={data => ({ name: text(data, "name"), category_id: text(data, "category_id"), description: text(data, "description"), price_paise: rupeesToPaise(text(data, "price")), currency: "INR", sort_order: numeric(data, "sort_order"), dietary_tags: data.getAll("dietary_tags"), image_asset: text(data, "image_asset") || null, available: checked(data, "available"), archived: checked(data, "archived") })}><Text name="name" label="Dish name" value={item?.name} required /><label>Dish category<select name="category_id" defaultValue={item?.category_id ?? ""} required><option value="" disabled>Select category</option>{categories.map(c => <option key={c.id} value={c.id}>{c.name}{c.archived ? " (archived)" : ""}</option>)}</select></label><label>Description<textarea name="description" maxLength={1000} defaultValue={item?.description} /></label><Text name="price" label="Price in INR" value={item ? (item.price_paise / 100).toFixed(2) : ""} required max={12} /><NumberField name="sort_order" label="Dish display order" value={item?.sort_order} /><fieldset><legend>Supplied dietary labels</legend>{["vegetarian", "vegan", "contains-egg"].map(tag => <label key={tag} className="check-label"><input type="checkbox" name="dietary_tags" value={tag} defaultChecked={item?.dietary_tags.includes(tag)} />{tag.replaceAll("-", " ")}</label>)}</fieldset><label>Local illustrative photo<select name="image_asset" defaultValue={item?.image_asset ?? ""}><option value="">Plate placeholder</option><option value="pizza.jpg">Pizza · Taryn Elliott</option><option value="noodles.jpg">Noodles · Nano Erdozain</option><option value="brownie.jpg">Brownie · Razane Adra</option></select></label><Check name="available" label="Available" value={item?.available ?? true} /><Check name="archived" label="Archived dish" value={item?.archived ?? false} /><p className="muted small">Unavailable dishes remain visible with a label. Archived dishes are hidden publicly. Prices are fictional; no tax or billing calculation.</p></SaveForm></section></div>
    <section className="panel"><h2>Saved dishes</h2><div className="menu-tools"><label>Search saved dishes<input value={search} maxLength={100} onChange={e => setSearch(e.target.value)} /></label><label className="check-label"><input type="checkbox" checked={archive} onChange={e => setArchive(e.target.checked)} />Show archived dishes</label></div><ul className="record-list">{items.filter(i => (archive || !i.archived) && i.name.toLowerCase().includes(search.toLowerCase())).map(i => <li key={i.id}><div><strong>{i.name}</strong><span>{money(i.price_paise)} · {i.archived ? "Archived" : i.available ? "Available" : "Temporarily unavailable"}</span></div><button className="button secondary" onClick={() => { setSelectedItem(i.id); window.scrollTo({ top: 0, behavior: "smooth" }); }}>Edit {i.name}</button></li>)}</ul>{!items.length && <p>No dishes yet. Create a category, then your first dish.</p>}</section></>;
}

function SettingsEditor({ branch, owner }: { branch: string; owner: boolean }) {
  const base = `/branches/${branch}`;
  const [settings, setSettings] = useState<Settings | null>(null);
  const [hours, setHours] = useState<Hours | null>(null);
  const [areas, setAreas] = useState<Area[]>([]);
  const [tables, setTables] = useState<DiningTable[]>([]);
  const [areaId, setAreaId] = useState("");
  const [tableId, setTableId] = useState("");
  const [exceptionId, setExceptionId] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  useEffect(() => {
    let active = true;
    Promise.all([api<Settings>(base + "/settings"), api<Hours>(base + "/hours"), all<Area>(base + "/areas"), all<DiningTable>(base + "/tables")]).then(([s, h, a, t]) => { if (active) { setSettings(s); setHours(h); setAreas(a); setTables(t); setError(""); } }).catch(cause => { if (active) setError(cause.message); });
    return () => { active = false; };
  }, [base, attempt]);
  const refresh = () => setAttempt(a => a + 1);
  const saved = () => { setMessage("Configuration saved and verified by the server."); refresh(); };
  if (error) return <div role="alert" className="error"><p>{error}</p><button onClick={refresh}>Reload settings</button></div>;
  if (!settings || !hours) return <p role="status">Loading configuration…</p>;
  const area = areas.find(a => a.id === areaId);
  const table = tables.find(t => t.id === tableId);
  const exception = hours.exceptions.find(e => e.id === exceptionId);
  return <><p role="status">{message}</p><section className="panel"><h2>Restaurant profile</h2><p>{settings.name} · {settings.timezone} · {settings.slug}</p>{owner ? <SaveForm key={`profile:${settings.profile.version}`} path={base + "/settings"} version={settings.profile.version} onSaved={saved} onRefresh={refresh} payload={data => ({ introduction: text(data, "introduction"), cuisine: text(data, "cuisine"), address: text(data, "address"), phone: text(data, "phone") })}><label>Restaurant introduction<textarea name="introduction" defaultValue={settings.profile.introduction} maxLength={1000} /></label><Text name="cuisine" label="Cuisine description" value={settings.profile.cuisine} /><Text name="address" label="Public location text" value={settings.profile.address} max={1000} /><Text name="phone" label="Fictional contact display" value={settings.profile.phone} max={32} /></SaveForm> : <p>Only the Owner can edit profile/contact information.</p>}</section>
    <div className="admin-columns"><section className="panel"><h2>Dining areas</h2><label>Choose area<select value={areaId} onChange={e => setAreaId(e.target.value)}><option value="">New area</option>{areas.map(a => <option key={a.id} value={a.id}>{a.name}{a.active ? "" : " (inactive)"}</option>)}</select></label><SaveForm key={`${area?.id}:${area?.version}`} path={base + "/areas" + (area ? `/${area.id}` : "")} version={area?.version} onSaved={saved} onRefresh={refresh} payload={data => ({ name: text(data, "name"), sort_order: numeric(data, "sort_order"), active: checked(data, "active") })}><Text name="name" label="Area name" value={area?.name} required /><NumberField name="sort_order" label="Area display order" value={area?.sort_order} /><Check name="active" label="Active area" value={area?.active ?? true} /><p className="muted small">Deactivate or move active tables before deactivating their area.</p></SaveForm></section>
    <section className="panel"><h2>Dining tables</h2><label>Choose table<select value={tableId} onChange={e => setTableId(e.target.value)}><option value="">New table</option>{tables.map(t => <option key={t.id} value={t.id}>{t.label} · {t.capacity} seats{t.active ? "" : " (inactive)"}</option>)}</select></label><SaveForm key={`${table?.id}:${table?.version}`} path={base + "/tables" + (table ? `/${table.id}` : "")} version={table?.version} onSaved={saved} onRefresh={refresh} payload={data => ({ label: text(data, "label"), area_id: text(data, "area_id"), capacity: numeric(data, "capacity"), active: checked(data, "active") })}><Text name="label" label="Table label" value={table?.label} required max={40} /><label>Dining area<select name="area_id" defaultValue={table?.area_id ?? ""} required><option value="" disabled>Select area</option>{areas.map(a => <option key={a.id} value={a.id}>{a.name}{a.active ? "" : " (inactive)"}</option>)}</select></label><NumberField name="capacity" label="Guest capacity" value={table?.capacity ?? 2} min={1} max={20} /><Check name="active" label="Active table" value={table?.active ?? true} /><p className="muted small">Setup only. This does not show live occupancy or reservation availability.</p></SaveForm></section></div>
    <section className="panel"><h2>Weekly opening hours</h2><p>Branch local time: {settings.timezone}. Removing all periods marks a day closed.</p><WeeklyEditor key={hours.version} base={base} hours={hours} onSaved={saved} onRefresh={refresh} /></section>
    <section className="panel"><h2>Dated closures and replacement hours</h2><label>Choose dated change<select value={exceptionId} onChange={e => setExceptionId(e.target.value)}><option value="">New dated change</option>{hours.exceptions.map(e => <option key={e.id} value={e.id}>{e.local_date} · {e.active ? e.closed ? "Closed" : "Replacement hours" : "Inactive"}</option>)}</select></label><ExceptionEditor key={`${exception?.id}:${exception?.version}`} base={base} exception={exception} onSaved={saved} onRefresh={refresh} /></section>
  </>;
}

function PeriodFields({ periods, onChange, label }: { periods: Period[]; onChange: (p: Period[]) => void; label: string }) {
  return <div>{periods.map((p, index) => <div className="period-row" key={index}><label>{label} opening {index + 1}<input type="time" required value={p.opens_at.slice(0, 5)} onChange={e => onChange(periods.map((v, i) => i === index ? { ...v, opens_at: e.target.value } : v))} /></label><label>{label} closing {index + 1}<input type="time" required value={p.closes_at.slice(0, 5)} onChange={e => onChange(periods.map((v, i) => i === index ? { ...v, closes_at: e.target.value } : v))} /></label><button className="button secondary" type="button" onClick={() => onChange(periods.filter((_, i) => i !== index))}>Remove period {index + 1}</button></div>)}{periods.length < 4 && <button className="button secondary" type="button" onClick={() => onChange([...periods, { opens_at: "12:00", closes_at: "16:00" }])}>Add {label.toLowerCase()} period</button>}</div>;
}

function WeeklyEditor({ base, hours, onSaved, onRefresh }: { base: string; hours: Hours; onSaved: () => void; onRefresh: () => void }) {
  const [weekly, setWeekly] = useState<Weekly[]>(hours.weekly);
  return <SaveForm path={base + "/hours"} version={hours.version} onSaved={onSaved} onRefresh={onRefresh} payload={() => ({ weekly })}>{days.map((day, weekday) => <fieldset className="day-hours" key={day}><legend>{day}</legend><PeriodFields label={day} periods={weekly.filter(p => p.weekday === weekday)} onChange={periods => setWeekly([...weekly.filter(p => p.weekday !== weekday), ...periods.map(p => ({ ...p, weekday }))])} /></fieldset>)}</SaveForm>;
}

function ExceptionEditor({ base, exception, onSaved, onRefresh }: { base: string; exception?: Exception; onSaved: () => void; onRefresh: () => void }) {
  const [closed, setClosed] = useState(exception?.closed ?? true);
  const [periods, setPeriods] = useState<Period[]>(exception?.intervals ?? []);
  return <SaveForm path={base + "/hours/exceptions" + (exception ? `/${exception.id}` : "")} version={exception?.version} onSaved={onSaved} onRefresh={onRefresh} payload={data => ({ ...(!exception ? { local_date: text(data, "local_date") } : {}), closed, active: checked(data, "active"), intervals: closed ? [] : periods })}><label>Local service date<input type="date" name="local_date" defaultValue={exception?.local_date} required disabled={!!exception} /></label><label className="check-label"><input type="checkbox" checked={closed} onChange={e => setClosed(e.target.checked)} />Closed for this date</label>{!closed && <PeriodFields label="Replacement" periods={periods} onChange={setPeriods} />}<Check name="active" label="Active dated change" value={exception?.active ?? true} /><p className="muted small">An active dated change replaces the whole weekly schedule for that date. Deactivate to restore the weekly schedule.</p></SaveForm>;
}
