"use client";

import { useEffect, useState, type FormEvent } from "react";
import { MobileInput } from "@/components/mobile-input";
import { Badge, Button, Card, Check, Empty, Fact, Field, FormEnd, Loading, PageHead, Progress, Tip, control } from "@/components/polaris/ui";
import { useAsk, useToast } from "@/components/polaris/toast";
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
  const ask = useAsk();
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
    if (old?.active && !active && !(await ask(t.removeWorkerAsk))) return;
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
      <PageHead title={t.workers}>
        {!editing && !(admin && !ward) ? <Button kind="primary" onClick={() => setEditing("new")}>{t.addWorker}</Button> : null}
      </PageHead>
      <ErrorNote text={error} />
      {editing ? (
        <Card icon="user" title={now ? now.name : t.addWorker}>
          <form key={now?.id ?? "new"} className="flex flex-col gap-4" onSubmit={save}>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label={t.nameShort}><input className={wide} name="name" required minLength={2} maxLength={100} defaultValue={now?.name} /></Field>
              {now ? null : <Field label={t.mobile}><MobileInput name="mobile" /></Field>}
              <Field label={t.maxOpen}><input className={wide} name="max_open" type="number" min={1} max={200} required defaultValue={now?.max_open ?? 20} /></Field>
            </div>
            <fieldset className="text-sm">
              <legend className="mb-1 font-medium">{t.skills}</legend>
              <div className="grid grid-cols-2 gap-2 lg:grid-cols-3">
                {kinds.map((c) => <Check key={c.id} name="skills" value={c.id} defaultChecked={now?.skills.includes(c.id)}>{nameOf(c.id)}</Check>)}
              </div>
            </fieldset>
            {now ? (
              <div className="grid gap-2 sm:grid-cols-2">
                <Check name="available" defaultChecked={now.available}>{t.available}</Check>
                <Check name="active" defaultChecked={now.active}>{t.canLogin}</Check>
              </div>
            ) : null}
            <FormEnd>
              <Button kind="primary" type="submit" loading={busy} loadingLabel={t.wait}>{t.save}</Button>
              <Button onClick={() => setEditing(null)}>{t.back}</Button>
            </FormEnd>
          </form>
        </Card>
      ) : admin && !ward ? <Tip>{t.openWardFirst}</Tip> : null}
      {list === null && !error ? <Loading text={t.wait} /> : null}
      {list?.length === 0 ? <Empty icon="tools" text={t.noWorkers} /> : null}
      <ul className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
        {list?.map((w) => (
          <li key={w.id} className="flex flex-col gap-3 rounded-2xl border border-line bg-card p-5 text-sm shadow-soft">
            <div className="flex items-start justify-between gap-2">
              <span className="flex items-center gap-3"><span aria-hidden="true" className="grid h-12 w-10 shrink-0 place-items-center rounded-t-full rounded-b-lg bg-wall font-semibold text-brand">{w.name.replace("TEST ", "").charAt(0)}</span><strong>{w.name}</strong></span>
              <Badge tone={!w.active ? "delayed" : w.available ? "closed" : "neutral"}>{!w.active ? t.removed : w.available ? t.available : t.away}</Badge>
            </div>
            <span className="flex flex-wrap gap-x-4 gap-y-1 text-ink-2"><Fact icon="map">{t.ward} {w.ward_no}</Fact><Fact icon="phone">{w.phone}</Fact></span>
            {w.skills.length ? <span className="flex flex-wrap gap-1.5">{w.skills.map((id) => <span key={id} className="rounded-full bg-subdued px-2.5 py-1 text-xs">{nameOf(id)}</span>)}</span> : null}
            <span className="flex flex-col gap-1.5"><span>{t.openWork}: {w.open}/{w.max_open} · {t.late}: {w.late} · {t.status_CLOSED}: {w.closed}</span><Progress value={Math.min(100, Math.round((w.open / w.max_open) * 100))} label={`${w.name}: ${t.openWork}`} /></span>
            <span className="flex flex-wrap gap-x-4 gap-y-1"><Fact icon="clock">{t.avgHours}: {w.avg_hours ?? "–"}</Fact><Fact icon="star">{t.ratingShort}: {w.avg_rating ?? "–"}</Fact></span>
            <div className="mt-auto"><Button onClick={() => { setEditing(w); window.scrollTo(0, 0); }}>{t.edit}</Button></div>
          </li>
        ))}
      </ul>
    </>
  );
}
