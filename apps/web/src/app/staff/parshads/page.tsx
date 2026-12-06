"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Icon } from "@/components/icon";
import { Badge, Button, control, Empty, Kpi, KpiRow, Loading, PageHead, Progress } from "@/components/polaris/ui";
import { ErrorNote } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import { goalPercent, heat, type CityRow } from "@/lib/wards";
import { WardForm } from "../city/ward-form";
import { useStaff } from "../context";

export default function ParshadsPage() {
  const { t } = useText();
  const { admin, openWard } = useStaff();
  const [rows, setRows] = useState<CityRow[] | null>(null);
  const [search, setSearch] = useState("");
  const [empty, setEmpty] = useState(false);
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
  const text = search.trim().toLowerCase();
  const shown = all.filter((r) => (!empty || !r.parshad) && (!text || String(r.ward_no) === text || `${r.name} ${r.parshad ?? ""}`.toLowerCase().includes(text)));
  const missing = all.filter((r) => !r.parshad).length;
  return (
    <>
      <PageHead title={t.parshads} help={t.parshadsHelp} />
      <ErrorNote text={error} />
      {!rows ? (error ? null : <Loading text={t.wait} />) : (
        <>
          <KpiRow>
            <Kpi label={t.wardsWord} value={all.length} icon="map" />
            <Kpi label={t.parshads} value={all.length - missing} icon="badge" tone="closed" />
            <Kpi label={t.noParshad} value={missing} icon="warning" tone={missing ? "delayed" : "neutral"} />
          </KpiRow>
          {editing ? <WardForm key={editing.id} row={editing} close={() => setEditing(null)} saved={() => { setEditing(null); setAgain((n) => n + 1); }} /> : null}
          <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-line bg-card p-3 text-sm shadow-soft">
            <input type="search" aria-label={t.citySearch} placeholder={t.citySearch} className={`${control} w-full min-w-0 flex-1 sm:min-w-64`} value={search} onChange={(e) => setSearch(e.target.value)} />
            <label className="flex min-h-11 items-center gap-2 px-1"><input type="checkbox" className="!mt-0" checked={empty} onChange={(e) => setEmpty(e.target.checked)} /> {t.onlyEmpty}</label>
          </div>
          {shown.length === 0 ? <Empty icon="badge" text={t.noData} /> : null}
          <ul className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {shown.map((r) => {
              const percent = goalPercent(r.closed_this_month, r.goal);
              return (
                <li key={r.id} className="flex flex-col gap-3 rounded-2xl border border-line bg-card p-5 text-sm shadow-soft">
                  <div className="flex items-center gap-3">
                    <span aria-hidden="true" className="grid h-13 w-12 shrink-0 place-items-center rounded-t-full rounded-b-lg bg-wall pt-1 font-semibold tabular-nums text-brand">{r.ward_no}</span>
                    <span className="min-w-0 flex-1"><strong className="block truncate">{r.parshad ?? t.noParshad}</strong><span className="text-ink-2">{t.ward} {r.ward_no} · {r.zone}</span></span>
                  </div>
                  {r.parshad_phone ? <a className="inline-flex min-h-11 items-center gap-2 text-rose underline" href={`tel:${r.parshad_phone}`}><Icon name="phone" size={18} />{r.parshad_phone}</a> : null}
                  <span className="flex flex-wrap gap-2"><Badge>{t.openWork}: {r.open}</Badge><Badge tone={heat(r.open, r.late)}>{t.late}: {r.late}</Badge></span>
                  <span className="flex flex-col gap-1"><span>{t.goal}: {r.closed_this_month}/{r.goal ?? "–"}</span>{percent === null ? null : <Progress value={percent} label={`${t.ward} ${r.ward_no}: ${t.goal}`} />}</span>
                  <span className="mt-auto flex flex-wrap items-center gap-2">
                    <Button onClick={() => { setEditing(r); window.scrollTo(0, 0); }}>{t.edit}</Button>
                    <Button onClick={() => void openWard(r.id)}>{t.openWard}</Button>
                    <Link href={`/ward/${r.ward_no}`} className="px-2 py-2 underline">{t.publicPage}</Link>
                  </span>
                </li>
              );
            })}
          </ul>
        </>
      )}
    </>
  );
}
