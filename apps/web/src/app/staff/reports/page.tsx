"use client";

import { useEffect, useState } from "react";
import { BarList, TrendChart } from "@/components/charts";
import { Icon } from "@/components/icon";
import { Badge, Button, Card, Kpi, Loading, PageHead, Table } from "@/components/polaris/ui";
import { ErrorNote } from "@/components/public-page";
import { api, errorText, saveFile } from "@/lib/api";
import { useText } from "@/lib/browser";
import { percent } from "@/lib/chart";
import type { Overview } from "@/lib/reports";
import { DailyFiles } from "../city/daily-files";
import { useStaff } from "../context";

type Worker = { id: string; name: string; ward_no: number; active: boolean; open: number; closed: number; late: number; avg_hours: number | null; avg_rating: number | null };
const MOST = 50;

export default function ReportsPage() {
  const { t, locale } = useText();
  const { admin, query } = useStaff();
  const [days, setDays] = useState(30);
  const [data, setData] = useState<{ days: number; overview: Overview; workers: Worker[] } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      api<Overview>(`/staff/overview?days=${days}&${query}`, { login: true }),
      api<Worker[]>(`/staff/workers?${query}`, { login: true }),
    ]).then(
      ([overview, workers]) => { if (active) { setData({ days, overview, workers }); setError(null); } },
      (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [days, query, t]);

  async function download(file: string) {
    setBusy(true);
    setError(null);
    try {
      await saveFile(`/staff/export/${file}?${query}`, `jnn-${file}`);
    } catch (e) {
      setError(errorText(e, t));
    }
    setBusy(false);
  }

  const o = data?.overview;
  const ranges = [[7, t.days7], [30, t.days30], [90, t.days90]] as const;
  const team = [...(data?.workers ?? [])].filter((w) => w.active).sort((a, b) => b.closed - a.closed || a.late - b.late).slice(0, MOST);
  return (
    <>
      <PageHead title={t.reports} help={t.reportsHelp}>
        <Button onClick={() => window.print()}>{t.print}</Button>
      </PageHead>
      <div role="group" aria-label={t.period} className="no-print flex self-start rounded-lg bg-[var(--neutral-bg)] p-1">
        {ranges.map(([n, name]) => <Button key={n} aria-pressed={days === n} kind={days === n ? "primary" : "secondary"} onClick={() => setDays(n)}>{name}</Button>)}
      </div>
      <ErrorNote text={error} />
      {!o || !data ? (error ? null : <Loading text={t.wait} />) : (
        <div aria-busy={data.days !== days} className={`flex flex-col gap-4 ${data.days !== days ? "opacity-60" : ""}`}>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Kpi label={t.closedInTime} value={o.closed} icon="check" tone="closed" />
            <Kpi label={t.notSentUp} value={o.closed ? `${percent(o.on_time, o.closed)}%` : "–"} icon="clock" tone="approval" help={`${o.on_time}/${o.closed}`} />
            <Kpi label={t.avgHours} value={o.avg_hours ?? "–"} icon="history" />
            <Kpi label={t.citizenRating} value={o.rating === null ? "–" : `${o.rating}/5`} icon="star" tone="progress" help={`${o.ratings} ${t.ratingsWord}`} />
          </div>
          <Card title={t.chartTitle}><TrendChart key={data.days} days={o.days} /></Card>
          <Card title={t.kindsTitle}>
            {o.kinds.length === 0 ? <p className="text-sm text-ink-2">{t.noData}</p> : (
              <BarList items={o.kinds.map((k) => ({ key: k.id, name: locale === "hi" ? k.name_hi : k.name_en, value: k.total, note: `${t.openWork}: ${k.open} · ${t.late}: ${k.late}` }))} />
            )}
          </Card>
          <h2 className="text-lg font-semibold">{t.teamResults}</h2>
          {team.length === 0 ? <p className="text-sm text-ink-2">{t.noWorkers}</p> : (
            <Table label={t.teamResults} head={[t.workerName, t.ward, t.status_CLOSED, t.openWork, t.late, t.avgHours, t.ratingShort]}>
              {team.map((w) => (
                <tr key={w.id} className="border-t border-line tabular-nums">
                  <td className="px-4 py-3 font-medium">{w.name}</td><td className="px-4 py-3">{w.ward_no}</td><td className="px-4 py-3">{w.closed}</td><td className="px-4 py-3">{w.open}</td>
                  <td className="px-4 py-3">{w.late > 0 ? <Badge tone="delayed">{w.late}</Badge> : 0}</td><td className="px-4 py-3">{w.avg_hours ?? "–"}</td><td className="px-4 py-3">{w.avg_rating ?? "–"}</td>
                </tr>
              ))}
            </Table>
          )}
          <div className="no-print flex flex-col gap-4">
            <Card title={t.downloads}>
              <div className="flex flex-wrap gap-2">
                {([["tickets", t.complaintsFile], ["workers", t.workersFile]] as const).flatMap(([kind, name]) => ([["xlsx", "Excel"], ["csv", "CSV"]] as const).map(([end, type]) => (
                  <Button key={kind + end} disabled={busy} onClick={() => download(`${kind}.${end}`)}><span className="flex items-center gap-2"><Icon name="download" size={18} />{name} · {type}</span></Button>
                )))}
              </div>
            </Card>
            {admin ? <DailyFiles /> : null}
          </div>
        </div>
      )}
    </>
  );
}
