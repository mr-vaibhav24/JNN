"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Badge, Button, Card, control, Empty, Field, Loading, PageHead, Table } from "@/components/polaris/ui";
import { useToast } from "@/components/polaris/toast";
import { ErrorNote } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import { useStaff } from "../context";

const priorities = ["CRITICAL", "HIGH", "MEDIUM", "LOW"] as const;
type Priority = (typeof priorities)[number];
type Limit = { category_id: number; priority: Priority; reminder1_min: number; reminder2_min: number; escalate_min: number; nigam_min: number; round_the_clock: boolean };
type Rules = { limits: Limit[]; hours: { weekday: number; opens: string; closes: string }[]; holidays: { day: string; name: string }[] };
const wide = `${control} w-full`;
const hours = (minutes: number) => Math.round((minutes / 60) * 100) / 100;

export default function LimitsPage() {
  const { t, locale } = useText();
  const { me, admin, categories } = useStaff();
  const toast = useToast();
  const [rules, setRules] = useState<Rules | null>(null);
  const [priority, setPriority] = useState<Priority>("MEDIUM");
  const [editing, setEditing] = useState<Limit | null>(null);
  const [again, setAgain] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const may = me.role === "NIGAM_ADMIN";
  const tag = locale === "hi" ? "hi-IN" : "en-IN";

  useEffect(() => {
    let active = true;
    if (!admin) return;
    api<Rules>("/staff/rules", { login: true }).then(
      (r) => { if (active) setRules(r); }, (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [admin, again, t]);

  if (!admin) return <ErrorNote text={t.error_allowed} />;
  const nameOf = (id: number) => {
    const c = categories.find((x) => x.id === id);
    return c ? (locale === "hi" ? c.name_hi : c.name_en) : String(id);
  };

  async function save(path: string, body: unknown): Promise<boolean> {
    setBusy(true);
    setError(null);
    let ok = true;
    try {
      await api(`/staff/rules/${path}`, { login: true, body });
      toast(t.saved);
      setEditing(null);
      setAgain((n) => n + 1);
    } catch (e) {
      setError(errorText(e, t));
      ok = false;
    }
    setBusy(false);
    return ok;
  }

  function saveLimit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!editing) return;
    const form = new FormData(event.currentTarget);
    const minutes = (name: string) => Math.round(Number(form.get(name)) * 60);
    void save("limit", {
      category_id: editing.category_id, priority: editing.priority, reminder1_min: minutes("r1"), reminder2_min: minutes("r2"),
      escalate_min: minutes("up"), nigam_min: minutes("nigam"), round_the_clock: form.get("clock") === "on",
    });
  }

  function addHoliday(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const target = event.currentTarget;
    const form = new FormData(target);
    void save("holiday", { day: String(form.get("day")), name: String(form.get("name")).trim() }).then((ok) => { if (ok) target.reset(); });
  }

  const dayName = (weekday: number) => new Date(Date.UTC(2023, 0, 1 + weekday)).toLocaleDateString(tag, { weekday: "long", timeZone: "UTC" });
  const fields = editing ? ([["r1", t.firstReminder, editing.reminder1_min], ["r2", t.secondReminder, editing.reminder2_min], ["up", t.toParshad, editing.escalate_min], ["nigam", t.toNigam, editing.nigam_min]] as const) : [];
  return (
    <>
      <PageHead title={t.limits} help={may ? t.limitsHelp : `${t.limitsHelp} ${t.onlyNigam}`} />
      <ErrorNote text={error} />
      {!rules ? (error ? null : <Loading text={t.wait} />) : (
        <>
          {editing ? (
            <Card title={`${nameOf(editing.category_id)} · ${t[`priority_${editing.priority}`]}`}>
              <form key={editing.category_id + editing.priority} className="flex flex-col gap-3" onSubmit={saveLimit}>
                <div className="grid gap-3 sm:grid-cols-2">
                  {fields.map(([name, text, value]) => <Field key={name} label={text}><input className={wide} name={name} type="number" min={name === "nigam" ? 1 : 0.5} max={720} step="any" required defaultValue={hours(value)} /></Field>)}
                </div>
                <label className="flex gap-2 text-sm"><input type="checkbox" name="clock" defaultChecked={editing.round_the_clock} /> {t.roundClock}</label>
                <span className="flex gap-2"><Button kind="primary" type="submit" loading={busy} loadingLabel={t.wait}>{t.save}</Button><Button onClick={() => setEditing(null)}>{t.back}</Button></span>
              </form>
            </Card>
          ) : null}
          <div role="group" aria-label={t.priority} className="flex flex-wrap self-start rounded-lg bg-[var(--neutral-bg)] p-1">
            {priorities.map((p) => <Button key={p} aria-pressed={priority === p} kind={priority === p ? "primary" : "secondary"} onClick={() => { setPriority(p); setEditing(null); }}>{t[`priority_${p}`]}</Button>)}
          </div>
          <Table label={t.limits} head={[t.category, t.firstReminder, t.secondReminder, t.toParshad, t.toNigam, "", ""]}>
            {rules.limits.filter((x) => x.priority === priority).map((x) => (
              <tr key={x.category_id} className="border-t border-line tabular-nums">
                <td className="px-4 py-2 font-medium">{nameOf(x.category_id)}</td>
                <td className="px-4 py-2">{hours(x.reminder1_min)}</td><td className="px-4 py-2">{hours(x.reminder2_min)}</td><td className="px-4 py-2">{hours(x.escalate_min)}</td><td className="px-4 py-2">{hours(x.nigam_min)}</td>
                <td className="px-4 py-2">{x.round_the_clock ? <Badge tone="approval">{t.roundClock}</Badge> : null}</td>
                <td className="px-4 py-2">{may ? <Button onClick={() => { setEditing(x); window.scrollTo(0, 0); }}>{t.edit}</Button> : null}</td>
              </tr>
            ))}
          </Table>
          <div className="grid gap-4 md:grid-cols-2">
            <Card title={t.workHours}>
              <p className="mb-3 text-sm text-ink-2">{t.workHoursHelp}</p>
              <dl className="flex flex-col text-sm">
                {rules.hours.map((h) => <div key={h.weekday} className="flex justify-between border-t border-line py-2"><dt>{dayName(h.weekday)}</dt><dd className="tabular-nums">{h.opens.slice(0, 5)} – {h.closes.slice(0, 5)}</dd></div>)}
              </dl>
            </Card>
            <Card title={t.holidays}>
              {rules.holidays.length === 0 ? <Empty icon="calendar" text={t.noHolidays} /> : (
                <ul className="flex flex-col text-sm">
                  {rules.holidays.map((h) => (
                    <li key={h.day} className="flex items-center justify-between gap-3 border-t border-line py-2">
                      <span><strong>{h.name}</strong><span className="block text-ink-2">{new Date(`${h.day}T00:00:00Z`).toLocaleDateString(tag, { timeZone: "UTC", dateStyle: "long" })}</span></span>
                      {may ? <Button disabled={busy} onClick={() => void save("holiday/remove", { day: h.day })}>{t.remove}</Button> : null}
                    </li>
                  ))}
                </ul>
              )}
              {may ? (
                <form className="mt-4 flex flex-col gap-3" onSubmit={addHoliday}>
                  <Field label={t.dayWord}><input className={wide} name="day" type="date" required /></Field>
                  <Field label={t.holidayName}><input className={wide} name="name" required minLength={2} maxLength={100} /></Field>
                  <div><Button type="submit" disabled={busy}>{t.addHoliday}</Button></div>
                </form>
              ) : null}
            </Card>
          </div>
        </>
      )}
    </>
  );
}
