import type { NextRequest } from "next/server";

export const dynamic = "force-dynamic";

async function forward(request: NextRequest) {
  const headers = new Headers();
  for (const key of ["cookie", "content-type", "origin", "x-csrf-token", "sec-fetch-site", "idempotency-key"]) {
    const value = request.headers.get(key);
    if (value) headers.set(key, value);
  }
  let body: Uint8Array<ArrayBuffer> | undefined;
  if (request.method !== "GET") {
    const reader = request.body?.getReader();
    const chunks: Uint8Array[] = [];
    let length = 0;
    if (reader) {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        length += value.byteLength;
        if (length > 8192) {
          await reader.cancel();
          return Response.json({ message: "Request is too large." }, { status: 413 });
        }
        chunks.push(value);
      }
    }
    body = new Uint8Array(length);
    let offset = 0;
    for (const chunk of chunks) { body.set(chunk, offset); offset += chunk.byteLength; }
  }
  // Read at request time: one build works with separate development/test environments.
  const backend = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";
  const url = new URL(request.nextUrl.pathname + request.nextUrl.search, backend);
  try {
    const upstream = await fetch(url, {
      method: request.method, headers, body,
      cache: "no-store", redirect: "manual", signal: AbortSignal.timeout(10_000),
    });
    const safeHeaders = new Headers({ "Cache-Control": "no-store" });
    for (const key of ["content-type", "x-correlation-id", "retry-after", "referrer-policy"]) {
      const value = upstream.headers.get(key);
      if (value) safeHeaders.set(key, value);
    }
    for (const cookie of upstream.headers.getSetCookie()) safeHeaders.append("set-cookie", cookie);
    return new Response(upstream.body, { status: upstream.status, headers: safeHeaders });
  } catch {
    return Response.json({ message: "Service unavailable. Please try again." }, {
      status: 503, headers: { "Cache-Control": "no-store" },
    });
  }
}

export const GET = forward;
export const POST = forward;
export const PATCH = forward;
