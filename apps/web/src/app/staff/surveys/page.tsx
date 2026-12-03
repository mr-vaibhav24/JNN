"use client";

import { useEffect, useState, type FormEvent } from "react";
import { ArchIcon, Badge, Button, Card, Check, Empty, Fact, Field, FormEnd, Loading, PageHead, Progress, control } from "@/components/polaris/ui";
import { useAsk, useToast } from "@/components/polaris/toast";
import { ErrorNote, showTime } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import { fromForm, share, type Kind, type Question } from "@/lib/surveys";
import { useStaff } from "../context";

type Survey = { id: string; slug: string; title: string; ward_no: number | null; zone: string | null; opens_at: string; closes_at: string; closed_at: string | null; answers: number };
type Result = { question: Question; total: number; counts: Record<string, number>; average: number | null; words: string[] };
type Results = { title: string; answers: number; results: Result[] };
const wide = `${control} w-full`;
const MOST = 20;

export default function SurveysPage() {
  const { t, locale } = useText();
  const { ward } = useStaff();
  const toast = useToast();
  const ask = useAsk();
  const [list, setList] = useState<Survey[] | null>(null);
  const [making, setMaking] = useState<Kind[] | null>(null);
  const [results, setResults] = useState<(Results & { id: string }) | null>(null);
  const [again, setAgain] = useState(0);
  const [now, setNow] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api<Survey[]>("/staff/surveys", { login: true }).then(
      (s) => { if (active) { setList(s); setNow(Date.now()); } },
      (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [again, t]);

  async function run(work: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await work();
    } catch (e) {
      setError(errorText(e, t));
    }
    setBusy(false);
  }

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    void run(async () => {
      await api("/staff/surveys", { login: true, body: { ...fromForm(form, making ?? []), ward_id: ward } });
      toast(t.saved);
      setMaking(null);
      setAgain((n) => n + 1);
    });
  }

  const kindName = { CHOICE: t.kindChoice, RATING: t.kindRating, TEXT: t.kindText };
  const open = (s: Survey) => !s.closed_at && Date.parse(s.closes_at) > now;
  return (
    <>
      <PageHead title={t.surveys}>
        {making ? null : <Button kind="primary" onClick={() => setMaking([])}>{t.newSurvey}</Button>}
      </PageHead>
      <ErrorNote text={error} />
      {making ? (
        <Card icon="form" title={t.newSurvey}>
          <form className="flex flex-col gap-4" onSubmit={save}>
            <Field label={t.surveyTitle}><input className={wide} name="title" required minLength={3} maxLength={150} /></Field>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label={t.opensOn}><input className={wide} name="opens" type="date" required /></Field>
              <Field label={t.closesOn}><input className={wide} name="closes" type="date" required /></Field>
            </div>
            {making.map((kind, n) => (
              <fieldset key={n} className="rise flex flex-col gap-3 rounded-2xl border border-line bg-subdued p-4">
                <legend className="rounded-full bg-wall px-3 py-1 text-sm font-semibold text-brand">{n + 1}. {kindName[kind]}</legend>
                <Field label={t.questionEn}><input className={wide} name={`en${n}`} required minLength={3} maxLength={300} /></Field>
                <Field label={t.questionHi}><input className={wide} name={`hi${n}`} required minLength={3} maxLength={300} /></Field>
                {kind === "CHOICE" ? <Field label={t.choicesHelp}><textarea className={`${wide} py-2.5`} name={`choices${n}`} rows={4} required /></Field> : null}
                <Check name={`required${n}`} defaultChecked={kind !== "TEXT"}>{t.mustAnswer}</Check>
              </fieldset>
            ))}
            {making.length < MOST ? (
              <div className="flex flex-wrap gap-2">
                {(["CHOICE", "RATING", "TEXT"] as const).map((k) => <Button key={k} onClick={() => setMaking([...making, k])}>+ {kindName[k]}</Button>)}
              </div>
            ) : null}
            <FormEnd>
              <Button kind="primary" type="submit" disabled={making.length === 0} loading={busy} loadingLabel={t.wait}>{t.save}</Button>
              <Button onClick={() => setMaking(null)}>{t.back}</Button>
            </FormEnd>
          </form>
        </Card>
      ) : null}
      {list === null ? (error ? null : <Loading text={t.wait} />) : list.length === 0 ? <Empty icon="form" text={t.noSurveys} /> : null}
      {list?.map((s) => (
        <Card key={s.id}>
          <div className="flex flex-col gap-4 text-sm">
            <div className="flex items-start gap-4">
              <ArchIcon icon="form" />
              <div className="min-w-0 flex-1">
                <h2 className="text-lg leading-tight font-semibold">{s.title}</h2>
                <p className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-ink-2">
                  <Fact icon="map">{s.ward_no ? `${t.ward} ${s.ward_no}` : s.zone ?? t.allWards}</Fact>
                  <Fact icon="calendar">{showTime(s.opens_at, locale)} – {showTime(s.closes_at, locale)}</Fact>
                  <Fact icon="users">{t.answers}: {s.answers}</Fact>
                </p>
              </div>
              <Badge tone={open(s) ? "progress" : "neutral"}>{open(s) ? t.openNow : t.closedNow}</Badge>
            </div>
            {open(s) ? <a className="inline-flex min-h-11 items-center self-start rounded-xl bg-wall px-4 font-mono text-brand hover:underline" href={`/survey/${s.slug}`}>/survey/{s.slug}</a> : null}
            <span className="flex flex-wrap gap-2">
              <Button disabled={busy} onClick={() => run(async () => setResults({ id: s.id, ...(await api<Results>(`/staff/surveys/${s.id}/results`, { login: true })) }))}>{t.results}</Button>
              {open(s) ? <Button kind="danger" disabled={busy} onClick={async () => { if (await ask(t.closeSurveyAsk)) void run(async () => { await api(`/staff/surveys/${s.id}/close`, { login: true, method: "POST" }); setAgain((n) => n + 1); }); }}>{t.closeSurvey}</Button> : null}
            </span>
            {results?.id === s.id ? results.results.map((r) => (
              <div key={r.question.id} className="flex flex-col gap-3 border-t border-line pt-4">
                <strong>{locale === "hi" ? r.question.text_hi : r.question.text_en}</strong>
                <span className="text-ink-2">{t.answers}: {r.total}{r.average === null ? "" : ` · ${t.average}: ${r.average}`}</span>
                {share(r.question, r.counts).map((x) => (
                  <div key={x.name} className="flex flex-col gap-1.5"><span>{x.name}: {x.count} ({x.percent}%)</span><Progress value={x.percent} label={x.name} /></div>
                ))}
                {r.words.length ? <ul className="flex flex-col gap-2">{r.words.map((w, n) => <li key={n} className="rounded-2xl rounded-bl-md bg-subdued px-4 py-2.5 break-words">{w}</li>)}</ul> : null}
              </div>
            )) : null}
          </div>
        </Card>
      ))}
    </>
  );
}
