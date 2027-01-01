"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export function ServiceStatus() {
  const [message, setMessage] = useState("Connecting to the restaurant service…");
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    api<{ name: string; timezone: string; stage: string }>("/public/info").then((info) => {
      if (active) { setMessage(`${info.name} service connected · ${info.timezone}`); setFailed(false); }
    }).catch((error: Error) => { if (active) { setMessage(error.message); setFailed(true); } });
    return () => { active = false; };
  }, [attempt]);
  return (
    <div>
      <p role="status" className={failed ? "error" : "status"}>{message}</p>
      {failed && <button className="button secondary" onClick={() => setAttempt(attempt + 1)}>Try again</button>}
    </div>
  );
}
