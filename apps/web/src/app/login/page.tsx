"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Palace } from "@/components/palace";
import { Button, control, Field } from "@/components/polaris/ui";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { api, errorText, saveLogin } from "@/lib/api";
import { useText } from "@/lib/browser";

const wide = `${control} min-h-12 w-full`;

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

  const hero = (
    <section className="night relative overflow-hidden lg:sr-only">
      <div className="px-4 pt-8 pb-5 text-center"><h1 className="font-display text-3xl">{t.loginTitle}</h1><p className="mt-1 text-[#f6dccf]">{t.loginHelp}</p></div>
    </section>
  );
  return (
    <PublicPage title={t.loginTitle} wide quiet hero={hero}>
      <div className="grid overflow-hidden rounded-3xl border border-line bg-card shadow-lift lg:my-6 lg:grid-cols-[1.1fr_1fr]">
        <div aria-hidden="true" className="night relative hidden flex-col justify-between overflow-hidden pt-12 lg:flex">
          <div className="px-10"><p className="font-display text-4xl">{t.loginTitle}</p><p className="mt-2 text-[#f6dccf]">{t.loginHelp}</p></div>
          <Palace lit={150} className="block w-full px-4 pt-10" />
        </div>
        <form className="flex flex-col gap-4 p-5 sm:p-10" onSubmit={submit}>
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
              <p role="status" className="text-sm text-ink-2">{t.codeSent}</p>
              <Field label={t.code}><input className={`${wide} !text-lg tracking-[0.3em]`} name="code" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" required /></Field>
            </>
          ) : null}
          <ErrorNote text={error} />
          <Button kind="primary" type="submit" className="min-h-13 text-base" loading={busy} loadingLabel={t.wait}>{byCode && !sent ? t.sendCode : t.login}</Button>
          <Button onClick={() => { setByCode(!byCode); setSent(false); setError(null); }}>{byCode ? t.byPassword : t.byCode}</Button>
          <p className="mt-auto border-t border-line pt-4 text-sm text-ink-2">{t.citizenHere} <Link className="font-medium text-rose underline" href="/complain">{t.goComplain}</Link></p>
        </form>
      </div>
    </PublicPage>
  );
}
