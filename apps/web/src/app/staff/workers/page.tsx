"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Badge, Button, Card, control, Field } from "@/components/polaris/ui";
import { useToast } from "@/components/polaris/toast";
import { ErrorNote } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import { useStaff } from "../context";

type Worker = {
  id: string; name: string; phone: string; ward_no: number; active: boolean; available: boolean; max_open: number; skills: number[];
  open: number; closed: number; late: number; avg_hours: number | null; avg_rating: number | null;
};
const wide = `${control} w-full`;

export default function WorkersPage() {
  const { t, locale } = useText();
  const { admin, categories, query, ward } = useStaff();
  const toast = useToast();
  const [list, setList] = useState<Worker[] | null>(null);
  const [editing, setEditing] = useState<Worker | "new" | null>(null);
  const [again, setAgain] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const kinds = categories.filter((c) => c.parent_id === null);
  const nameOf = (id: number) => {
    const c = kinds.find((k) => k.id === id);
    return c ? (locale === "hi" ? c.name_hi : c.name_en) : "";
  };

  useEffect(() => {
    let active = true;
    api<Worker[]>(`/staff/workers?${query}`, { login: true }).then(
      (w) => { if (active) setList(w); }, (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [query, again, t]);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const body = {
      name: String(form.get("name")).trim(),
      max_open: Number(form.get("max_open")),
      skills: form.getAll("skills").map(Number),
    };
    const old = editing && editing !== "new" ? editing : null;
    const active = form.get("active") === "on";
    if (old?.active && !active && !window.confirm(t.removeWorkerAsk)) return;
    setBusy(true);
    setError(null);
    try {
      if (old) await api(`/staff/workers/${old.id}`, { login: true, body: { ...body, active, available: form.get("available") === "on" } });
      else await api("/staff/workers", { login: true, body: { ...body, mobile: String(form.get("mobile")), ward_id: ward } });
      toast(t.saved);
      setEditing(null);
      setAgain((n) => n + 1);
    } catch (e) {
      setError(errorText(e, t));
    }
    setBusy(false);
  }

  const now = editing && editing !== "new" ? editing : null;
  return (
    <>
      <h1 className="text-2xl font-semibold">{t.workers}</h1>
      <ErrorNote text={error} />
      {editing ? (
        <Card title={now ? now.name : t.addWorker}>
          <form key={now?.id ?? "new"} className="flex flex-col gap-3" onSubmit={save}>
            <Field label={t.nameShort}><input className={wide} name="name" required minLength={2} maxLength={100} defaultValue={now?.name} /></Field>
            {now ? null : <Field label={t.mobile}><input className={wide} name="mobile" type="tel" inputMode="numeric" required maxLength={16} /></Field>}
            <Field label={t.maxOpen}><input className={wide} name="max_open" type="number" min={1} max={200} required defaultValue={now?.max_open ?? 20} /></Field>
            <fieldset className="text-sm">
              <legend className="mb-1 font-medium">{t.skills}</legend>
              <div className="grid grid-cols-2 gap-1">
                {kinds.map((c) => <label key={c.id} className="flex min-h-10 items-center gap-2"><input type="checkbox" name="skills" value={c.id} defaultChecked={now?.skills.includes(c.id)} /> {nameOf(c.id)}</label>)}
              </div>
            </fieldset>
            {now ? (
              <>
                <label className="flex gap-2 text-sm"><input type="checkbox" name="available" defaultChecked={now.available} /> {t.available}</label>
                <label className="flex gap-2 text-sm"><input type="checkbox" name="active" defaultChecked={now.active} /> {t.canLogin}</label>
              </>
            ) : null}
            <Button kind="primary" type="submit" loading={busy} loadingLabel={t.wait}>{t.save}</Button>
            <Button onClick={() => setEditing(null)}>{t.back}</Button>
          </form>
        </Card>
      ) : admin && !ward ? <p className="text-sm">{t.openWardFirst}</p> : <div><Button kind="primary" onClick={() => setEditing("new")}>{t.addWorker}</Button></div>}
      {list === null && !error ? <p>{t.wait}</p> : null}
      {list?.length === 0 ? <p>{t.noWorkers}</p> : null}
      <ul className="grid gap-3 md:grid-cols-2">
        {list?.map((w) => (
          <li key={w.id} className="flex flex-col gap-2 rounded-xl border border-line bg-card p-4 text-sm">
            <div className="flex items-start justify-between gap-2">
              <strong>{w.name}</strong>
              <Badge tone={!w.active ? "delayed" : w.available ? "closed" : "neutral"}>{!w.active ? t.removed : w.available ? t.available : t.away}</Badge>
            </div>
            <span className="text-ink-2">{t.ward} {w.ward_no} · {w.phone}</span>
            <span>{w.skills.map(nameOf).join(", ")}</span>
            <span>{t.openWork}: {w.open}/{w.max_open} · {t.late}: {w.late} · {t.status_CLOSED}: {w.closed}</span>
            <span>{t.avgHours}: {w.avg_hours ?? "–"} · {t.ratingShort}: {w.avg_rating ?? "–"}</span>
            <div><Button onClick={() => { setEditing(w); window.scrollTo(0, 0); }}>{t.edit}</Button></div>
          </li>
        ))}
      </ul>
    </>
  );
}
