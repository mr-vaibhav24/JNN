"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Button, Card, control } from "@/components/polaris/ui";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { useText } from "@/lib/browser";

type Line = { who: "NEHA" | "YOU"; words: string };
type Filled = { category: string | null; description: string | null; ward_no: number | null; address: string | null; name: string | null; mobile: string | null; code: string | null };
type News = { type: "ready"; sound: boolean } | { type: "say" | "heard"; words: string } | ({ type: "card" } & Filled) | { type: "stop" | "end" };
type State = "before" | "connecting" | "talking" | "ended";

/** A call with Neha. Until the speech models arrive, the caller types and Neha answers in text. */
export default function TalkPage() {
  const { t, locale } = useText();
  const [state, setState] = useState<State>("before");
  const [lines, setLines] = useState<Line[]>([]);
  const [card, setCard] = useState<Filled | null>(null);
  const [error, setError] = useState<string | null>(null);
  const socket = useRef<WebSocket | null>(null);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => () => socket.current?.close(), []);
  useEffect(() => { end.current?.scrollIntoView({ block: "nearest" }); }, [lines]);

  function start(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const recording = form.get("recording") === "on";
    const address = new URL("/voice/call", window.location.href);
    address.protocol = address.protocol === "https:" ? "wss:" : "ws:";
    const line = new WebSocket(address);
    socket.current?.close();
    socket.current = line;
    setState("connecting");
    setError(null);
    setLines([]);
    setCard(null);
    line.onopen = () => line.send(JSON.stringify({ type: "start", consent: form.get("consent") === "on", recording, training: recording && form.get("training") === "on", language: locale }));
    line.onmessage = (message) => {
      if (typeof message.data !== "string") return;
      const news = JSON.parse(message.data) as News;
      if (news.type === "ready") setState("talking");
      else if (news.type === "say") setLines((old) => [...old, { who: "NEHA", words: news.words }]);
      else if (news.type === "heard") setLines((old) => [...old, { who: "YOU", words: news.words }]);
      else if (news.type === "card") setCard(news);
    };
    line.onclose = (closed) => {
      if (socket.current !== line) return;
      setState("ended");
      if (closed.code === 4429) setError(t.error_tries);
      else if (closed.code !== 1000) setError(t.nehaBroken);
    };
  }

  function say(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const words = String(new FormData(form).get("words")).trim();
    if (!words || socket.current?.readyState !== WebSocket.OPEN) return;
    socket.current.send(JSON.stringify({ type: "text", words }));
    setLines((old) => [...old, { who: "YOU", words }]);
    form.reset();
  }

  const rows = card ? ([
    [t.problem, card.description], [t.ward, card.ward_no], [t.address, card.address], [t.nameShort, card.name], [t.mobile, card.mobile],
  ] as const) : [];
  return (
    <PublicPage title={t.nehaTitle}>
      <p className="rounded-lg bg-[var(--delayed-bg)] px-3 py-2 text-sm text-[var(--delayed)]">{t.nehaEmergency}</p>
      <ErrorNote text={error} />
      {state === "before" || state === "ended" ? (
        <Card title={state === "ended" ? t.nehaAgain : t.nehaStart}>
          <form className="flex flex-col gap-3 text-sm" onSubmit={start}>
            <p>{t.nehaAbout}</p>
            <label className="flex gap-2"><input type="checkbox" name="consent" required /> {t.nehaConsent}</label>
            <label className="flex gap-2"><input type="checkbox" name="recording" /> {t.nehaRecording}</label>
            <label className="flex gap-2"><input type="checkbox" name="training" /> {t.nehaTraining}</label>
            <Button kind="primary" type="submit">{t.nehaCall}</Button>
            <Link className="underline" href="/complain">{t.goComplain}</Link>
          </form>
        </Card>
      ) : null}
      {card?.code ? (
        <Card title={t.receiptTitle}>
          <p className="text-2xl font-semibold">{card.code}</p>
          <Link className="underline" href="/track">{t.goTrack}</Link>
        </Card>
      ) : null}
      {state === "connecting" ? <p>{t.wait}</p> : null}
      {lines.length ? (
        <Card title={t.nehaCaptions}>
          <ol aria-live="polite" aria-label={t.nehaCaptions} className="flex max-h-[45dvh] flex-col gap-2 overflow-y-auto">
            {lines.map((x, n) => (
              <li key={n} className={`max-w-[85%] rounded-xl px-3 py-2 text-sm ${x.who === "YOU" ? "self-end bg-[var(--progress-bg)]" : "self-start bg-subdued"}`}>
                <strong className="block">{x.who === "YOU" ? t.youWord : t.neha}</strong>{x.words}
              </li>
            ))}
            <div ref={end} />
          </ol>
          {state === "talking" ? (
            <div className="mt-3 flex flex-col gap-3">
              <form className="flex gap-2" onSubmit={say}>
                <input aria-label={t.nehaType} placeholder={t.nehaType} className={`${control} w-full`} name="words" required maxLength={500} autoComplete="off" />
                <Button kind="primary" type="submit">{t.send}</Button>
              </form>
              <p className="text-sm text-ink-2">{t.nehaSoon}</p>
              <Button kind="danger" onClick={() => socket.current?.send(JSON.stringify({ type: "stop" }))}>{t.nehaEnd}</Button>
            </div>
          ) : null}
        </Card>
      ) : null}
      {card && !card.code && rows.some(([, v]) => v) ? (
        <Card title={t.nehaCard}>
          <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-sm">
            {rows.map(([name, value]) => <div key={name} className="contents"><dt className="text-ink-2">{name}</dt><dd className="break-words">{value ?? "…"}</dd></div>)}
          </dl>
        </Card>
      ) : null}
    </PublicPage>
  );
}
