export type Ward = { id: number; ward_no: number; name: string };

/** A number finds wards that start with it. Words are looked for in the name. */
export function findWards<T extends { ward_no: number; name: string }>(wards: T[], search: string): T[] {
  const text = search.trim().toLowerCase();
  if (/^\d+$/.test(text)) return wards.filter((w) => String(w.ward_no).startsWith(String(Number(text))));
  return wards.filter((w) => w.name.toLowerCase().includes(text));
}

/** How serious the delays are: the share of open complaints that are late. */
export function heat(open: number, late: number): "closed" | "progress" | "delayed" {
  if (late === 0) return "closed";
  return late / Math.max(open, 1) < 0.25 ? "progress" : "delayed";
}

export type CityRow = {
  id: number; ward_no: number; name: string; zone: string; parshad: string | null; parshad_phone: string | null;
  total: number; open: number; late: number; sent_up: number; closed: number; closed_this_month: number;
  goal: number | null; avg_hours: number | null;
};
export type Zone = { zone: string; wards: number; open: number; late: number; sentUp: number };

export function byZone(rows: CityRow[]): Zone[] {
  const zones = new Map<string, Zone>();
  for (const r of rows) {
    const z = zones.get(r.zone) ?? { zone: r.zone, wards: 0, open: 0, late: 0, sentUp: 0 };
    z.wards += 1;
    z.open += r.open;
    z.late += r.late;
    z.sentUp += r.sent_up;
    zones.set(r.zone, z);
  }
  return [...zones.values()].sort((a, b) => b.late - a.late || a.zone.localeCompare(b.zone));
}

/** Percent of the month's goal. Never above 100, so the bar stays inside its box. */
export function goalPercent(closed: number, goal: number | null): number | null {
  if (goal === null || goal === 0) return null;
  return Math.min(100, Math.round((closed / goal) * 100));
}
