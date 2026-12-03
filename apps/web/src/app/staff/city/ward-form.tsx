"use client";

import { useState, type FormEvent } from "react";
import { MobileInput } from "@/components/mobile-input";
import { Button, Card, control, Field } from "@/components/polaris/ui";
import { useToast } from "@/components/polaris/toast";
import { ErrorNote } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import type { CityRow } from "@/lib/wards";

const wide = `${control} w-full`;

/** Chooses the Parshad and the month's goal of one ward. */
export function WardForm({ row, close, saved }: { row: CityRow; close: () => void; saved: () => void }) {
  const { t } = useText();
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save(path: string, body?: unknown) {
    setBusy(true);
    setError(null);
    try {
      await api(`/staff/wards/${row.id}/${path}`, { login: true, method: "POST", body });
      toast(t.saved);
      saved();
    } catch (e) {
      setError(errorText(e, t));
      setBusy(false);
    }
  }

  function saveParshad(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    if (row.parshad && !window.confirm(t.changeParshadAsk)) return;
    void save("parshad", { name: String(form.get("name")).trim(), mobile: String(form.get("mobile")) });
  }

  function saveGoal(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void save("goal", { target: Number(new FormData(event.currentTarget).get("target")) });
  }

  return (
    <Card title={`${t.ward} ${row.ward_no} · ${row.name}`}>
      <ErrorNote text={error} />
      <div className="mt-2 grid gap-6 md:grid-cols-2">
        <form className="flex flex-col gap-3" onSubmit={saveParshad}>
          <Field label={`${t.parshadWord}: ${t.nameShort}`}><input className={wide} name="name" required minLength={2} maxLength={100} defaultValue={row.parshad ?? ""} /></Field>
          <Field label={t.mobile}><MobileInput name="mobile" defaultValue={row.parshad_phone ?? ""} /></Field>
          <Button kind="primary" type="submit" disabled={busy}>{t.saveParshad}</Button>
          {row.parshad ? <Button kind="danger" disabled={busy} onClick={() => { if (window.confirm(t.endParshadAsk)) void save("parshad/end"); }}>{t.endParshad}</Button> : null}
        </form>
        <form className="flex flex-col gap-3" onSubmit={saveGoal}>
          <Field label={t.goalHelp}><input className={wide} name="target" type="number" required min={0} max={100000} defaultValue={row.goal ?? ""} /></Field>
          <Button kind="primary" type="submit" disabled={busy}>{t.saveGoal}</Button>
          <Button onClick={close}>{t.back}</Button>
        </form>
      </div>
    </Card>
  );
}
