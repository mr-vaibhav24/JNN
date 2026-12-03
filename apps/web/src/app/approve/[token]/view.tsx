"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Icon } from "@/components/icon";
import { Button, Card, control, Done, Field, Loading, Stars } from "@/components/polaris/ui";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";

type View = { ticket_code: string; category_en: string; category_hi: string; decided: boolean; can_reopen: boolean };

export function ApproveView({ token }: { token: string }) {
  const { t, locale } = useText();
  const [view, setView] = useState<View | null>(null);
  const [choice, setChoice] = useState<"yes" | "no" | null>(null);
  const [done, setDone] = useState<"yes" | "no" | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Opening the page only looks. Nothing is decided until Confirm is pressed.
  useEffect(() => {
    let active = true;
    api<View>("/public/approval/view", { body: { token } }).then(
      (v) => { if (active) setView(v); },
      (e: unknown) => { if (active) setError(errorText(e, t)); },
    );
    return () => { active = false; };
  }, [token, t]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError(null);
    try {
      const rating = Number(form.get("rating"));
      await api("/public/approval/decide", {
        body: {
          token, approve: choice === "yes", rating: choice === "yes" ? rating : null,
          feedback: String(form.get("feedback") ?? "").trim() || null,
        },
      });
      setDone(choice);
    } catch (e) {
      setError(errorText(e, t));
    }
    setBusy(false);
  }

  let content = null;
  if (done) content = <Done>{done === "yes" ? t.approvedDone : t.rejectedDone}</Done>;
  else if (view && view.decided && !view.can_reopen) content = <Done>{t.alreadyDecided}</Done>;
  else if (view && !choice) {
    content = (
      <div className="flex flex-col gap-4">
        {view.can_reopen ? <p>{t.autoClosed}</p> : <p className="text-ink-2">{t.approveHelp}</p>}
        <div className="grid gap-3 sm:grid-cols-2">
          {view.can_reopen ? null : (
            <button type="button" onClick={() => setChoice("yes")} className="lift flex min-h-32 flex-col items-center justify-center gap-3 rounded-2xl border-2 border-transparent bg-[var(--closed-bg)] p-4 text-lg font-semibold text-[var(--closed)]"><Icon name="check" size={36} />{t.approveYes}</button>
          )}
          <button type="button" onClick={() => setChoice("no")} className="lift flex min-h-32 flex-col items-center justify-center gap-3 rounded-2xl border-2 border-transparent bg-[var(--delayed-bg)] p-4 text-lg font-semibold text-[var(--delayed)]"><Icon name="close" size={36} />{t.approveNo}</button>
        </div>
      </div>
    );
  } else if (view) {
    content = (
      <form className="rise flex flex-col gap-4" onSubmit={submit}>
        {choice === "yes" ? <Stars name="rating" legend={t.rating} /> : null}
        <Field label={choice === "yes" ? t.ratingComment : t.reason}>
          <textarea className={`${control} w-full py-3`} name="feedback" rows={4} maxLength={1000} required={choice === "no"} />
        </Field>
        <div className="flex gap-3">
          <Button className="min-h-13" onClick={() => { setChoice(null); setError(null); }}>{t.back}</Button>
          <Button kind="primary" type="submit" className="min-h-13 flex-1 text-base" loading={busy} loadingLabel={t.wait}>{t.confirm}</Button>
        </div>
      </form>
    );
  }

  return (
    <PublicPage title={t.approveTitle} help={view ? `${view.ticket_code} · ${locale === "hi" ? view.category_hi : view.category_en}` : undefined} quiet>
      <ErrorNote text={error} />
      {view ? (done || (view.decided && !view.can_reopen) ? content : <Card>{content}</Card>) : error ? null : <Loading text={t.wait} />}
    </PublicPage>
  );
}
