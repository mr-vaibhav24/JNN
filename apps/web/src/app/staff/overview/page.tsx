"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { BarList, TrendChart } from "@/components/charts";
import { Icon, type IconName } from "@/components/icon";
import { Card, Empty, Kpi, KpiRow, Loading } from "@/components/polaris/ui";
import { ErrorNote, label, showTime } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import { eventIcon } from "@/lib/kinds";
import type { Overview } from "@/lib/reports";
import { useStaff } from "../context";

type Summary = Record<"total" | "todo" | "in_progress" | "waiting" | "closed" | "delayed" | "escalated" | "needs_worker", number>;
type Data = { summary: Summary; overview: Overview; moves: number; calls: number };

export default function OverviewPage() {
  const { t, locale } = useText();
  const { me, query } = useStaff();
  const [data, setData] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      api<Summary>(`/staff/summary?${query}`, { login: true }),
      api<Overview>(`/staff/overview?${query}`, { login: true }),
      api<unknown[]>("/staff/moves", { login: true }),
      api<unknown[]>(`/staff/callbacks?${query}`, { login: true }),
    ]).then(
      ([summary, overview, moves, calls]) => { if (active) { setData({ summary, overview, moves: moves.length, calls: calls.length }); setError(null); } },
      (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [query, t]);

  const s = data?.summary;
  const needs: [string, number, string, IconName][] = data && s ? ([
    [t.lateWork, s.delayed, "/staff?show=late", "warning"],
    [t.noWorkerWork, s.needs_worker, "/staff", "user"],
    [t.movesWaiting, data.moves, "/staff", "arrow"],
    [t.callsWaiting, data.calls, "/staff/callbacks", "phone"],
  ] as [string, number, string, IconName][]).filter(([, n]) => n > 0) : [];
  return (
    <>
      <div className="dusk overflow-hidden rounded-3xl">
        <div className="jaali flex flex-wrap items-end justify-between gap-4 p-6 sm:p-8">
          <div><p className="text-sm text-[#f9cf74]">{t.hello}, {me.full_name}</p><h1 className="font-display text-3xl sm:text-4xl">{t.overview}</h1><p className="mt-1 max-w-xl text-sm text-[#f6dccf]">{t.overviewHelp}</p></div>
          {s && s.total > 0 ? <p className="flex items-center gap-4"><span className="font-display text-5xl text-[#f9cf74]">{Math.round((s.closed / s.total) * 100)}%</span><span className="text-sm text-[#f6dccf]">{t.status_CLOSED}<span className="block tabular-nums">{s.closed}/{s.total}</span></span></p> : null}
        </div>
      </div>
      <ErrorNote text={error} />
      {!data || !s ? (error ? null : <Loading text={t.wait} />) : (
        <>
          <KpiRow>
            <Kpi label={t.kpiTotal} value={s.total} icon="list" href="/staff" />
            <Kpi label={t.status_IN_PROGRESS} value={s.in_progress} icon="tools" tone="progress" href="/staff" />
            <Kpi label={t.late} value={s.delayed} icon="warning" tone="delayed" href="/staff?show=late" />
            <Kpi label={t.status_CLOSED} value={s.closed} icon="check" tone="closed" href="/staff" />
          </KpiRow>
          <div className="grid gap-4 lg:grid-cols-3">
            <div className="lg:col-span-2"><Card icon="chart" title={`${t.chartTitle} · ${t.days30}`}><TrendChart days={data.overview.days} /></Card></div>
            <Card icon="bell" title={t.needNow}>
              {needs.length === 0 ? <p className="flex items-center gap-2 text-sm text-[var(--closed)]"><Icon name="check" />{t.allGood}</p> : (
                <ul className="flex flex-col gap-2">
                  {needs.map(([name, n, href, icon]) => (
                    <li key={name}>
                      <Link href={href} className="lift flex min-h-14 items-center gap-3 rounded-xl border border-line px-3 text-sm">
                        <span className="grid size-9 place-items-center rounded-xl bg-[var(--delayed-bg)] text-[var(--delayed)]"><Icon name={icon} size={18} /></span><span className="flex-1">{name}</span><strong className="text-lg tabular-nums">{n}</strong>
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>
          <div className="grid gap-4 lg:grid-cols-2">
            <Card icon="list" title={t.kindsTitle}>
              {data.overview.kinds.length === 0 ? <p className="text-sm text-ink-2">{t.noData}</p> : (
                <BarList items={data.overview.kinds.slice(0, 6).map((k) => ({ key: k.id, name: locale === "hi" ? k.name_hi : k.name_en, value: k.total, note: `${t.openWork}: ${k.open}` }))} />
              )}
            </Card>
            <Card icon="history" title={t.latest}>
              {data.overview.steps.length === 0 ? <Empty icon="history" text={t.nothingYet} /> : (
                <ul className="flex flex-col gap-3 text-sm">
                  {data.overview.steps.slice(0, 8).map((x, n) => (
                    <li key={n} className="flex gap-3">
                      <span className="grid size-9 shrink-0 place-items-center rounded-full bg-wall text-rose"><Icon name={eventIcon(x.kind)} size={18} /></span>
                      <span className="min-w-0"><strong className="font-mono text-xs">{x.ticket_code}</strong> · {label(t, "event", x.kind)}<span className="block text-ink-2">{t.ward} {x.ward_no} · {showTime(x.at, locale)}</span></span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>
        </>
      )}
    </>
  );
}
