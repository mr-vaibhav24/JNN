export type Health = "up" | "down";

/** Only a correct answer within 2 seconds counts as "up". */
export async function checkHealth(url: string, get: typeof fetch = fetch): Promise<Health> {
  try {
    const response = await get(url, { cache: "no-store", redirect: "error", signal: AbortSignal.timeout(2000) });
    if (!response.ok) return "down";
    const body: unknown = await response.json();
    return typeof body === "object" && body !== null && "status" in body && body.status === "ok" ? "up" : "down";
  } catch {
    return "down";
  }
}

/** The speech models a server says it uses. */
export type Models = { hearing: string; voice: string; device: string };

/** The models in use, or null when the speech server does not answer correctly. */
export async function checkModels(url: string, get: typeof fetch = fetch): Promise<Models | null> {
  try {
    const response = await get(url, { cache: "no-store", redirect: "error", signal: AbortSignal.timeout(2000) });
    if (!response.ok) return null;
    const body: unknown = await response.json();
    if (typeof body !== "object" || body === null) return null;
    const { status, hearing, voice, device } = body as Record<string, unknown>;
    if (status !== "ok" || typeof hearing !== "string" || typeof voice !== "string" || typeof device !== "string") return null;
    return { hearing, voice, device };
  } catch {
    return null;
  }
}
