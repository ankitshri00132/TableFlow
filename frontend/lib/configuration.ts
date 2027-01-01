export type Category = { id: string; version: number; name: string; sort_order: number; archived: boolean };
export type MenuItem = { id: string; version: number; category_id: string; name: string; description: string; price_paise: number; currency: string; dietary_tags: string[]; image_asset: string | null; sort_order: number; available: boolean; archived: boolean };
export type PublicMenu = { categories: { id: string; name: string; items: MenuItem[] }[] };
export type Profile = { version: number; introduction: string; cuisine: string; address: string; phone: string };
export type Settings = { name: string; timezone: string; slug: string; profile: Profile };
export type Period = { opens_at: string; closes_at: string };
export type Weekly = Period & { weekday: number };
export type Exception = { id: string; version: number; local_date: string; closed: boolean; active: boolean; intervals: Period[] };
export type Hours = { version: number; weekly: Weekly[]; exceptions: Exception[] };
export type PublicBranch = Omit<Profile, "version"> & { name: string; timezone: string; hours_configured: boolean; weekly: Weekly[]; exceptions: Omit<Exception, "id" | "version" | "active">[] };
export type Area = { id: string; version: number; name: string; sort_order: number; active: boolean };
export type DiningTable = { id: string; version: number; area_id: string; label: string; capacity: number; active: boolean };
export const days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
export const money = (paise: number) => new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(paise / 100);
export const assetPath = (asset: string | null) => ["pizza.jpg", "noodles.jpg", "brownie.jpg"].includes(asset ?? "") ? `/menu-assets/${asset}` : "/menu-assets/placeholder.svg";
export function rupeesToPaise(value: string): number {
  if (!/^\d+(\.\d{1,2})?$/.test(value)) throw new Error("Enter a price with at most two decimal places.");
  const [whole, fraction = ""] = value.split(".");
  const paise = Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
  if (!Number.isSafeInteger(paise) || paise < 1 || paise > 10000000) throw new Error("Price must be between ₹0.01 and ₹100,000.");
  return paise;
}
