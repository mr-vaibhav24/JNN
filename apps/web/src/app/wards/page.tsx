"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { control, Empty, Loading } from "@/components/polaris/ui";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { WardMap } from "@/components/ward-map";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import { findWards } from "@/lib/wards";

type Ward = { ward_no: number; name: string; name_hi: string | null; zone: string; zone_hi: string | null };

export default function WardsPage() {
  const { t, locale } = useText();
  const [wards, setWards] = useState<Ward[] | null>(null);
  const [search, setSearch] = useState("");
  const [zone, setZone] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api<Ward[]>("/public/wards").then(
      (w) => { if (active) { setWards(w); setError(null); } }, (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [t]);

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
            <input aria-label={t.wardSearch} placeholder={t.wardSearch} className={`${control} min-h-12 min-w-64 flex-1`} value={search} maxLength={60} onChange={(e) => setSearch(e.target.value)} />
            <select aria-label={t.zones} className={`${control} min-h-12`} value={zone} onChange={(e) => setZone(e.target.value)}>
              <option value="">{t.allZones}</option>
              {zones.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
            </select>
          </div>
          <p role="status" className="text-sm text-ink-2">{t.wardsWord}: {groups.reduce((n, g) => n + g.wards.length, 0)}</p>
          <WardMap marked={marked} />
          {groups.length === 0 ? <Empty icon="map" text={t.noData} /> : null}
          {groups.map((g) => (
            <section key={g.code} aria-label={g.name} className="flex flex-col gap-2">
              <h2 className="text-lg font-semibold">{g.name}</h2>
              <ul className="grid grid-cols-2 gap-2 sm:grid-cols-3 md:grid-cols-5">
                {g.wards.map((w) => (
                  <li key={w.ward_no}>
                    <Link href={`/ward/${w.ward_no}`} className="flex min-h-16 flex-col justify-center rounded-lg border border-line bg-card px-3 py-2 text-sm hover:-translate-y-0.5 hover:border-[var(--brand-jaipur)] hover:shadow-md">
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
