"use client";

import { useEffect, useRef, useState } from "react";
import { Button, Card, control, Field } from "@/components/polaris/ui";
import { liveToken } from "@/lib/api";
import { CallSound, toWav } from "@/lib/sound";

const VOICES = [["hf_alpha", "Hindi, woman (alpha)"], ["hf_beta", "Hindi, woman (beta)"], ["af_heart", "English, woman (heart)"]] as const;
const SAMPLES = [
  ["hf_alpha", "नमस्ते, मैं नेहा हूँ। आपकी क्या समस्या है?"],
  ["hf_alpha", "आपकी शिकायत दर्ज हो गई है। आपका नंबर है जे एन एन, एक दो तीन चार।"],
  ["af_heart", "Hello, I am Neha. What is the problem in your street?"],
] as const;
const MOST_SECONDS = 15;

type Word = { word: string; probability: number };
type Heard = { text: string; words?: Word[] };

/** In production the server checks that this is a developer admin. On one's own computer no login is needed. */
async function login(): Promise<Record<string, string>> {
  try {
    const token = await liveToken();
    return token ? { authorization: `Bearer ${token}` } : {};
  } catch {
    return {};
  }
}

async function problem(answer: Response): Promise<string> {
  const body = (await answer.json().catch(() => ({}))) as { detail?: unknown };
  if (body.detail === "speech_not_set") return "The website has no speech key (JNN_SPEECH_KEY), so it cannot reach the speech server.";
  if (body.detail === "speech_down") return "The speech server is not running.";
  if (answer.status === 403) return "Only a developer admin may do this.";
  return `It did not work (${answer.status}).`;
}

const sure = (p: number) => (p >= 0.8 ? "" : p >= 0.5 ? "bg-[var(--progress-bg)] text-[var(--progress)]" : "bg-[var(--delayed-bg)] text-[var(--delayed)]");

export function VoiceTry({ running, hearing }: { running: boolean; hearing: string | null }) {
  const [words, setWords] = useState<string>(SAMPLES[0][1]);
  const [voice, setVoice] = useState<string>(SAMPLES[0][0]);
  const [speed, setSpeed] = useState(1);
  const [spoken, setSpoken] = useState<{ url: string; ms: number } | null>(null);
  const [language, setLanguage] = useState<"hi" | "en">("hi");
  const [recording, setRecording] = useState(false);
  const [mine, setMine] = useState<string | null>(null);
  const [heard, setHeard] = useState<(Heard & { ms: number }) | null>(null);
  const [busy, setBusy] = useState<"say" | "hear" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const sound = useRef<CallSound | null>(null);
  const pieces = useRef<Int16Array[]>([]);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => () => { sound.current?.close(); if (timer.current) clearTimeout(timer.current); }, []);
  useEffect(() => () => { if (spoken) URL.revokeObjectURL(spoken.url); }, [spoken]);
  useEffect(() => () => { if (mine) URL.revokeObjectURL(mine); }, [mine]);

  async function say() {
    setBusy("say");
    setError(null);
    const started = performance.now();
    try {
      const answer = await fetch("/dev/voice-test/say", { method: "POST", headers: { "content-type": "application/json", ...(await login()) }, body: JSON.stringify({ input: words, voice, speed }) });
      if (!answer.ok) setError(await problem(answer));
      else setSpoken({ url: URL.createObjectURL(await answer.blob()), ms: Math.round(performance.now() - started) });
    } catch {
      setError("No answer from the website.");
    }
    setBusy(null);
  }

  async function record() {
    setError(null);
    setHeard(null);
    pieces.current = [];
    const mic = new CallSound();
    sound.current = mic;
    try {
      await mic.start((piece) => pieces.current.push(piece));
      setRecording(true);
      timer.current = setTimeout(() => void stop(), MOST_SECONDS * 1000);
    } catch {
      mic.close();
      sound.current = null;
      setError("The microphone could not be used. Allow it in the browser and try again.");
    }
  }

  async function stop() {
    if (timer.current) clearTimeout(timer.current);
    sound.current?.close();
    sound.current = null;
    setRecording(false);
    if (!pieces.current.length) return;
    const wav = toWav(pieces.current);
    setMine(URL.createObjectURL(wav));
    setBusy("hear");
    const form = new FormData();
    form.set("file", wav, "sound.wav");
    form.set("language", language);
    const started = performance.now();
    try {
      const answer = await fetch("/dev/voice-test/hear", { method: "POST", headers: await login(), body: form });
      if (!answer.ok) setError(await problem(answer));
      else setHeard({ ...((await answer.json()) as Heard), ms: Math.round(performance.now() - started) });
    } catch {
      setError("No answer from the website.");
    }
    setBusy(null);
  }

  return (
    <div className="grid gap-5 lg:grid-cols-2">
      {!running ? <p role="status" className="rounded-2xl bg-[var(--delayed-bg)] p-4 text-sm font-medium text-[var(--delayed)] lg:col-span-2">The speech server is not running, so the voice and hearing cannot be tried. Start it with: <code>python -m uvicorn --factory speech.main:create_app --port 8002</code> in apps/speech.</p> : null}
      {error ? <p role="alert" className="rounded-2xl bg-[var(--delayed-bg)] p-4 text-sm font-medium text-[var(--delayed)] lg:col-span-2">{error}</p> : null}
      <Card title="Neha's voice" icon="mic">
        <div className="flex flex-col gap-4">
          <div className="flex flex-wrap gap-2">
            {SAMPLES.map(([v, s], n) => (
              <button key={s} type="button" className="min-h-9 rounded-full border border-line px-3 text-xs hover:bg-subdued" onClick={() => { setWords(s); setVoice(v); }}>Example {n + 1}</button>
            ))}
          </div>
          <Field label="Words to say (at most 400 letters)">
            <textarea className={`${control} min-h-24 py-2`} maxLength={400} value={words} onChange={(e) => setWords(e.target.value)} />
          </Field>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Voice">
              <select className={control} value={voice} onChange={(e) => setVoice(e.target.value)}>
                {VOICES.map(([v, name]) => <option key={v} value={v}>{name}</option>)}
              </select>
            </Field>
            <Field label={`Speed: ${speed.toFixed(1)}`}>
              <input type="range" min={0.6} max={1.4} step={0.1} value={speed} onChange={(e) => setSpeed(Number(e.target.value))} className="min-h-11 accent-[var(--brand)]" />
            </Field>
          </div>
          <Button kind="primary" loading={busy === "say"} disabled={!running || !words.trim()} onClick={() => void say()}>Say it</Button>
          {spoken ? (
            <div className="flex flex-col gap-2">
              <audio controls autoPlay src={spoken.url} className="w-full" />
              <p className="text-sm text-ink-2">Made in {(spoken.ms / 1000).toFixed(1)} seconds.</p>
            </div>
          ) : null}
        </div>
      </Card>
      <Card title="Neha's hearing" icon="chat">
        <div className="flex flex-col gap-4">
          <p className="text-sm text-ink-2">Say a complaint, for example a ward number and a colony. Up to {MOST_SECONDS} seconds. Nothing is kept.{hearing ? ` Model: ${hearing}.` : ""}</p>
          <Field label="Language">
            <select className={control} value={language} onChange={(e) => setLanguage(e.target.value === "en" ? "en" : "hi")} disabled={recording}>
              <option value="hi">Hindi (mixed with English is fine)</option>
              <option value="en">English</option>
            </select>
          </Field>
          {recording
            ? <Button kind="danger" onClick={() => void stop()}>Stop and write it down</Button>
            : <Button kind="primary" loading={busy === "hear"} loadingLabel="Listening to it…" disabled={!running} onClick={() => void record()}>Start speaking</Button>}
          {mine ? <audio controls src={mine} className="w-full" aria-label="What you said" /> : null}
          {heard ? (
            <div className="flex flex-col gap-2">
              <p className="rounded-xl bg-wall p-3 text-lg leading-relaxed" lang={language}>
                {heard.words?.length
                  ? heard.words.map((w, n) => <span key={n} title={`${Math.round(w.probability * 100)}% sure`} className={`rounded px-0.5 ${sure(w.probability)}`}>{w.word}</span>)
                  : heard.text || "(nothing heard)"}
              </p>
              <p className="text-sm text-ink-2">Written down in {(heard.ms / 1000).toFixed(1)} seconds. Yellow words: less sure. Red words: unsure; Neha would read these back or ask again.</p>
            </div>
          ) : null}
        </div>
      </Card>
    </div>
  );
}
