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
  parshad: string | null; about: string | null; photo: string | null;
  total: number; open: number; closed: number; avg_hours: number | null; events: Event[];
};

export function WardView({ number }: { number: string }) {
  const { t, locale } = useText();
  const [ward, setWard] = useState<Ward | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api<Ward>(`/public/wards/${encodeURIComponent(number)}`).then(
      (w) => { if (active) { setWard(w); setError(null); } },
      (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [number, t]);

  const hindi = locale === "hi";
  return (
    <PublicPage title={ward ? `${t.ward} ${ward.ward_no}` : t.ward} help={ward ? `${(hindi && ward.name_hi) || ward.name} · ${(hindi && ward.zone_hi) || ward.zone}` : undefined} wide>
      <ErrorNote text={error} />
      {!ward ? (error ? null : <Loading text={t.wait} />) : (
        <>
          <div className="grid gap-4 md:grid-cols-2">
            <Card title={t.parshadWord}>
              <div className="flex items-center gap-4">
                <Face ward={ward.ward_no} photo={ward.photo} name={ward.parshad ?? t.parshadWord} />
                <p className="font-display text-2xl leading-tight text-brand">{ward.parshad ?? t.noParshad}</p>
              </div>
              {ward.about ? <p className="mt-3 whitespace-pre-wrap text-sm">{ward.about}</p> : null}
              <div className="mt-4 flex flex-wrap gap-3 text-sm">
                <Link href="/complain" className="flex min-h-12 items-center gap-2 rounded-xl bg-brand px-5 font-medium text-on-brand hover:bg-[var(--brand-2)]"><Icon name="plus" />{t.goComplain}</Link>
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
          <h2 className="pt-2 font-display text-2xl text-brand">{t.events}</h2>
          {ward.events.length === 0 ? <Empty icon="news" text={t.noEvents} /> : null}
          <div className="grid items-start gap-4 md:grid-cols-2">
          {ward.events.map((e) => (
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
        </>
      )}
    </PublicPage>
  );
}
