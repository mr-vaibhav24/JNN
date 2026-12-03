"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { BarList, TrendChart } from "@/components/charts";
import { Icon, type IconName } from "@/components/icon";
import { Card, Empty, Kpi, Loading, PageHead } from "@/components/polaris/ui";
import { ErrorNote, label, showTime } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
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
      <PageHead title={t.overview} help={`${t.hello}, ${me.full_name}. ${t.overviewHelp}`} />
      <ErrorNote text={error} />
      {!data || !s ? (error ? null : <Loading text={t.wait} />) : (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Kpi label={t.kpiTotal} value={s.total} icon="list" href="/staff" />
            <Kpi label={t.status_IN_PROGRESS} value={s.in_progress} icon="tools" tone="progress" href="/staff" />
            <Kpi label={t.late} value={s.delayed} icon="warning" tone="delayed" href="/staff?show=late" />
            <Kpi label={t.status_CLOSED} value={s.closed} icon="check" tone="closed" href="/staff" />
          </div>
          <div className="grid gap-4 lg:grid-cols-3">
            <div className="lg:col-span-2"><Card title={`${t.chartTitle} · ${t.days30}`}><TrendChart days={data.overview.days} /></Card></div>
            <Card title={t.needNow}>
              {needs.length === 0 ? <p className="flex items-center gap-2 text-sm text-[var(--closed)]"><Icon name="check" />{t.allGood}</p> : (
                <ul className="flex flex-col gap-2">
                  {needs.map(([name, n, href, icon]) => (
                    <li key={name}>
                      <Link href={href} className="flex min-h-12 items-center gap-3 rounded-lg border border-line px-3 text-sm hover:bg-subdued">
                        <Icon name={icon} /><span className="flex-1">{name}</span><strong className="tabular-nums">{n}</strong>
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>
          <div className="grid gap-4 lg:grid-cols-2">
            <Card title={t.kindsTitle}>
              {data.overview.kinds.length === 0 ? <p className="text-sm text-ink-2">{t.noData}</p> : (
                <BarList items={data.overview.kinds.slice(0, 6).map((k) => ({ key: k.id, name: locale === "hi" ? k.name_hi : k.name_en, value: k.total, note: `${t.openWork}: ${k.open}` }))} />
              )}
            </Card>
            <Card title={t.latest}>
              {data.overview.steps.length === 0 ? <Empty icon="history" text={t.nothingYet} /> : (
                <ol className="flex flex-col gap-3 text-sm">
                  {data.overview.steps.slice(0, 8).map((x, n) => (
                    <li key={n} className="flex gap-3">
                      <span aria-hidden="true" className="mt-1.5 size-2 shrink-0 rounded-full bg-brand" />
                      <span className="min-w-0"><strong>{x.ticket_code}</strong> · {label(t, "event", x.kind)}<span className="block text-ink-2">{t.ward} {x.ward_no} · {showTime(x.at, locale)}</span></span>
                    </li>
                  ))}
                </ol>
              )}
            </Card>
          </div>
        </>
      )}
    </>
  );
}
