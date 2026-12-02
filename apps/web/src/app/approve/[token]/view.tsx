"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Button, Card, control, Field } from "@/components/polaris/ui";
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
  if (done) content = <p role="status">{done === "yes" ? t.approvedDone : t.rejectedDone}</p>;
  else if (view && view.decided && !view.can_reopen) content = <p>{t.alreadyDecided}</p>;
  else if (view && !choice) {
    content = (
      <div className="flex flex-col gap-3">
        {view.can_reopen ? <p>{t.autoClosed}</p> : <Button kind="primary" onClick={() => setChoice("yes")}>{t.approveYes}</Button>}
        <Button kind="danger" onClick={() => setChoice("no")}>{t.approveNo}</Button>
      </div>
    );
  } else if (view) {
    content = (
      <form className="flex flex-col gap-3" onSubmit={submit}>
        {choice === "yes" ? (
          <fieldset>
            <legend className="text-sm font-medium">{t.rating}</legend>
            <div className="mt-2 flex gap-5">
              {[1, 2, 3, 4, 5].map((n) => (
                <label key={n} className="flex min-h-11 items-center gap-2"><input type="radio" name="rating" value={n} required /> {n}</label>
              ))}
            </div>
          </fieldset>
        ) : null}
        <Field label={choice === "yes" ? t.ratingComment : t.reason}>
          <textarea className={`${control} w-full py-2`} name="feedback" rows={3} maxLength={1000} required={choice === "no"} />
        </Field>
        <Button kind="primary" type="submit" loading={busy} loadingLabel={t.wait}>{t.confirm}</Button>
        <Button onClick={() => { setChoice(null); setError(null); }}>{t.back}</Button>
      </form>
    );
  }

  return (
    <PublicPage title={t.approveTitle}>
      <ErrorNote text={error} />
      {view ? (
        <Card title={`${view.ticket_code} · ${locale === "hi" ? view.category_hi : view.category_en}`}>{content}</Card>
      ) : error ? null : <p>{t.wait}</p>}
    </PublicPage>
  );
}
