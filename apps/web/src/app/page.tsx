"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Icon } from "@/components/icon";
import { NewsCard, type News } from "@/components/news-card";
import { Card, control } from "@/components/polaris/ui";
import { PublicPage } from "@/components/public-page";
import { WardMap } from "@/components/ward-map";
import { api } from "@/lib/api";
import { useText } from "@/lib/browser";
import { findWards, type Ward } from "@/lib/wards";

export type Stats = { total: number; open: number; closed: number; avg_hours: number | null };
type Category = { id: number; parent_id: number | null; name_en: string; name_hi: string };

export default function Home() {
  const { t, locale } = useText();
  const [catalog, setCatalog] = useState<{ wards: Ward[]; categories: Category[] } | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [news, setNews] = useState<News[]>([]);
  const [search, setSearch] = useState("");

  useEffect(() => {
    let active = true;
    // The buttons still work if the numbers cannot be loaded.
    api<{ wards: Ward[]; categories: Category[] }>("/public/catalog").then((c) => { if (active) setCatalog(c); }, () => undefined);
    api<Stats>("/public/stats").then((s) => { if (active) setStats(s); }, () => undefined);
    api<News[]>("/public/events").then((n) => { if (active) setNews(n.slice(0, 3)); }, () => undefined);
    return () => { active = false; };
  }, []);

  const found = catalog ? findWards(catalog.wards, search) : [];
  const kinds = (catalog?.categories ?? []).filter((c) => c.parent_id === null);
  const steps = [[t.how1, t.how1Text], [t.how2, t.how2Text], [t.how3, t.how3Text]] as const;
  const trust = [["tools", t.trust1, t.trust1Text], ["bell", t.trust2, t.trust2Text], ["lock", t.trust3, t.trust3Text]] as const;
  return (
    <PublicPage title={t.heroTitle} wide>
      <section className="grid gap-6 rounded-2xl bg-[var(--brand-jaipur)] p-6 text-white md:grid-cols-[3fr_2fr] md:p-10">
        <div className="rise flex flex-col justify-center gap-5">
          <p className="max-w-md text-xl leading-relaxed">{t.heroText}</p>
          <div className="flex flex-wrap gap-3">
            <Link href="/complain" className="flex min-h-12 items-center gap-2 rounded-lg bg-white px-5 font-semibold text-[#303030] hover:shadow-lg"><Icon name="plus" />{t.goComplain}</Link>
            <Link href="/talk-to-neha" className="flex min-h-12 items-center gap-2 rounded-lg border border-white px-5 font-semibold hover:bg-white/10"><Icon name="mic" />{t.nehaTitle}</Link>
            <Link href="/track" className="flex min-h-12 items-center gap-2 px-2 underline"><Icon name="search" />{t.goTrack}</Link>
          </div>
        </div>
        {stats ? (
          <section aria-label={t.cityNumbers} className="grid grid-cols-2 gap-3">
            {([[t.kpiTotal, stats.total], [t.openWork, stats.open], [t.status_CLOSED, stats.closed], [t.avgHours, stats.avg_hours ?? "–"]] as const).map(([name, value]) => (
              <div key={name} className="rise flex flex-col justify-between gap-2 rounded-xl bg-black/20 p-4">
                <p className="text-sm">{name}</p>
                <p className="text-3xl font-semibold tabular-nums">{value}</p>
              </div>
            ))}
          </section>
        ) : null}
      </section>
      {kinds.length > 0 ? (
        <section aria-labelledby="kinds" className="flex flex-col gap-3">
          <h2 id="kinds" className="text-lg font-semibold">{t.servicesTitle}</h2>
          <ul className="grid grid-cols-2 gap-2 sm:grid-cols-3 md:grid-cols-5">
            {kinds.map((c) => (
              <li key={c.id}>
                <Link href={`/complain#type-${c.id}`} className="flex min-h-14 items-center justify-between gap-2 rounded-lg border border-line bg-card px-3 py-2 text-sm font-medium hover:-translate-y-0.5 hover:border-[var(--brand-jaipur)] hover:shadow-md">
                  {locale === "hi" ? c.name_hi : c.name_en}<Icon name="arrow" size={16} />
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      <section aria-labelledby="how" className="flex flex-col gap-3">
        <h2 id="how" className="text-lg font-semibold">{t.howTitle}</h2>
        <ol className="grid gap-3 md:grid-cols-3">
          {steps.map(([name, words], n) => (
            <li key={name} className="flex gap-4 rounded-xl border border-line bg-card p-5">
              <span aria-hidden="true" className="grid size-9 shrink-0 place-items-center rounded-full bg-[var(--todo-bg)] font-semibold text-[var(--todo)]">{n + 1}</span>
              <span><strong className="block">{name}</strong><span className="text-sm text-ink-2">{words}</span></span>
            </li>
          ))}
        </ol>
      </section>
      <Card title={t.findWard}>
        <input aria-label={t.wardSearch} placeholder={t.wardSearch} className={`${control} min-h-12 w-full`} value={search} maxLength={60} onChange={(e) => setSearch(e.target.value)} />
        <p role="status" className="sr-only">{catalog ? `${t.ward}: ${found.length}` : ""}</p>
        <div className="mt-3"><WardMap marked={search.trim() ? new Set(found.map((w) => w.ward_no)) : null} /></div>
        <ul className="mt-2 grid max-h-72 grid-cols-2 gap-2 overflow-y-auto p-1 sm:grid-cols-3 md:grid-cols-5">
          {found.map((w) => (
            <li key={w.id}>
              <Link href={`/ward/${w.ward_no}`} className="flex min-h-16 flex-col justify-center rounded-lg border border-line px-3 py-2 text-sm hover:-translate-y-0.5 hover:border-[var(--brand-jaipur)] hover:shadow-md">
                <strong className="tabular-nums">{t.ward} {w.ward_no}</strong>
                <span className="truncate text-ink-2">{w.name}</span>
              </Link>
            </li>
          ))}
        </ul>
      </Card>
      {news.length > 0 ? (
        <section aria-labelledby="news" className="flex flex-col gap-3">
          <div className="flex items-baseline justify-between"><h2 id="news" className="text-lg font-semibold">{t.newsTitle}</h2><Link href="/events" className="py-2 text-sm underline">{t.allNews}</Link></div>
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{news.map((n) => <li key={n.id}><NewsCard item={n} /></li>)}</ul>
        </section>
      ) : null}
      <ul className="grid gap-3 rounded-2xl bg-[var(--neutral-bg)] p-5 md:grid-cols-3">
        {trust.map(([icon, name, words]) => (
          <li key={name} className="flex gap-3"><Icon name={icon} size={24} /><span><strong className="block">{name}</strong><span className="text-sm text-ink-2">{words}</span></span></li>
        ))}
      </ul>
      <Link href="/call-back" className="flex min-h-14 items-center justify-center gap-2 rounded-xl border border-line bg-card font-medium hover:shadow-md"><Icon name="phone" />{t.callInstead}</Link>
    </PublicPage>
  );
}
