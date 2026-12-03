"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { Icon } from "@/components/icon";
import { MobileInput } from "@/components/mobile-input";
import { Button, Card, Check, control, Done, Field } from "@/components/polaris/ui";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import type { Ward } from "@/lib/wards";

const wide = `${control} min-h-12 w-full`;

export default function CallBackPage() {
  const { t, locale } = useText();
  const [wards, setWards] = useState<Ward[]>([]);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api<{ wards: Ward[] }>("/public/catalog").then(
      (c) => { if (active) setWards(c.wards); }, (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [t]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError(null);
    try {
      await api("/public/callbacks", { body: { name: form.get("name"), mobile: form.get("mobile"), ward_id: Number(form.get("ward")), consent: form.get("consent") === "on", language: locale } });
      setSaved(true);
    } catch (e) {
      setError(errorText(e, t));
    }
    setBusy(false);
  }

  return (
    <PublicPage title={t.callTitle} help={t.callAbout}>
      {saved ? <Done>{t.callSaved}</Done> : (
        <Card>
          <form className="flex flex-col gap-4" onSubmit={submit}>
            <Field label={t.name}><input className={wide} name="name" autoComplete="name" required minLength={2} maxLength={100} /></Field>
            <Field label={t.mobile}><MobileInput name="mobile" /></Field>
            <Field label={t.ward}>
              <select className={wide} name="ward" required defaultValue="">
                <option value="">{t.choose}</option>
                {wards.map((w) => <option key={w.id} value={w.id}>{w.ward_no} · {w.name}</option>)}
              </select>
            </Field>
            <p className="flex gap-3 rounded-xl bg-subdued p-4 text-sm text-ink-2"><span className="text-rose"><Icon name="lock" /></span><span>{t.privacyWhat} <Link className="underline" href="/privacy" target="_blank">{t.goPrivacy}</Link></span></p>
            <Check name="consent" required>{t.callConsent}</Check>
            <ErrorNote text={error} />
            <Button kind="primary" type="submit" className="min-h-13 text-base" loading={busy} loadingLabel={t.wait}>{t.callSend}</Button>
          </form>
        </Card>
      )}
    </PublicPage>
  );
}
