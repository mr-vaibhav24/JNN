"use client";

import { useEffect, useState } from "react";
import { Badge, Button, Card, control, Kpi, KpiRow, Loading, PageHead, Progress } from "@/components/polaris/ui";
import { Table } from "@/components/polaris/table";
import { ErrorNote } from "@/components/public-page";
import { WardMap } from "@/components/ward-map";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import { byZone, goalPercent, heat, type CityRow } from "@/lib/wards";
import { useStaff } from "../context";
import { WardForm } from "./ward-form";

export default function CityPage() {
  const { t } = useText();
  const { admin, openWard } = useStaff();
  const [rows, setRows] = useState<CityRow[] | null>(null);
  const [zone, setZone] = useState("");
  const [search, setSearch] = useState("");
  const [editing, setEditing] = useState<CityRow | null>(null);
  const [again, setAgain] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    if (!admin) return;
    api<CityRow[]>("/staff/city", { login: true }).then(
      (r) => { if (active) setRows(r); }, (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [admin, again, t]);

  if (!admin) return <ErrorNote text={t.error_allowed} />;

  const all = rows ?? [];
  const sum = (pick: (r: CityRow) => number) => all.reduce((n, r) => n + pick(r), 0);
  const text = search.trim().toLowerCase();
  const shown = all.filter((r) => (!zone || r.zone === zone)
    && (!text || String(r.ward_no) === text || `${r.name} ${r.parshad ?? ""}`.toLowerCase().includes(text)));
  return (
    <>
      <PageHead title={t.city} />
      <ErrorNote text={error} />
      {!rows ? (error ? null : <Loading text={t.wait} />) : (
        <>
          <KpiRow>
            <Kpi label={t.kpiTotal} icon="list" value={sum((r) => r.total)} />
            <Kpi label={t.openWork} icon="tools" tone="progress" value={sum((r) => r.open)} />
            <Kpi label={t.late} icon="clock" tone="delayed" value={sum((r) => r.late)} />
            <Kpi label={t.sentToNigam} icon="warning" tone="delayed" value={sum((r) => r.sent_up)} />
            <Kpi label={t.noParshad} icon="badge" value={all.filter((r) => !r.parshad).length} />
          </KpiRow>
          <Card icon="city" title={t.zones}>
            <div className="grid grid-cols-2 gap-2 lg:grid-cols-4">
              {byZone(all).map((z) => {
                const tone = heat(z.open, z.late);
                return (
                  <button key={z.zone} type="button" aria-pressed={zone === z.zone} onClick={() => setZone(zone === z.zone ? "" : z.zone)}
                    className="flex flex-col rounded-2xl border-2 border-transparent p-4 text-left text-sm hover:shadow-soft aria-pressed:border-current"
                    style={{ background: `var(--${tone}-bg)`, color: `var(--${tone})` }}>
                    <strong>{z.zone}</strong>
                    <span>{t.openWork}: {z.open} · {t.late}: {z.late}</span>
                  </button>
                );
              })}
            </div>
          </Card>
          <Card icon="map" title={t.mapTitle}>
            <WardMap tones={new Map(all.map((r) => [r.ward_no, heat(r.open, r.late)]))} marked={zone || text ? new Set(shown.map((r) => r.ward_no)) : null}
              about={(w) => {
                const row = all.find((r) => r.ward_no === w.ward_no);
                return row ? <span className="flex flex-wrap items-center gap-3">{row.parshad ?? t.noParshad} · {t.openWork}: {row.open} · {t.late}: {row.late} <Button onClick={() => void openWard(row.id)}>{t.openWard}</Button></span> : null;
              }} />
            <p className="mt-2 flex flex-wrap gap-2 text-sm"><Badge tone="closed">{t.mapNoLate}</Badge><Badge tone="progress">{t.mapSomeLate}</Badge><Badge tone="delayed">{t.mapManyLate}</Badge></p>
          </Card>
          {editing ? <WardForm key={editing.id} row={editing} close={() => setEditing(null)} saved={() => { setEditing(null); setAgain((n) => n + 1); }} /> : null}
          <input type="search" aria-label={t.citySearch} placeholder={t.citySearch} className={`${control} min-h-13`} value={search} onChange={(e) => setSearch(e.target.value)} />
          <Table label={t.city} head={[t.ward, t.parshadWord, t.openWork, t.late, t.sentToNigam, t.goal, ""]}>
                {shown.map((r) => {
                  const percent = goalPercent(r.closed_this_month, r.goal);
                  return (
                    <tr key={r.id} className="border-t border-line hover:bg-subdued">
                      <td className="px-4 py-2"><strong>{r.ward_no}</strong> · {r.name}</td>
                      <td className="px-4 py-2">{r.parshad ?? <Badge tone="delayed">{t.noParshad}</Badge>}</td>
                      <td className="px-4 py-2">{r.open}</td>
                      <td className="px-4 py-2"><Badge tone={heat(r.open, r.late)}>{r.late}</Badge></td>
                      <td className="px-4 py-2">{r.sent_up}</td>
                      <td className="min-w-28 px-4 py-2">{r.closed_this_month}/{r.goal ?? "–"}{percent === null ? null : <Progress value={percent} label={t.goal} />}</td>
                      <td className="whitespace-nowrap px-4 py-2">
                        <Button onClick={() => void openWard(r.id)}>{t.openWard}</Button>{" "}
                        <Button onClick={() => { setEditing(r); window.scrollTo(0, 0); }}>{t.edit}</Button>
                      </td>
                    </tr>
                  );
                })}
          </Table>
        </>
      )}
    </>
  );
}
