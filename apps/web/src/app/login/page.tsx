"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Button, Card, control, Field } from "@/components/polaris/ui";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { api, errorText, saveLogin } from "@/lib/api";
import { useText } from "@/lib/browser";

const wide = `${control} w-full`;

export default function LoginPage() {
  const { t } = useText();
  const router = useRouter();
  const [byCode, setByCode] = useState(false);
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const value = (name: string) => String(form.get(name) ?? "");
    setBusy(true);
    setError(null);
    try {
      if (byCode && !sent) {
        await api("/auth/code", { body: { mobile: value("login"), purpose: "LOGIN" } });
        setSent(true);
      } else {
        saveLogin(byCode
          ? await api<{ access_token: string }>("/auth/code/login", { body: { mobile: value("login"), code: value("code") } })
          : await api<{ access_token: string }>("/auth/password", { body: { login: value("login"), password: value("password") } }));
        router.push("/staff/overview"); // workers are sent on to their own page
      }
    } catch (e) {
      setError(errorText(e, t));
    }
    setBusy(false);
  }

  return (
    <PublicPage title={t.loginTitle}>
      <Card>
        <form className="flex flex-col gap-3" onSubmit={submit}>
          <Field label={byCode ? t.mobile : t.loginName}>
            <input className={wide} name="login" autoComplete="username" required maxLength={200} onChange={() => setSent(false)} />
          </Field>
          {byCode ? null : (
            <Field label={t.password}>
              <input className={wide} name="password" type="password" autoComplete="current-password" required minLength={8} />
            </Field>
          )}
          {byCode && sent ? (
            <>
              <p className="text-sm text-ink-2">{t.codeSent}</p>
              <Field label={t.code}><input className={wide} name="code" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" required /></Field>
            </>
          ) : null}
          <ErrorNote text={error} />
          <Button kind="primary" type="submit" loading={busy} loadingLabel={t.wait}>{byCode && !sent ? t.sendCode : t.login}</Button>
          <Button onClick={() => { setByCode(!byCode); setSent(false); setError(null); }}>{byCode ? t.byPassword : t.byCode}</Button>
        </form>
      </Card>
    </PublicPage>
  );
}
