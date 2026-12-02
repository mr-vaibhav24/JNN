"use client";

import { useState, type FormEvent } from "react";
import { Button, Card, control, Field } from "@/components/polaris/ui";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";

type Action = "LEAVE_DIRECTORY" | "ERASE" | "ERASE_NOW";
type Answer = "DONE" | "REQUESTED" | "NOTHING_SAVED";
const wide = `${control} w-full`;

export default function PrivacyPage() {
  const { t } = useText();
  const [action, setAction] = useState<Action>("LEAVE_DIRECTORY");
  const [mobile, setMobile] = useState("");
  const [sent, setSent] = useState(false);
  const [done, setDone] = useState<Answer | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const choices: [Action, string][] = [["LEAVE_DIRECTORY", t.privacyLeave], ["ERASE", t.privacyErase], ["ERASE_NOW", t.privacyEraseNow]];

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const code = String(new FormData(event.currentTarget).get("otp") ?? "");
    setBusy(true);
    setError(null);
    try {
      if (!sent) {
        await api("/auth/code", { body: { mobile, purpose: "ERASE" } });
        setSent(true);
      } else {
        const answer = await api<{ status: Answer }>("/auth/code/privacy", { body: { mobile, code, action } });
        setDone(answer.status);
      }
    } catch (e) {
      setError(errorText(e, t));
    }
    setBusy(false);
  }

  if (done) {
    return <PublicPage title={t.privacyTitle}><Card><p role="status">{t[`privacy_${done}`]}</p></Card></PublicPage>;
  }
  return (
    <PublicPage title={t.privacyTitle}>
      <Card><p className="text-sm">{t.privacyWhat}</p></Card>
      <form onSubmit={submit}>
        <Card>
          <div className="flex flex-col gap-3">
            <fieldset className="flex flex-col gap-2 text-sm" disabled={sent}>
              <legend className="mb-2 font-semibold">{t.privacyAction}</legend>
              {choices.map(([value, text]) => (
                <label key={value} className="flex min-h-10 items-center gap-2">
                  <input type="radio" name="action" checked={action === value} onChange={() => setAction(value)} /> {text}
                </label>
              ))}
            </fieldset>
            {action === "LEAVE_DIRECTORY" ? null : (
              <>
                <p className="text-sm text-[var(--delayed)]">{t.privacyWarn}</p>
                <label className="flex gap-2 text-sm"><input key={action} type="checkbox" required /> {t.privacySure}</label>
              </>
            )}
            <Field label={t.mobile}>
              <input className={wide} type="tel" inputMode="numeric" value={mobile} required maxLength={16}
                onChange={(e) => { setMobile(e.target.value); setSent(false); }} />
            </Field>
            {sent ? (
              <>
                <p className="text-sm text-ink-2">{t.codeSent}</p>
                <Field label={t.code}><input className={wide} name="otp" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" required /></Field>
              </>
            ) : null}
            <Button kind={action === "LEAVE_DIRECTORY" ? "primary" : "danger"} type="submit" loading={busy} loadingLabel={t.wait}>
              {sent ? t.confirm : t.sendCode}
            </Button>
            {sent ? <Button onClick={() => setSent(false)}>{t.back}</Button> : null}
          </div>
        </Card>
        <ErrorNote text={error} />
      </form>
    </PublicPage>
  );
}
