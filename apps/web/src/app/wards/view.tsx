"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { control, Empty, Loading } from "@/components/polaris/ui";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { loadMap, WardMap } from "@/components/ward-map";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import { findWards } from "@/lib/wards";

export type Ward = { ward_no: number; name: string; name_hi: string | null; zone: string; zone_hi: string | null };

/** The list comes with the page when the server could read it; otherwise the phone asks for it. */
export function WardsView({ first }: { first: Ward[] | null }) {
  const { t, locale } = useText();
  const [wards, setWards] = useState<Ward[] | null>(first);
  const [search, setSearch] = useState("");
  const [zone, setZone] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    loadMap().catch(() => undefined); // at the same time as the list, not after it
    if (first) return;
    api<Ward[]>("/public/wards").then(
      (w) => { if (active) { setWards(w); setError(null); } }, (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [t, first]);

  const hindi = locale === "hi";
  const zones = [...new Map((wards ?? []).map((w) => [w.zone, (hindi && w.zone_hi) || w.zone]))].sort(([a], [b]) => a.localeCompare(b, undefined, { numeric: true }));
  const found = findWards((wards ?? []).map((w) => ({ ...w, name: (hindi && w.name_hi) || w.name })), search);
  const groups = zones.filter(([code]) => !zone || code === zone).map(([code, name]) => ({ code, name, wards: found.filter((w) => w.zone === code) })).filter((g) => g.wards.length > 0);
  const marked = search.trim() || zone ? new Set(groups.flatMap((g) => g.wards.map((w) => w.ward_no))) : null;
  return (
    <PublicPage title={t.wardsTitle} help={t.wardsHelp} wide>
      <ErrorNote text={error} />
      {!wards ? (error ? null : <Loading text={t.wait} />) : (
        <>
          <div className="flex flex-wrap gap-3">
            <input type="search" aria-label={t.wardSearch} placeholder={t.wardSearch} className={`${control} min-h-13 w-full min-w-0 flex-1 sm:min-w-64`} value={search} maxLength={60} onChange={(e) => setSearch(e.target.value)} />
            <select aria-label={t.zones} className={`${control} min-h-13 min-w-44`} value={zone} onChange={(e) => setZone(e.target.value)}>
              <option value="">{t.allZones}</option>
              {zones.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
            </select>
          </div>
          <p role="status" className="text-sm text-ink-2">{t.wardsWord}: {groups.reduce((n, g) => n + g.wards.length, 0)}</p>
          <div className="rounded-3xl border border-line bg-card p-4 shadow-soft sm:p-6"><WardMap marked={marked} /></div>
          {groups.length === 0 ? <Empty icon="map" text={t.noData} /> : null}
          {groups.map((g) => (
            <section key={g.code} aria-label={g.name} className="flex flex-col gap-3">
              <h2 className="font-display text-xl text-brand">{g.name}</h2>
              <ul className="grid grid-cols-2 gap-2 sm:grid-cols-3 md:grid-cols-5">
                {g.wards.map((w) => (
                  <li key={w.ward_no}>
                    <Link href={`/ward/${w.ward_no}`} className="lift flex min-h-16 flex-col justify-center rounded-xl border border-line bg-card px-4 py-2 text-sm shadow-soft">
                      <strong className="tabular-nums">{t.ward} {w.ward_no}</strong><span className="truncate text-ink-2">{w.name}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </>
      )}
    </PublicPage>
  );
}
