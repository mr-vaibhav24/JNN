"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Face } from "@/app/staff/events/my-photo";
import { Icon } from "@/components/icon";
import { Card, Empty, Kpi, Loading } from "@/components/polaris/ui";
import { ErrorNote, PublicPage, showDay } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";

type Event = { id: string; title: string; description: string; event_date: string; photos: string[] };
type Ward = {
  ward_no: number; name: string; name_hi: string | null; zone: string; zone_hi: string | null;
  parshad: string | null; about: string | null; photo: string | null; covers?: string[];
  total: number; open: number; closed: number; avg_hours: number | null; events: Event[];
};

export function WardView({ number }: { number: string }) {
  const { t, locale } = useText();
  const [ward, setWard] = useState<Ward | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    let active = true;
    api<Ward>(`/public/wards/${encodeURIComponent(number)}`).then(
      (w) => { if (active) { setWard(w); setError(null); } },
      (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [number, t]);

  const hindi = locale === "hi";
  const today = new Date().toISOString().slice(0, 10);
  const coming = ward ? [...ward.events.filter((e) => e.event_date >= today)].reverse() : []; // soonest first
  const past = ward ? ward.events.filter((e) => e.event_date < today) : [];
  const gallery = past.flatMap((e) => e.photos.map((p, n) => ({ src: `/api/v1/public/events/${e.id}/photos/${p}`, alt: `${e.title} ${n + 1}` }))).slice(0, 12);
  const link = ward && typeof window !== "undefined" ? `${window.location.origin}/W${ward.ward_no}` : "";
  return (
    <PublicPage title={ward ? `${t.ward} ${ward.ward_no}` : t.ward} help={ward ? `${(hindi && ward.name_hi) || ward.name} · ${(hindi && ward.zone_hi) || ward.zone}` : undefined} wide>
      <ErrorNote text={error} />
      {!ward ? (error ? null : <Loading text={t.wait} />) : (
        <>
          {(ward.covers ?? []).length > 0 ? (
            <ul aria-label={t.wardGallery} className="flex snap-x snap-mandatory gap-3 overflow-x-auto pb-2">
              {(ward.covers ?? []).map((c, n) => (
                <li key={c} className="w-[85%] shrink-0 snap-start sm:w-[48%]">
                  {/* eslint-disable-next-line @next/next/no-img-element -- photos come from our own server */}
                  <img src={`/api/v1/public/wards/${ward.ward_no}/covers/${c}`} alt={`${t.ward} ${ward.ward_no} · ${n + 1}`} className="aspect-video w-full rounded-3xl object-cover shadow-soft" />
                </li>
              ))}
            </ul>
          ) : null}
          <div className="grid gap-4 md:grid-cols-2">
            <Card title={t.parshadWord}>
              <div className="flex items-center gap-4">
                <Face ward={ward.ward_no} photo={ward.photo} name={ward.parshad ?? t.parshadWord} />
                <p className="font-display text-2xl leading-tight text-brand">{ward.parshad ?? t.noParshad}</p>
              </div>
              {ward.about ? <p className="mt-3 whitespace-pre-wrap text-sm">{ward.about}</p> : null}
              <div className="mt-4 flex flex-wrap gap-3 text-sm">
                <Link href={`/complain?ward=${ward.ward_no}`} className="flex min-h-12 items-center gap-2 rounded-xl bg-brand px-5 font-medium text-on-brand hover:bg-[var(--brand-2)]"><Icon name="plus" />{t.goComplain}</Link>
                <Link href="/call-back" className="flex min-h-12 items-center gap-2 rounded-xl border border-line px-5 font-medium hover:border-rose hover:bg-subdued"><Icon name="phone" />{t.callTitle}</Link>
              </div>
            </Card>
            <div className="grid grid-cols-2 gap-3">
              <Kpi label={t.kpiTotal} value={ward.total} icon="list" />
              <Kpi label={t.openWork} value={ward.open} icon="tools" tone="progress" />
              <Kpi label={t.status_CLOSED} value={ward.closed} icon="check" tone="closed" />
              <Kpi label={t.avgHours} value={ward.avg_hours ?? "–"} icon="clock" tone="approval" />
            </div>
          </div>
          <p className="flex flex-wrap items-center gap-3 rounded-2xl border border-line bg-card p-4 text-sm shadow-soft">
            <Icon name="news" /><span className="text-ink-2">{t.wardShare}</span>
            <code className="font-mono font-medium text-brand">{link.replace(/^https?:\/\//, "")}</code>
            <button type="button" onClick={() => void navigator.clipboard?.writeText(link).then(() => setCopied(true), () => undefined)}
              className="flex min-h-11 items-center gap-2 rounded-xl px-3 font-medium text-rose hover:bg-subdued"><Icon name={copied ? "check" : "copy"} size={16} />{copied ? t.copied : t.wardCopy}</button>
          </p>
          {ward.events.length === 0 ? <><h2 className="pt-2 font-display text-2xl text-brand">{t.events}</h2><Empty icon="news" text={t.noEvents} /></> : null}
          {([[t.wardComing, coming], [t.wardPast, past]] as const).map(([title, list]) => list.length === 0 ? null : (
          <section key={title} className="flex flex-col gap-4">
          <h2 className="pt-2 font-display text-2xl text-brand">{title}</h2>
          <div className="grid items-start gap-4 md:grid-cols-2">
          {list.map((e) => (
            <Card key={e.id} title={e.title}>
              <p className="text-sm text-ink-2">{showDay(e.event_date, locale)}</p>
              <p className="mt-2 whitespace-pre-wrap text-sm">{e.description}</p>
              {e.photos.length > 0 ? (
                <div className="mt-3 grid grid-cols-2 gap-2">
                  {e.photos.map((p, n) => (
                    // eslint-disable-next-line @next/next/no-img-element -- photos come from our own server
                    <img key={p} src={`/api/v1/public/events/${e.id}/photos/${p}`} alt={`${e.title} ${n + 1}`} loading="lazy" className="aspect-square w-full rounded-xl object-cover" />
                  ))}
                </div>
              ) : null}
            </Card>
          ))}
          </div>
          </section>
          ))}
          {gallery.length > 0 ? (
            <section className="flex flex-col gap-4">
              <h2 className="pt-2 font-display text-2xl text-brand">{t.wardGallery}</h2>
              <ul className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4">
                {gallery.map((g) => (
                  // eslint-disable-next-line @next/next/no-img-element -- photos come from our own server
                  <li key={g.src}><img src={g.src} alt={g.alt} loading="lazy" className="aspect-square w-full rounded-2xl object-cover" /></li>
                ))}
              </ul>
            </section>
          ) : null}
        </>
      )}
    </PublicPage>
  );
}
