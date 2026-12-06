"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { Icon } from "@/components/icon";
import { NewsCard, type News } from "@/components/news-card";
import { Kites, Palace } from "@/components/palace";
import { ArchIcon, control } from "@/components/polaris/ui";
import { PublicPage } from "@/components/public-page";
import { WardMap } from "@/components/ward-map";
import { api } from "@/lib/api";
import { useText } from "@/lib/browser";
import { kindIcon } from "@/lib/kinds";
import { litWindows } from "@/lib/palace";
import { useSwitches } from "@/lib/switches";
import { findWards, type Ward } from "@/lib/wards";

export type Stats = { total: number; open: number; closed: number; avg_hours: number | null };
type Category = { id: number; parent_id: number | null; name_en: string; name_hi: string };

export default function Home() {
  const { t, locale } = useText();
  const neha = useSwitches().neha !== false;
  const router = useRouter();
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

  function track(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    // After the #, so the number is never sent to a server as part of an address.
    router.push(`/track#${encodeURIComponent(String(new FormData(event.currentTarget).get("code") ?? "").trim())}`);
  }

  const found = catalog ? findWards(catalog.wards, search) : [];
  const kinds = (catalog?.categories ?? []).filter((c) => c.parent_id === null);
  const steps = [["edit", t.how1, t.how1Text], ["tools", t.how2, t.how2Text], ["check", t.how3, t.how3Text]] as const;
  const trust = [["camera", t.trust1, t.trust1Text], ["bell", t.trust2, t.trust2Text], ["lock", t.trust3, t.trust3Text]] as const;
  const numbers = stats ? ([["list", t.kpiTotal, stats.total], ["tools", t.openWork, stats.open], ["check", t.status_CLOSED, stats.closed], ["clock", t.avgHours, stats.avg_hours ?? "–"]] as const) : [];
  const heading = "font-display text-2xl text-brand sm:text-3xl";
  const hero = (
    <section className="night relative overflow-hidden">
      <div className="mx-auto grid max-w-6xl grid-cols-1 gap-x-8 px-4 lg:grid-cols-[1fr_1.05fr]">
        <div className="rise flex flex-col justify-center gap-6 pt-12 pb-4 lg:pt-20 lg:pb-32">
          <h1 className="font-display text-4xl leading-[1.15] text-balance sm:text-5xl lg:text-6xl">{t.heroTitle}</h1>
          <p className="max-w-md text-lg text-[#f6dccf]">{t.heroText}</p>
          <div className="flex flex-wrap gap-3">
            <Link href="/complain" className="flex min-h-13 items-center gap-2 rounded-2xl bg-[#f9cf74] px-6 font-semibold text-[#380f20] shadow-lift hover:bg-[#ffe09a]"><Icon name="plus" />{t.goComplain}</Link>
            {neha ? <Link href="/talk-to-neha" className="flex min-h-13 items-center gap-2 rounded-2xl border border-white/40 px-6 font-semibold hover:bg-white/10"><Icon name="mic" />{t.nehaTitle}</Link> : null}
          </div>
          <form onSubmit={track} className="flex max-w-md flex-col gap-2">
            <label htmlFor="quick-track" className="text-sm text-[#f6dccf]">{t.quickTrack}</label>
            <span className="flex rounded-2xl border border-white/30 bg-white/10 p-1 focus-within:border-[#f9cf74]">
              <input id="quick-track" name="code" required maxLength={20} autoComplete="off" placeholder="JNN-0012130" className="min-h-11 min-w-0 flex-1 bg-transparent px-3 text-white !shadow-none placeholder:text-[#f3d3c6] focus:outline-none" />
              <button type="submit" className="flex min-h-11 items-center gap-2 rounded-xl bg-white/15 px-4 text-sm font-semibold hover:bg-white/25"><Icon name="search" size={18} />{t.track}</button>
            </span>
          </form>
        </div>
        <figure className="relative -mx-4 flex flex-col justify-end overflow-hidden lg:mx-0 lg:pb-20">
          <Kites />
          <Palace lit={stats ? litWindows(stats.closed, stats.total) : 0} className="mx-auto block w-full max-w-2xl" />
        </figure>
      </div>
    </section>
  );
  return (
    <PublicPage title={t.heroTitle} wide hero={hero}>
      {stats ? (
        <section aria-label={t.cityNumbers} className="rise relative z-10 -mt-12 rounded-3xl border border-line bg-card p-2 shadow-lift sm:-mt-16 lg:-mt-20">
          <div className="grid grid-cols-2 lg:grid-cols-4">
            {numbers.map(([icon, name, value]) => (
              <div key={name} className="flex items-center gap-3 p-4">
                <span className="hidden size-11 shrink-0 place-items-center rounded-2xl bg-wall text-rose sm:grid"><Icon name={icon} /></span>
                <p className="flex flex-col"><strong className="font-display text-3xl leading-none font-normal text-brand">{value}</strong><span className="text-sm text-ink-2">{name}</span></p>
              </div>
            ))}
          </div>
          {stats.total > 0 ? <p className="flex items-center gap-2 border-t border-line px-4 py-3 text-sm text-ink-2"><span aria-hidden="true" className="size-3 shrink-0 rounded-full bg-[#f9cf74] ring-2 ring-[var(--gold)]" />{t.palaceText} {Math.round((stats.closed / stats.total) * 100)}%</p> : null}
        </section>
      ) : null}
      {kinds.length > 0 ? (
        <section aria-labelledby="kinds" className="flex flex-col gap-4 pt-4">
          <div><h2 id="kinds" className={heading}>{t.kindsAsk}</h2><p className="mt-1 text-ink-2">{t.kindsHelp}</p></div>
          <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
            {kinds.map((c) => (
              <li key={c.id}>
                <Link href={`/complain#type-${c.id}`} className="lift flex h-full min-h-32 flex-col items-center justify-center gap-3 rounded-2xl border border-line bg-card p-4 text-center text-sm font-medium shadow-soft">
                  <ArchIcon icon={kindIcon(c.name_en)} size={60} />
                  {locale === "hi" ? c.name_hi : c.name_en}
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      <section aria-labelledby="how" className="flex flex-col gap-4 pt-6">
        <h2 id="how" className={heading}>{t.howTitle}</h2>
        <ol className="grid gap-4 md:grid-cols-3">
          {steps.map(([icon, name, words], n) => (
            <li key={name} className="jaali overflow-hidden rounded-3xl bg-wall p-6 text-brand">
              <span className="flex items-center gap-3"><span aria-hidden="true" className="font-display text-5xl leading-none text-rose">{n + 1}</span><Icon name={icon} size={28} /></span>
              <strong className="mt-4 block text-lg">{name}</strong><span className="text-ink-2">{words}</span>
            </li>
          ))}
        </ol>
      </section>
      <section aria-labelledby="ward" className="grid gap-5 rounded-3xl border border-line bg-card p-5 shadow-soft sm:p-8 lg:grid-cols-[1fr_1.4fr]">
        <div className="flex min-h-0 flex-col gap-4">
          <div><h2 id="ward" className={heading}>{t.findWard}</h2><p className="mt-1 text-ink-2">{t.wardsHelp}</p></div>
          <input type="search" aria-label={t.wardSearch} placeholder={t.wardSearch} className={`${control} min-h-13 w-full`} value={search} maxLength={60} onChange={(e) => setSearch(e.target.value)} />
          <p role="status" className="sr-only">{catalog ? `${t.ward}: ${found.length}` : ""}</p>
          <ul className="grid max-h-72 grid-cols-2 content-start gap-2 overflow-y-auto pr-1 lg:max-h-[26rem]">
            {found.map((w) => (
              <li key={w.id}>
                <Link href={`/ward/${w.ward_no}`} className="lift flex min-h-16 flex-col justify-center rounded-xl border border-line px-3 py-2 text-sm">
                  <strong className="tabular-nums">{t.ward} {w.ward_no}</strong>
                  <span className="truncate text-ink-2">{w.name}</span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
        <WardMap marked={search.trim() ? new Set(found.map((w) => w.ward_no)) : null} />
      </section>
      {neha ? <section aria-labelledby="neha" className="dusk jaali grid items-center gap-6 overflow-hidden rounded-3xl p-6 sm:p-10 md:grid-cols-2">
        <div className="flex flex-col items-start gap-4">
          <h2 id="neha" className="font-display text-3xl sm:text-4xl">{t.nehaHome}</h2>
          <p className="text-[#f6dccf]">{t.nehaAbout}</p>
          <span className="flex flex-wrap gap-3">
            <Link href="/talk-to-neha" className="flex min-h-12 items-center gap-2 rounded-2xl bg-[#f9cf74] px-5 font-semibold text-[#380f20] hover:bg-[#ffe09a]"><Icon name="mic" />{t.nehaTitle}</Link>
            <Link href="/call-back" className="flex min-h-12 items-center gap-2 rounded-2xl border border-white/40 px-5 font-semibold hover:bg-white/10"><Icon name="phone" />{t.callInstead}</Link>
          </span>
        </div>
        <ul aria-hidden="true" className="flex flex-col gap-3 text-sm">
          {[[t.nehaSay1, false], [t.nehaSay2, true], [t.nehaSay3, false]].map(([words, mine]) => (
            <li key={String(words)} className={`max-w-[85%] rounded-2xl px-4 py-3 ${mine ? "self-end bg-[#f9cf74] text-[#380f20]" : "self-start bg-white/12"}`}>{words}</li>
          ))}
        </ul>
      </section> : null}
      {news.length > 0 ? (
        <section aria-labelledby="news" className="flex flex-col gap-4 pt-4">
          <div className="flex items-baseline justify-between"><h2 id="news" className={heading}>{t.newsTitle}</h2><Link href="/events" className="flex items-center gap-1 py-2 text-sm font-medium text-rose hover:underline">{t.allNews}<Icon name="arrow" size={16} /></Link></div>
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{news.map((n) => <li key={n.id}><NewsCard item={n} /></li>)}</ul>
        </section>
      ) : null}
      <ul className="grid gap-6 border-t border-line pt-8 md:grid-cols-3">
        {trust.map(([icon, name, words]) => (
          <li key={name} className="flex gap-4"><ArchIcon icon={icon} /><span><strong className="block">{name}</strong><span className="text-sm text-ink-2">{words}</span></span></li>
        ))}
      </ul>
    </PublicPage>
  );
}
