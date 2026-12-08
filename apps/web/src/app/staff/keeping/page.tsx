"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Badge, Button, Card, control, Field, Loading, PageHead } from "@/components/polaris/ui";
import type { IconName } from "@/components/icon";
import { useAsk, useToast } from "@/components/polaris/toast";
import { ErrorNote } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import { useStaff } from "../context";

// The project owner chose these on 3 December 2026. The live setup saves them by itself
// (apps/api/app/load_rules.py); an admin can change them here.
const suggested = { CLOSED_TICKETS: 1095, DIRECTORY: 1095, CALLS: 365, NOTIFICATIONS: 365 } as const;
type Kind = keyof typeof suggested;
const kinds = Object.keys(suggested) as Kind[];
const icons: Record<Kind, IconName> = { CLOSED_TICKETS: "form", DIRECTORY: "book", CALLS: "phone", NOTIFICATIONS: "bell" };

export default function KeepingPage() {
  const { t } = useText();
  const { me, admin } = useStaff();
  const toast = useToast();
  const ask = useAsk();
  const [now, setNow] = useState<Partial<Record<Kind, number>> | null>(null);
  const [again, setAgain] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const may = me.role === "NIGAM_ADMIN";

  useEffect(() => {
    let active = true;
    if (!admin) return;
    api<{ data_type: Kind; keep_days: number }[]>("/staff/keep-times", { login: true }).then(
      (r) => { if (active) setNow(Object.fromEntries(r.map((x) => [x.data_type, x.keep_days]))); },
      (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [admin, again, t]);

  if (!admin) return <ErrorNote text={t.error_allowed} />;

  async function save(event: FormEvent<HTMLFormElement>, kind: Kind) {
    event.preventDefault();
    const days = Number(new FormData(event.currentTarget).get("days"));
    if (!(await ask(t.keepAsk))) return;
    setBusy(true);
    setError(null);
    try {
      await api("/staff/keep-times", { login: true, body: { data_type: kind, keep_days: days } });
      toast(t.saved);
      setAgain((n) => n + 1);
    } catch (e) {
      setError(errorText(e, t));
    }
    setBusy(false);
  }

  return (
    <>
      <PageHead title={t.keepTimes} help={may ? t.keepHelp : `${t.keepHelp} ${t.onlyNigam}`} />
      <ErrorNote text={error} />
      {!now ? (error ? null : <Loading text={t.wait} />) : (
        <div className="grid gap-4 md:grid-cols-2">
          {kinds.map((kind) => (
            <Card key={kind} icon={icons[kind]} title={t[`keep_${kind}`]}>
              <form className="flex flex-col gap-4 text-sm" onSubmit={(e) => save(e, kind)}>
                <span className="flex flex-wrap items-center gap-2">{t.keepNow}: {now[kind] ? <Badge tone="closed">{now[kind]}</Badge> : <Badge tone="progress">{t.keepNotSet}</Badge>}</span>
                {may ? (
                  <>
                    <Field label={t.keepDays} help={`${t.keepSuggested}: ${suggested[kind]}`}>
                      <input className={`${control} w-full`} name="days" type="number" min={30} max={36500} required defaultValue={now[kind] ?? suggested[kind]} />
                    </Field>
                    <div><Button type="submit" disabled={busy}>{t.save}</Button></div>
                  </>
                ) : null}
              </form>
            </Card>
          ))}
        </div>
      )}
    </>
  );
}
