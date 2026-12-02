"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Button, Card, control, Field } from "@/components/polaris/ui";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { api, ApiError, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import { answersFrom, type Question } from "@/lib/surveys";

type Survey = { title: string; questions: Question[]; wards: { id: number; ward_no: number; name: string }[] };
const wide = `${control} w-full`;

export function SurveyView({ slug }: { slug: string }) {
  const { t, locale } = useText();
  const [survey, setSurvey] = useState<Survey | null>(null);
  const [missing, setMissing] = useState(false);
  const [join, setJoin] = useState(false);
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api<Survey>(`/public/surveys/${encodeURIComponent(slug)}`).then((s) => { if (active) setSurvey(s); }, (e: unknown) => {
      if (!active) return;
      if (e instanceof ApiError && (e.status === 404 || e.status === 422)) setMissing(true);
      else setError(errorText(e, t));
    });
    return () => { active = false; };
  }, [slug, t]);

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!survey) return;
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError(null);
    try {
      await api(`/public/surveys/${encodeURIComponent(slug)}`, {
        body: {
          ward_id: Number(form.get("ward")), answers: answersFrom(form, survey.questions), language: locale,
          contact: join ? { name: form.get("name"), mobile: form.get("mobile"), colony: form.get("colony") || null, consent: form.get("consent") === "on" } : null,
        },
      });
      setDone(true);
    } catch (e) {
      setError(e instanceof ApiError && e.status === 404 ? t.surveyClosed : errorText(e, t));
    }
    setBusy(false);
  }

  if (missing) return <PublicPage title={t.survey}><p>{t.surveyClosed}</p></PublicPage>;
  if (done) return <PublicPage title={t.survey}><p role="status">{t.surveyThanks}</p></PublicPage>;
  return (
    <PublicPage title={survey?.title ?? t.survey}>
      {survey ? (
        <form className="flex flex-col gap-4" onSubmit={send}>
          <Card>
            <Field label={t.ward}>
              <select className={wide} name="ward" required defaultValue={survey.wards.length === 1 ? survey.wards[0]?.id : ""}>
                <option value="">{t.choose}</option>
                {survey.wards.map((w) => <option key={w.id} value={w.id}>{w.ward_no} · {w.name}</option>)}
              </select>
            </Field>
          </Card>
          {survey.questions.map((q, n) => (
            <Card key={q.id}>
              <fieldset className="flex flex-col gap-3 text-sm">
                <legend className="mb-2 font-semibold">{n + 1}. {locale === "hi" ? q.text_hi : q.text_en}{q.required ? " *" : ""}</legend>
                {q.kind === "TEXT"
                  ? <textarea aria-label={locale === "hi" ? q.text_hi : q.text_en} className={wide} name={q.id} rows={3} maxLength={1000} required={q.required} />
                  : (q.kind === "CHOICE" ? q.choices : ["1", "2", "3", "4", "5"]).map((c) => (
                    <label key={c} className="flex min-h-11 items-center gap-3"><input type="radio" name={q.id} value={c} required={q.required} /> {c}</label>
                  ))}
                {q.kind === "RATING" ? <span className="text-ink-2">{t.ratingHelp}</span> : null}
              </fieldset>
            </Card>
          ))}
          <Card>
            <div className="flex flex-col gap-3 text-sm">
              <p>{t.surveyPrivate}</p>
              <label className="flex gap-2"><input type="checkbox" checked={join} onChange={(e) => setJoin(e.target.checked)} /> {t.surveyJoin}</label>
              {join ? (
                <>
                  <Field label={t.name}><input className={wide} name="name" required minLength={2} maxLength={100} autoComplete="name" /></Field>
                  <Field label={t.mobile}><input className={wide} name="mobile" type="tel" required maxLength={20} autoComplete="tel" /></Field>
                  <Field label={t.colony}><input className={wide} name="colony" maxLength={100} /></Field>
                  <label className="flex gap-2"><input type="checkbox" name="consent" required /> {t.surveyConsent}</label>
                  <a className="underline" href="/privacy">{t.surveyDelete}</a>
                </>
              ) : null}
            </div>
          </Card>
          <ErrorNote text={error} />
          <Button kind="primary" type="submit" loading={busy} loadingLabel={t.wait}>{t.send}</Button>
        </form>
      ) : <><ErrorNote text={error} />{error ? null : <p>{t.wait}</p>}</>}
    </PublicPage>
  );
}
