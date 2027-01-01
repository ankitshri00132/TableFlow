export class ApiError extends Error {
  constructor(public status: number, message: string, public code?: string, public correlationId?: string) { super(message); }
}

export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      ...options, credentials: "same-origin", cache: "no-store",
    });
  } catch {
    throw new ApiError(0, "Cannot reach the service. Check your connection and try again.");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(response.status, body?.message ?? "Service unavailable. Please try again.", body?.code, body?.correlation_id);
  }
  return response.status === 204 ? undefined as T : response.json();
}

export async function mutate<T>(path: string, body?: unknown, method: "POST" | "PATCH" = "POST", key?: string): Promise<T> {
  // Fresh token also recovers from another tab rotating its CSRF token.
  const { csrf_token } = await api<{ csrf_token: string }>("/auth/csrf");
  return api<T>(path, {
    method,
    headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf_token, ...(key ? { "Idempotency-Key": key } : {}) },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
}

export type Identity = {
  user_id: string;
  email: string;
  scopes: { organization_id: string; branch_id: string; branch_name: string; role: string }[];
};
