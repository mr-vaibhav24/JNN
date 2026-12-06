// Addresses and the key come from the server's own settings; the browser never sees the key.
const SPEECH = process.env.JNN_SPEECH_URL ?? "http://127.0.0.1:8002";
const API = process.env.JNN_API_URL ?? "http://127.0.0.1:8000";

/** On a developer's own computer anyone may try; in production only a logged-in DEV_ADMIN. */
export async function isDeveloper(request: Request, get: typeof fetch = fetch): Promise<boolean> {
  if (process.env.NODE_ENV !== "production") return true;
  const login = request.headers.get("authorization");
  if (!login?.startsWith("Bearer ")) return false;
  try {
    const me = await get(`${API}/api/v1/auth/me`, { headers: { authorization: login }, cache: "no-store", signal: AbortSignal.timeout(3000) });
    if (!me.ok) return false;
    const body: unknown = await me.json();
    return typeof body === "object" && body !== null && "role" in body && body.role === "DEV_ADMIN";
  } catch {
    return false;
  }
}

/** Passes one request to the speech server, with its key. */
export async function toSpeech(path: string, init: RequestInit): Promise<Response> {
  const key = process.env.JNN_SPEECH_KEY;
  if (!key) return Response.json({ detail: "speech_not_set" }, { status: 503 });
  try {
    const answer = await fetch(`${SPEECH}${path}`, {
      ...init, cache: "no-store", redirect: "error", signal: AbortSignal.timeout(120_000),
      headers: { ...init.headers, authorization: `Bearer ${key}` },
    });
    return new Response(answer.body, { status: answer.status, headers: { "content-type": answer.headers.get("content-type") ?? "application/json" } });
  } catch {
    return Response.json({ detail: "speech_down" }, { status: 503 });
  }
}
