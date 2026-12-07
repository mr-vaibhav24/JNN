// Search engines (Google and others). Off until the launch is approved (docs/LIVE.md, step 12):
// JNN_SEARCH_ENGINES=on on the live server. Pages for staff, workers and developers, and pages
// with a person's own complaint or link, are never shown in search, even when it is on.

export const PRIVATE = ["/staff", "/dev", "/worker", "/approve", "/login", "/track", "/survey", "/api"];

export function searchOn(): boolean {
  return process.env.JNN_SEARCH_ENGINES === "on";
}

export function isPrivate(path: string): boolean {
  return PRIVATE.some((p) => path === p || path.startsWith(`${p}/`));
}

/** The answer's X-Robots-Tag, or null where search engines may show the page. */
export function robotsHeader(path: string, on = searchOn()): string | null {
  return on && !isPrivate(path) ? null : "noindex, nofollow";
}

export function siteUrl(): string {
  return (process.env.JNN_SITE_URL ?? "http://localhost:3000").replace(/\/$/, "");
}

/** Public pages that do not change with the person. Each ward's page is added from the list of wards. */
export const PUBLIC_PAGES = ["/", "/complain", "/wards", "/events", "/services", "/talk-to-neha", "/call-back", "/help", "/about", "/privacy"];
