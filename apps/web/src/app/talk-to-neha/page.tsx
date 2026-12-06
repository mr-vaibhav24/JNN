"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Icon } from "@/components/icon";
import { Button, Check, control } from "@/components/polaris/ui";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { useText } from "@/lib/browser";
import { CallSound, loudness } from "@/lib/sound";
import { useSwitches } from "@/lib/switches";

type Line = { who: "NEHA" | "YOU"; words: string };
type Filled = { category: string | null; description: string | null; ward_no: number | null; address: string | null; name: string | null; mobile: string | null; code: string | null };
type News = { type: "ready"; sound: boolean } | { type: "say" | "heard"; words: string } | ({ type: "card" } & Filled) | { type: "stop" | "end" };
type State = "before" | "connecting" | "talking" | "ended";

const BARS = 24;

/** A call with Neha. The microphone is used only when the server has speech; typing always works. */
export default function TalkPage() {
  const { t, locale } = useText();
  const off = useSwitches().neha === false;
  const [state, setState] = useState<State>("before");
  const [lines, setLines] = useState<Line[]>([]);
  const [card, setCard] = useState<Filled | null>(null);
  const [error, setError] = useState<string | null>(null);
  const socket = useRef<WebSocket | null>(null);
  const end = useRef<HTMLLIElement>(null);
  const sound = useRef<CallSound | null>(null);
  const bars = useRef<HTMLDivElement>(null);
  const [hasMic, setHasMic] = useState(false);
  const [muted, setMuted] = useState(false);
  const [mood, setMood] = useState<"listening" | "thinking" | "speaking">("listening");
  const [note, setNote] = useState("");

  function hangUp() {
    sound.current?.close();
    sound.current = null;
    setHasMic(false);
  }
  useEffect(() => () => {
    const line = socket.current;
    socket.current = null;
    line?.close();
    sound.current?.close();
  }, []);

  /** Moves the wave one step. It is drawn directly, because it changes 25 times each second. */
  function wave(level: number) {
    const all = bars.current?.children;
    if (!all) return;
    for (let n = 0; n < all.length; n += 1) {
      const bar = all[n] as HTMLElement;
      bar.style.height = n + 1 < all.length ? (all[n + 1] as HTMLElement).style.height : `${8 + level * 92}%`;
    }
  }

  async function connectMic(line: WebSocket) {
    const mine = sound.current;
    if (!mine) return;
    try {
      await mine.start((piece) => {
        wave(loudness(piece));
        if (line.readyState === WebSocket.OPEN) line.send(piece);
      });
      if (sound.current === mine) setHasMic(true);
    } catch {
      setNote(t.micOff);
    }
  }
  useEffect(() => { end.current?.scrollIntoView({ block: "nearest" }); }, [lines]);

  function start(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const address = new URL("/voice/call", window.location.href);
    address.protocol = address.protocol === "https:" ? "wss:" : "ws:";
    const line = new WebSocket(address);
    socket.current?.close();
    socket.current = line;
    hangUp();
    const mine = new CallSound(); // here, because the browser allows sound only after a press
    sound.current = mine;
    line.binaryType = "arraybuffer";
    setMuted(false);
    setMood("listening");
    setNote("");
    setState("connecting");
    setError(null);
    setLines([]);
    setCard(null);
    line.onopen = () => line.send(JSON.stringify({ type: "start", consent: form.get("consent") === "on", recording: true, training: false, language: locale }));
    line.onmessage = (message) => {
      if (typeof message.data !== "string") {
        mine.play(message.data as ArrayBuffer, (now) => setMood(now ? "speaking" : "listening"));
        return;
      }
      const news = JSON.parse(message.data) as News;
      if (news.type === "ready") {
        setState("talking");
        if (news.sound) void connectMic(line);
        else setNote(t.nehaSoon);
      } else if (news.type === "say") {
        setLines((old) => [...old, { who: "NEHA", words: news.words }]);
        setMood((old) => (old === "thinking" ? "listening" : old));
      } else if (news.type === "heard") {
        setLines((old) => [...old, { who: "YOU", words: news.words }]);
        setMood("thinking");
      } else if (news.type === "stop") mine.quiet();
      else if (news.type === "card") setCard(news);
    };
    line.onclose = (closed) => {
      if (socket.current !== line) return;
      hangUp();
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
    setMood("thinking");
    form.reset();
  }

  const rows = [
    [t.problem, card?.description], [t.ward, card?.ward_no], [t.address, card?.address], [t.nameShort, card?.name], [t.mobile, card?.mobile],
  ] as const;
  const moods = { listening: t.nehaListening, thinking: t.nehaThinking, speaking: t.nehaSpeaking };
  if (off && state === "before") {
    return (
      <PublicPage title={t.nehaTitle} help={t.nehaHelp}>
        <section className="flex flex-col items-start gap-4 rounded-3xl border border-line bg-card p-6 shadow-soft">
          <h2 className="font-display text-2xl text-brand">{t.nehaOff}</h2>
          <p>{t.nehaOffText}</p>
          <span className="flex flex-wrap gap-3">
            <Link href="/complain" className="flex min-h-12 items-center gap-2 rounded-2xl bg-brand px-5 font-semibold text-on-brand"><Icon name="plus" />{t.goComplain}</Link>
            <Link href="/call-back" className="flex min-h-12 items-center gap-2 rounded-2xl border border-line px-5 font-semibold hover:bg-subdued"><Icon name="phone" />{t.callTitle}</Link>
          </span>
        </section>
      </PublicPage>
    );
  }
  return (
    <PublicPage title={t.nehaTitle} help={t.nehaHelp} wide quiet>
      <p className="flex items-center gap-3 rounded-2xl bg-[var(--delayed-bg)] px-4 py-3 text-sm font-medium text-[var(--delayed)]"><Icon name="warning" />{t.nehaEmergency}</p>
      <ErrorNote text={error} />
      {card?.code ? (
        <section aria-labelledby="neha-code" className="rise jaali flex flex-wrap items-center gap-4 overflow-hidden rounded-3xl border border-line bg-card p-5 shadow-lift">
          <span className="grid size-14 place-items-center rounded-full bg-[var(--closed-bg)] text-[var(--closed)]"><Icon name="check" size={28} /></span>
          <div className="flex-1"><h2 id="neha-code" className="text-sm text-ink-2">{t.receiptTitle}</h2><p className="font-mono text-2xl font-semibold text-brand">{card.code}</p></div>
          <Link className="flex min-h-11 items-center gap-2 rounded-xl bg-brand px-5 text-sm font-medium text-on-brand hover:bg-[var(--brand-2)]" href={`/track#${card.code}`}>{t.followIt}<Icon name="arrow" size={18} /></Link>
        </section>
      ) : null}
      {state === "before" || state === "ended" ? (
        <div className="grid overflow-hidden rounded-3xl border border-line bg-card shadow-soft md:grid-cols-[1fr_1.3fr]">
          <div aria-hidden="true" className="night flex flex-col items-center justify-center gap-6 p-6 sm:p-10">
            <Lamp />
            <ul className="hidden w-full flex-col gap-3 text-sm md:flex">
              {[[t.nehaSay1, false], [t.nehaSay2, true], [t.nehaSay3, false]].map(([words, mine]) => (
                <li key={String(words)} className={`max-w-[85%] rounded-2xl px-4 py-3 ${mine ? "self-end bg-[#f9cf74] text-[#380f20]" : "self-start bg-[#380f20]/70"}`}>{words}</li>
              ))}
            </ul>
          </div>
          <form className="flex flex-col gap-4 p-5 text-sm sm:p-8" onSubmit={start}>
            <div><h2 className="font-display text-2xl text-brand">{state === "ended" ? t.nehaAgain : t.nehaStart}</h2></div>
            <Check name="consent" required>{t.nehaAgreeBefore} <Link className="font-medium text-rose underline" href="/talk-to-neha/policy" target="_blank">{t.nehaPolicy}</Link>{locale === "hi" ? " " : ""}{t.nehaAgreeAfter}</Check>
            <Button kind="primary" type="submit" className="min-h-14 text-base"><span className="flex items-center justify-center gap-2"><Icon name="phone" />{t.nehaCall}</span></Button>
            <p className="flex flex-wrap gap-x-6">
              <Link className="inline-flex min-h-11 items-center font-medium text-rose underline" href="/complain">{t.goComplain}</Link>
              <Link className="inline-flex min-h-11 items-center font-medium text-rose underline" href="/call-back">{t.callTitle}</Link>
            </p>
          </form>
        </div>
      ) : null}
      {state === "connecting" ? <p role="status" className="shine py-10 text-center">{t.wait}</p> : null}
      {lines.length ? (
        <div data-theme="dark" className="grid overflow-hidden rounded-3xl bg-card text-ink shadow-lift md:grid-cols-[1fr_19rem]">
          <div className="flex min-w-0 flex-col">
            {state === "talking" ? (
              <div className="night flex flex-col items-center gap-4 px-4 py-6">
                <Lamp mood={mood} />
                <p role="status" className="rounded-full bg-[#380f20]/70 px-4 py-1 text-sm">{moods[mood]}</p>
                {hasMic ? (
                  <div ref={bars} aria-hidden="true" className="flex h-10 items-center gap-1">
                    {Array.from({ length: BARS }, (_, n) => <span key={n} className="w-1 rounded-full bg-[#f9cf74]" style={{ height: "8%" }} />)}
                  </div>
                ) : null}
              </div>
            ) : null}
            <ol aria-live="polite" aria-label={t.nehaCaptions} className="flex h-[38dvh] flex-col gap-3 overflow-y-auto p-4">
              {lines.map((x, n) => (
                <li key={n} className={`rise max-w-[85%] rounded-2xl px-4 py-2.5 text-sm ${x.who === "YOU" ? "self-end rounded-br-md bg-[#f9cf74] text-[#380f20]" : "self-start rounded-bl-md bg-subdued"}`}>
                  <strong className="block text-xs">{x.who === "YOU" ? t.youWord : t.neha}</strong>{x.words}
                </li>
              ))}
              <li ref={end} aria-hidden="true" className="h-0" />
            </ol>
            {state === "talking" ? (
              <div className="flex flex-col gap-3 border-t border-line p-4">
                <form className="flex gap-2" onSubmit={say}>
                  <input aria-label={t.nehaType} placeholder={t.nehaType} className={`${control} min-h-13 w-full`} name="words" required maxLength={500} autoComplete="off" />
                  <Button kind="primary" type="submit" className="min-h-13"><span className="flex items-center gap-2"><Icon name="send" size={16} />{t.send}</span></Button>
                </form>
                {note ? <p className="text-sm text-ink-2">{note}</p> : null}
                <div className="flex flex-wrap justify-center gap-3">
                  {hasMic ? (
                    <Button className="min-h-13" aria-pressed={muted} onClick={() => { if (sound.current) sound.current.muted = !muted; setMuted(!muted); wave(0); }}>
                      <span className="flex items-center gap-2"><Icon name={muted ? "micOff" : "mic"} size={18} />{muted ? t.unmute : t.mute}</span>
                    </Button>
                  ) : null}
                  <Button kind="danger" className="min-h-13" onClick={() => socket.current?.send(JSON.stringify({ type: "stop" }))}><span className="flex items-center gap-2"><Icon name="phoneOff" size={18} />{t.nehaEnd}</span></Button>
                </div>
              </div>
            ) : null}
          </div>
          <aside aria-label={t.nehaCard} className="border-t border-line bg-subdued p-5 md:border-l md:border-t-0">
            <h2 className="mb-4 font-semibold">{t.nehaCard}</h2>
            <dl className="flex flex-col gap-4 text-sm">
              {rows.map(([name, value]) => (
                <div key={name} className="flex gap-3">
                  <span aria-hidden="true" className={`mt-0.5 grid size-6 shrink-0 place-items-center rounded-full ${value ? "bg-[var(--closed-bg)] text-[var(--closed)]" : "border border-[var(--line-strong)]"}`}>{value ? <Icon name="check" size={14} /> : null}</span>
                  <div className="min-w-0"><dt className="text-ink-2">{name}</dt><dd className="break-words">{value ?? "…"}</dd></div>
                </div>
              ))}
            </dl>
          </aside>
        </div>
      ) : null}
    </PublicPage>
  );
}

/** Neha's place on the page: a window with a lamp, brighter while Neha speaks. */
function Lamp({ mood = "listening" }: { mood?: "listening" | "thinking" | "speaking" }) {
  return (
    <div aria-hidden="true" className={`grid h-28 w-24 place-items-center rounded-t-full rounded-b-2xl pt-3 text-4xl font-semibold text-[#380f20] ${mood === "listening" ? "" : "breathe"}`}
      style={{ background: "linear-gradient(180deg, #ffe7b3, #f9cf74 55%, #e0806f)", boxShadow: mood === "speaking" ? "0 0 0 10px rgb(249 207 116 / 0.22), 0 0 64px rgb(249 207 116 / 0.5)" : "0 0 40px rgb(249 207 116 / 0.2)" }}>न</div>
  );
}
