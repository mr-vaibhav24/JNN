"use client";

import { useState, type FormEvent } from "react";
import { Icon } from "@/components/icon";
import { MobileInput } from "@/components/mobile-input";
import { Button, Card, Check, control, Done, Field } from "@/components/polaris/ui";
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
    return <PublicPage title={t.privacyTitle}><Done>{t[`privacy_${done}`]}</Done></PublicPage>;
  }
  return (
    <PublicPage title={t.privacyTitle} help={t.privacyWhat}>
      <form className="flex flex-col gap-4" onSubmit={submit}>
        <Card>
          <div className="flex flex-col gap-4">
            <fieldset className="flex flex-col gap-2 text-sm" disabled={sent}>
              <legend className="mb-3 text-lg font-semibold">{t.privacyAction}</legend>
              {choices.map(([value, text]) => (
                <label key={value} className="flex min-h-13 items-center gap-3 rounded-xl border border-line px-4 py-2 hover:border-rose has-[:checked]:border-brand has-[:checked]:bg-wall has-[:checked]:font-medium">
                  <input type="radio" name="action" checked={action === value} onChange={() => setAction(value)} /> {text}
                </label>
              ))}
            </fieldset>
            {action === "LEAVE_DIRECTORY" ? null : (
              <>
                <p className="flex gap-3 rounded-xl bg-[var(--delayed-bg)] p-4 text-sm text-[var(--delayed)]"><Icon name="warning" />{t.privacyWarn}</p>
                <Check key={action} required>{t.privacySure}</Check>
              </>
            )}
            <Field label={t.mobile}>
              <MobileInput value={mobile}
                onChange={(e) => { setMobile(e.target.value); setSent(false); }} />
            </Field>
            {sent ? (
              <>
                <p role="status" className="text-sm text-ink-2">{t.codeSent}</p>
                <Field label={t.code}><input className={`${wide} min-h-12 !text-lg tracking-[0.3em]`} name="otp" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" required /></Field>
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
