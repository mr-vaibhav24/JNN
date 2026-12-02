"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Badge, Button, Card, control, Field, Kpi, Progress } from "@/components/polaris/ui";
import { useToast } from "@/components/polaris/toast";
import { ErrorNote } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import { byZone, goalPercent, heat, type CityRow } from "@/lib/wards";
import { useStaff } from "../context";
import { DailyFiles } from "./daily-files";

const wide = `${control} w-full`;

export default function CityPage() {
  const { t } = useText();
  const { admin, openWard } = useStaff();
  const toast = useToast();
  const [rows, setRows] = useState<CityRow[] | null>(null);
  const [zone, setZone] = useState("");
  const [search, setSearch] = useState("");
  const [editing, setEditing] = useState<CityRow | null>(null);
  const [again, setAgain] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    if (!admin) return;
    api<CityRow[]>("/staff/city", { login: true }).then(
      (r) => { if (active) setRows(r); }, (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [admin, again, t]);

  if (!admin) return <ErrorNote text={t.error_allowed} />;

  async function save(path: string, body?: unknown) {
    setBusy(true);
    setError(null);
    try {
      await api(`/staff/wards/${editing?.id}/${path}`, { login: true, method: "POST", body });
      toast(t.saved);
      setEditing(null);
      setAgain((n) => n + 1);
    } catch (e) {
      setError(errorText(e, t));
    }
    setBusy(false);
  }

  function saveParshad(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    if (editing?.parshad && !window.confirm(t.changeParshadAsk)) return;
    void save("parshad", { name: String(form.get("name")).trim(), mobile: String(form.get("mobile")) });
  }

  function saveGoal(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void save("goal", { target: Number(new FormData(event.currentTarget).get("target")) });
  }

  const all = rows ?? [];
  const sum = (pick: (r: CityRow) => number) => all.reduce((n, r) => n + pick(r), 0);
  const text = search.trim().toLowerCase();
  const shown = all.filter((r) => (!zone || r.zone === zone)
    && (!text || String(r.ward_no) === text || `${r.name} ${r.parshad ?? ""}`.toLowerCase().includes(text)));
  return (
    <>
      <h1 className="text-2xl font-semibold">{t.city}</h1>
      <ErrorNote text={error} />
      {!rows ? (error ? null : <p>{t.wait}</p>) : (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
            <Kpi label={t.kpiTotal} value={sum((r) => r.total)} />
            <Kpi label={t.openWork} value={sum((r) => r.open)} />
            <Kpi label={t.late} value={sum((r) => r.late)} />
            <Kpi label={t.sentToNigam} value={sum((r) => r.sent_up)} />
            <Kpi label={t.noParshad} value={all.filter((r) => !r.parshad).length} />
          </div>
          <Card title={t.zones}>
            <div className="grid grid-cols-2 gap-2 md:grid-cols-4">
              {byZone(all).map((z) => {
                const tone = heat(z.open, z.late);
                return (
                  <button key={z.zone} type="button" aria-pressed={zone === z.zone} onClick={() => setZone(zone === z.zone ? "" : z.zone)}
                    className="flex flex-col rounded-lg border-2 border-transparent p-3 text-left text-sm aria-pressed:border-current"
                    style={{ background: `var(--${tone}-bg)`, color: `var(--${tone})` }}>
                    <strong>{z.zone}</strong>
                    <span>{t.openWork}: {z.open} · {t.late}: {z.late}</span>
                  </button>
                );
              })}
            </div>
          </Card>
          {editing ? (
            <Card title={`${t.ward} ${editing.ward_no} · ${editing.name}`}>
              <div className="grid gap-6 md:grid-cols-2">
                <form key={`p${editing.id}`} className="flex flex-col gap-3" onSubmit={saveParshad}>
                  <Field label={`${t.parshadWord}: ${t.nameShort}`}><input className={wide} name="name" required minLength={2} maxLength={100} defaultValue={editing.parshad ?? ""} /></Field>
                  <Field label={t.mobile}><input className={wide} name="mobile" type="tel" required maxLength={16} defaultValue={editing.parshad_phone ?? ""} /></Field>
                  <Button kind="primary" type="submit" disabled={busy}>{t.saveParshad}</Button>
                  {editing.parshad ? <Button kind="danger" disabled={busy} onClick={() => { if (window.confirm(t.endParshadAsk)) void save("parshad/end"); }}>{t.endParshad}</Button> : null}
                </form>
                <form key={`g${editing.id}`} className="flex flex-col gap-3" onSubmit={saveGoal}>
                  <Field label={t.goalHelp}><input className={wide} name="target" type="number" required min={0} max={100000} defaultValue={editing.goal ?? ""} /></Field>
                  <Button kind="primary" type="submit" disabled={busy}>{t.saveGoal}</Button>
                  <Button onClick={() => setEditing(null)}>{t.back}</Button>
                </form>
              </div>
            </Card>
          ) : null}
          <input aria-label={t.citySearch} placeholder={t.citySearch} className={control} value={search} onChange={(e) => setSearch(e.target.value)} />
          <div className="overflow-x-auto rounded-xl border border-line bg-card" tabIndex={0} role="region" aria-label={t.city}>
            <table className="w-full text-left text-sm">
              <thead className="bg-subdued text-ink-2">
                <tr>{[t.ward, t.parshadWord, t.openWork, t.late, t.sentToNigam, t.goal, ""].map((h, n) => <th key={n} scope="col" className="whitespace-nowrap px-4 py-3 font-medium">{h}</th>)}</tr>
              </thead>
              <tbody>
                {shown.map((r) => {
                  const percent = goalPercent(r.closed_this_month, r.goal);
                  return (
                    <tr key={r.id} className="border-t border-line">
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
              </tbody>
            </table>
          </div>
          <DailyFiles />
        </>
      )}
    </>
  );
}
