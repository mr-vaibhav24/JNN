"use client";

import { useEffect, useState, type FormEvent } from "react";
import { MobileInput } from "@/components/mobile-input";
import { Button, Card, Check, control, Done, Empty, Field, Loading, StarRow } from "@/components/polaris/ui";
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

  if (missing) return <PublicPage title={t.survey}><Empty icon="form" text={t.surveyClosed} /></PublicPage>;
  if (done) return <PublicPage title={t.survey}><Done>{t.surveyThanks}</Done></PublicPage>;
  return (
    <PublicPage title={survey?.title ?? t.survey} quiet>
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
                <legend className="mb-3 text-base font-semibold">{n + 1}. {locale === "hi" ? q.text_hi : q.text_en}{q.required ? " *" : ""}</legend>
                {q.kind === "TEXT"
                  ? <textarea aria-label={locale === "hi" ? q.text_hi : q.text_en} className={wide} name={q.id} rows={3} maxLength={1000} required={q.required} />
                  : q.kind === "RATING" ? <><StarRow name={q.id} required={q.required} /><span className="text-ink-2">{t.ratingHelp}</span></> : q.choices.map((c) => (
                    <label key={c} className="flex min-h-13 items-center gap-3 rounded-xl border border-line px-4 py-2 hover:border-rose has-[:checked]:border-brand has-[:checked]:bg-wall has-[:checked]:font-medium"><input type="radio" className="!mt-0" name={q.id} value={c} required={q.required} /> {c}</label>
                  ))}
              </fieldset>
            </Card>
          ))}
          <Card>
            <div className="flex flex-col gap-3 text-sm">
              <p>{t.surveyPrivate}</p>
              <Check checked={join} onChange={(e) => setJoin(e.target.checked)}>{t.surveyJoin}</Check>
              {join ? (
                <>
                  <Field label={t.name}><input className={wide} name="name" required minLength={2} maxLength={100} autoComplete="name" /></Field>
                  <Field label={t.mobile}><MobileInput name="mobile" /></Field>
                  <Field label={t.colony}><input className={wide} name="colony" maxLength={100} /></Field>
                  <Check name="consent" required>{t.surveyConsent}</Check>
                  <a className="underline" href="/privacy">{t.surveyDelete}</a>
                </>
              ) : null}
            </div>
          </Card>
          <ErrorNote text={error} />
          <Button kind="primary" type="submit" className="min-h-13 text-base" loading={busy} loadingLabel={t.wait}>{t.send}</Button>
        </form>
      ) : <><ErrorNote text={error} />{error ? null : <Loading text={t.wait} />}</>}
    </PublicPage>
  );
}
