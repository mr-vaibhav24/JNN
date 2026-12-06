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

/** Counts about a hearing model on trial, from Neha's service (JNN-056). No words of callers. */
export type TrialReport = { live_calls: number; shadow_calls: number; compared: number; differ: number; alert: boolean; stopped: boolean; failed: number };

export async function checkTrial(url: string, get: typeof fetch = fetch): Promise<TrialReport | null> {
  try {
    const response = await get(url, { cache: "no-store", redirect: "error", signal: AbortSignal.timeout(2000) });
    if (!response.ok) return null;
    const body: unknown = await response.json();
    const trial = typeof body === "object" && body !== null ? (body as Record<string, unknown>).trial : null;
    if (typeof trial !== "object" || trial === null) return null;
    const t = trial as Record<string, unknown>;
    const numbers = ["live_calls", "shadow_calls", "compared", "differ", "failed"] as const;
    if (!numbers.every((k) => typeof t[k] === "number") || typeof t.alert !== "boolean" || typeof t.stopped !== "boolean") return null;
    return t as TrialReport;
  } catch {
    return null;
  }
}

/** The speech models a server says it uses. */
export type Models = { hearing: string; voice: string; device: string; trial: string | null };

/** The models in use, or null when the speech server does not answer correctly. */
export async function checkModels(url: string, get: typeof fetch = fetch): Promise<Models | null> {
  try {
    const response = await get(url, { cache: "no-store", redirect: "error", signal: AbortSignal.timeout(2000) });
    if (!response.ok) return null;
    const body: unknown = await response.json();
    if (typeof body !== "object" || body === null) return null;
    const { status, hearing, voice, device, trial } = body as Record<string, unknown>;
    if (status !== "ok" || typeof hearing !== "string" || typeof voice !== "string" || typeof device !== "string") return null;
    return { hearing, voice, device, trial: typeof trial === "string" ? trial : null };
  } catch {
    return null;
  }
}
