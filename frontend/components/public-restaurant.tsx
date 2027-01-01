"use client";

import Image from "next/image";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { assetPath, days, money, type PublicBranch, type PublicMenu } from "@/lib/configuration";

function DishImage({ asset, name }: { asset: string | null; name: string }) {
  const [failed, setFailed] = useState(false);
  return <Image className="dish-image" src={failed ? "/menu-assets/placeholder.svg" : assetPath(asset)} alt={failed || !asset ? `Illustrated plate placeholder for ${name}` : `Illustrative stock photograph for ${name}`} width={800} height={560} unoptimized onError={() => setFailed(true)} />;
}

export function PublicRestaurant({ view }: { view: "summary" | "menu" | "location" }) {
  const [branch, setBranch] = useState<PublicBranch | null>(null);
  const [menu, setMenu] = useState<PublicMenu | null>(null);
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const result = await api<PublicBranch>("/public/branches/juniper-table");
        const dishes = view === "menu" ? await api<PublicMenu>("/public/branches/juniper-table/menu") : null;
        if (active) { setBranch(result); setMenu(dishes); setError(""); }
      } catch (cause) { if (active) setError(cause instanceof Error ? cause.message : "Could not load restaurant information."); }
    }
    void load();
    window.addEventListener("focus", load);
    window.addEventListener("online", load);
    return () => { active = false; window.removeEventListener("focus", load); window.removeEventListener("online", load); };
  }, [attempt, view]);
  if (error) return <div className="error" role="alert"><p>{error}</p><button className="button secondary" onClick={() => setAttempt(attempt + 1)}>Retry restaurant information</button></div>;
  if (!branch || (view === "menu" && !menu)) return <p aria-live="polite">Loading restaurant information…</p>;
  if (view === "menu" && menu) {
    const filtered = menu.categories.filter(c => !category || c.id === category).map(c => ({ ...c, items: c.items.filter(i => `${i.name} ${i.description}`.toLocaleLowerCase().includes(search.toLocaleLowerCase())) }));
    return <>
      <div className="menu-tools"><div><label htmlFor="menu-search">Search dishes</label><input id="menu-search" type="search" maxLength={100} value={search} onChange={e => setSearch(e.target.value)} placeholder="Try paneer, pasta or coffee" /></div><div><label htmlFor="menu-category">Cuisine / category</label><select id="menu-category" value={category} onChange={e => setCategory(e.target.value)}><option value="">All categories</option>{menu.categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></div></div>
      <p className="muted small">Fictional INR menu prices. Speak to staff about allergies. Dietary labels are supplied for the sample recipes. Stock photographs are illustrative; plate illustrations mark items without a sample photo.</p>
      {!filtered.some(c => c.items.length) && <p className="panel">{menu.categories.length ? "No dishes match your search." : "Our menu has not been configured yet."}</p>}
      {filtered.filter(c => c.items.length).map(c => <section className="menu-section" key={c.id} aria-labelledby={`category-${c.id}`}><div className="section-title"><p className="eyebrow">From our kitchen</p><h2 id={`category-${c.id}`}>{c.name}</h2></div><div className="dish-grid">{c.items.map(i => <article className="dish-card" key={i.id}><DishImage asset={i.image_asset} name={i.name} /><div className="dish-copy"><div className="dish-title"><h3>{i.name}</h3><strong>{money(i.price_paise)}</strong></div><p>{i.description}</p><div className="tags">{i.dietary_tags.map(tag => <span key={tag}>{tag.replaceAll("-", " ")}</span>)}{!i.available && <span className="unavailable">Temporarily unavailable</span>}</div></div></article>)}</div></section>)}
      <p className="muted small">Photo credits: Taryn Elliott (pizza), Nano Erdozain (noodles), Razane Adra (brownie), via Pexels. <a href="/menu-assets/CREDITS.txt">Sources and license record</a>.</p>
    </>;
  }
  return <div className={view === "summary" ? "restaurant-summary" : "location-grid"}>
    <section className="panel"><p className="eyebrow">A table for every taste</p><h2>{view === "summary" ? "Many cuisines. One welcoming table." : "Find our fictional table."}</h2><p>{branch.introduction || "Restaurant introduction has not been configured yet."}</p><p className="cuisine-line">{branch.cuisine}</p><p><strong>{branch.address || "Location not configured"}</strong></p>{branch.phone && <p>{branch.phone} <span className="muted small">— fictional, nonfunctional contact placeholder</span></p>}<p className="muted small">One fictional location · {branch.timezone}</p></section>
    <section className="panel"><p className="eyebrow">Lunch &amp; dinner</p><h2>Opening hours</h2>{!branch.hours_configured ? <p>Hours have not been configured yet.</p> : <dl className="hours-list">{days.map((day, index) => <div key={day}><dt>{day}</dt><dd>{branch.weekly.filter(i => i.weekday === index).map(i => `${i.opens_at.slice(0, 5)}–${i.closes_at.slice(0, 5)}`).join(" / ") || "Closed"}</dd></div>)}</dl>}{branch.exceptions.length > 0 && <><h3>Dated changes</h3><ul>{branch.exceptions.map(e => <li key={e.local_date}>{e.local_date}: {e.closed ? "Closed" : e.intervals.map(i => `${i.opens_at.slice(0, 5)}–${i.closes_at.slice(0, 5)}`).join(" / ")}</li>)}</ul></>}<p className="auth-note">Online reservations are not available in this prototype yet. No booking or payment is accepted.</p></section>
  </div>;
}
