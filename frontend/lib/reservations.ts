export const publicBranch = "/public/branches/juniper-table";
export const businessZone = "Asia/Kolkata";

export type Terms = {
  schema_version: number; mode: string; max_party: number; slot_minutes: number;
  horizon_days: number; lead_minutes: number; dining_minutes: number; reset_minutes: number;
  hold_minutes: number; grace_minutes: number;
};
export type Reservation = {
  handle: string; state: string; version: number; reference: string | null; starts_at: string;
  expires_at: string | null; server_time: string; timezone: string; party_size: number;
  policy_version: number; terms: Terms; table?: string; source?: string;
};
export type Contact = { name: string; phone: string; notes: string; acknowledged: boolean };
export type Slot = { starts_at: string; service_start: string; service_end: string; available: boolean };
export type Availability = {
  date: string; timezone: string; terms: Terms; slots: Slot[];
  policy_version: number; schedule_version: number; exception_version: number; oversized: boolean;
};
export function dateInNoida(date = new Date()) {
  return new Intl.DateTimeFormat("en-CA", { dateStyle: "short", timeZone: businessZone })
    .format(date);
}
export function slotTime(value: string) {
  return new Intl.DateTimeFormat("en-IN", { hour: "2-digit", minute: "2-digit",
    hourCycle: "h23", timeZone: businessZone }).format(new Date(value));
}
export function bookingTime(value: string) {
  return new Intl.DateTimeFormat("en-IN", { dateStyle: "medium", timeStyle: "short",
    hourCycle: "h23", timeZone: businessZone }).format(new Date(value));
}
export function selection(result: Availability, slot: Slot, party: number) {
  return {
    starts_at: slot.starts_at, party_size: party, policy_version: result.policy_version,
    schedule_version: result.schedule_version, exception_version: result.exception_version,
  };
}
export function contactFrom(form: HTMLFormElement): Contact {
  const data = new FormData(form);
  return {
    name: String(data.get("name")), phone: String(data.get("phone")),
    notes: String(data.get("notes") ?? ""), acknowledged: data.has("acknowledged"),
  };
}
export function message(error: unknown) {
  return error instanceof Error ? error.message : "Could not complete the request.";
}
export type Retry = { intent: string; key: string };
export function retryKey(previous: Retry | null, target: string, body: unknown): Retry {
  const intent = JSON.stringify([target, body]);
  return previous?.intent === intent ? previous : { intent, key: crypto.randomUUID() };
}

