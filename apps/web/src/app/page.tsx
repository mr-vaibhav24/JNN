"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Card, control, Kpi } from "@/components/polaris/ui";
import { PublicPage } from "@/components/public-page";
import { api } from "@/lib/api";
import { useText } from "@/lib/browser";
import { findWards, type Ward } from "@/lib/wards";

export type Stats = { total: number; open: number; closed: number; avg_hours: number | null };

export default function Home() {
  const { t } = useText();
  const [wards, setWards] = useState<Ward[] | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [search, setSearch] = useState("");

  useEffect(() => {
    let active = true;
    // The buttons still work if the numbers cannot be loaded.
    api<{ wards: Ward[] }>("/public/catalog").then((c) => { if (active) setWards(c.wards); }, () => undefined);
    api<Stats>("/public/stats").then((s) => { if (active) setStats(s); }, () => undefined);
    return () => { active = false; };
  }, []);

  const found = wards ? findWards(wards, search) : [];
  const links = [["/track", t.goTrack], ["/privacy", t.goPrivacy], ["/worker", t.goWorker], ["/staff", t.goStaff]] as const;
  return (
    <PublicPage title={t.title}>
      <section className="flex flex-col gap-3 rounded-2xl bg-[var(--brand-jaipur)] p-6 text-white">
        <h2 className="text-2xl font-semibold">{t.heroTitle}</h2>
        <p>{t.heroText}</p>
        <Link href="/complain" className="self-start rounded-lg bg-white px-5 py-3 font-semibold text-[#303030]">{t.goComplain}</Link>
        <Link href="/talk-to-neha" className="self-start py-2 underline">{t.nehaTitle}</Link>
      </section>
      {stats ? (
        <section aria-label={t.cityNumbers} className="grid grid-cols-2 gap-3">
          <Kpi label={t.kpiTotal} value={stats.total} />
          <Kpi label={t.openWork} value={stats.open} />
          <Kpi label={t.status_CLOSED} value={stats.closed} />
          <Kpi label={t.avgHours} value={stats.avg_hours ?? "–"} />
        </section>
      ) : null}
      <Card title={t.findWard}>
        <input aria-label={t.wardSearch} placeholder={t.wardSearch} className={`${control} w-full`} value={search} maxLength={60} onChange={(e) => setSearch(e.target.value)} />
        <p role="status" className="sr-only">{wards ? `${t.ward}: ${found.length}` : ""}</p>
        <ul className="mt-3 grid max-h-72 grid-cols-2 gap-2 overflow-y-auto sm:grid-cols-3">
          {found.map((w) => (
            <li key={w.id}>
              <Link href={`/ward/${w.ward_no}`} className="flex min-h-12 flex-col rounded-lg border border-line px-3 py-2 text-sm transition-colors hover:bg-subdued">
                <strong>{t.ward} {w.ward_no}</strong>
                <span className="text-ink-2">{w.name}</span>
              </Link>
            </li>
          ))}
        </ul>
      </Card>
      <nav aria-label={t.menu} className="grid grid-cols-2 gap-3">
        {links.map(([href, text]) => (
          <Link key={href} href={href} className="rounded-xl border border-line bg-card p-4 text-sm font-medium">{text}</Link>
        ))}
      </nav>
    </PublicPage>
  );
}
