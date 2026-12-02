"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Card, Kpi } from "@/components/polaris/ui";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";

type Event = { id: string; title: string; description: string; event_date: string; photos: string[] };
type Ward = {
  ward_no: number; name: string; name_hi: string | null; zone: string; zone_hi: string | null;
  parshad: string | null; about: string | null;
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
    <PublicPage title={ward ? `${t.ward} ${ward.ward_no}` : t.ward}>
      <ErrorNote text={error} />
      {!ward ? (error ? null : <p>{t.wait}</p>) : (
        <>
          <p>{(hindi && ward.name_hi) || ward.name} · {(hindi && ward.zone_hi) || ward.zone}</p>
          <Card title={t.parshadWord}>
            <p className="font-medium">{ward.parshad ?? t.noParshad}</p>
            {ward.about ? <p className="mt-2 whitespace-pre-wrap text-sm">{ward.about}</p> : null}
          </Card>
          <div className="grid grid-cols-2 gap-3">
            <Kpi label={t.kpiTotal} value={ward.total} />
            <Kpi label={t.openWork} value={ward.open} />
            <Kpi label={t.status_CLOSED} value={ward.closed} />
            <Kpi label={t.avgHours} value={ward.avg_hours ?? "–"} />
          </div>
          <Link href="/complain" className="rounded-lg bg-brand px-4 py-3 text-center font-medium text-on-brand">{t.goComplain}</Link>
          <h2 className="text-xl font-semibold">{t.events}</h2>
          {ward.events.length === 0 ? <p>{t.noEvents}</p> : null}
          {ward.events.map((e) => (
            <Card key={e.id} title={e.title}>
              <p className="text-sm text-ink-2">{showDay(e.event_date, locale)}</p>
              <p className="mt-2 whitespace-pre-wrap text-sm">{e.description}</p>
              {e.photos.length > 0 ? (
                <div className="mt-3 grid grid-cols-2 gap-2">
                  {e.photos.map((p, n) => (
                    // eslint-disable-next-line @next/next/no-img-element -- photos come from our own server
                    <img key={p} src={`/api/v1/public/events/${e.id}/photos/${p}`} alt={`${e.title} ${n + 1}`} loading="lazy" className="aspect-square w-full rounded-lg object-cover" />
                  ))}
                </div>
              ) : null}
            </Card>
          ))}
        </>
      )}
    </PublicPage>
  );
}

function showDay(value: string, locale: "en" | "hi"): string {
  return new Date(`${value}T00:00:00Z`).toLocaleDateString(locale === "hi" ? "hi-IN" : "en-IN", { timeZone: "UTC", dateStyle: "long" });
}
