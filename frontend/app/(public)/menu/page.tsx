import { PublicRestaurant } from "@/components/public-restaurant";

export default function MenuPage() {
  return <main id="main" className="public-content"><header className="page-intro"><p className="eyebrow">Juniper Table · The menu</p><h1>A little of everything.<br /><em>Made for your table.</em></h1><p>Indian, Italian, Continental and Asian flavours, with something sweet to finish.</p></header><PublicRestaurant view="menu" /></main>;
}
