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
