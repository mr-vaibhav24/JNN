import { useEffect, useState } from "react";

/** What a developer admin has switched on or off, like Neha. */
export type Switches = Record<string, boolean>;

/** Only clear true/false answers count; anything else is left out, so it stays on. */
export function readSwitches(body: unknown): Switches {
  if (typeof body !== "object" || body === null || Array.isArray(body)) return {};
  return Object.fromEntries(Object.entries(body).filter((x): x is [string, boolean] => typeof x[1] === "boolean"));
}

/** The pages that belong to a switch. A link to one is hidden while it is off. */
const PAGES: Record<string, string> = { "/talk-to-neha": "neha" };

/** Drops the items whose page is switched off. */
export function onlyOn<T>(items: readonly T[], switches: Switches, href: (item: T) => string): T[] {
  return items.filter((item) => {
    const name = PAGES[href(item)];
    return name === undefined || switches[name] !== false;
  });
}

let asked: { at: number; answer: Promise<Switches> } | null = null;

/** Asks the server at most once a minute. A server that does not answer switches nothing off. */
export function loadSwitches(get: typeof fetch = fetch, now = Date.now()): Promise<Switches> {
  if (asked && now - asked.at < 60_000) return asked.answer;
  const answer = get("/api/v1/public/switches", { signal: AbortSignal.timeout(5000) })
    .then((r) => (r.ok ? r.json() : {}))
    .then(readSwitches, () => ({}));
  asked = { at: now, answer };
  return answer;
}

/** Everything counts as on until the server says otherwise. */
export function useSwitches(): Switches {
  const [switches, setSwitches] = useState<Switches>({});
  useEffect(() => {
    let active = true;
    loadSwitches().then((s) => { if (active) setSwitches(s); });
    return () => { active = false; };
  }, []);
  return switches;
}

/** Forgets the last answer, after a developer admin changed a switch. */
export function forgetSwitches(): void {
  asked = null;
}
