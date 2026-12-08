"use client";

import { useEffect, useRef, useState } from "react";
import { Badge, Button, Card, control, Field } from "@/components/polaris/ui";
import { useToast } from "@/components/polaris/toast";
import { api, ApiError, loadFile } from "@/lib/api";
import { CallSound, toWav } from "@/lib/sound";
import { TEST_SENTENCES } from "@/lib/test-sentences";

type Recording = { number: number; seconds: number; recorded_at: string; said: string | null };
const PATH = "/dev/test-recordings";
const MOST_SECONDS = 20;

/** The owner says each of the 10 made-up test sentences once (JNN-029, JNN-069). Test site only. */
export function Recorder() {
  const toast = useToast();
  const [saved, setSaved] = useState<Recording[] | null>(null);
  const [recording, setRecording] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [sounds, setSounds] = useState<Record<number, string>>({});
  const [again, setAgain] = useState(0);
  const mic = useRef<CallSound | null>(null);
  const pieces = useRef<Int16Array[]>([]);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    let active = true;
    api<Recording[]>(PATH, { login: true }).then((found) => { if (active) setSaved(found); }, () => { if (active) setSaved([]); });
    return () => { active = false; };
  }, [again]);
  useEffect(() => () => { mic.current?.close(); if (timer.current) clearTimeout(timer.current); }, []);
  useEffect(() => () => { Object.values(sounds).forEach((url) => URL.revokeObjectURL(url)); }, [sounds]);

  function refresh(number: number) {
    setSounds(({ [number]: old, ...rest }) => { if (old) URL.revokeObjectURL(old); return rest; });
    setAgain((n) => n + 1);
  }

  async function start(number: number) {
    pieces.current = [];
    const sound = new CallSound();
    mic.current = sound;
    try {
      await sound.start((piece) => pieces.current.push(piece));
      setRecording(number);
      timer.current = setTimeout(() => void stop(number), MOST_SECONDS * 1000);
    } catch {
      sound.close();
      mic.current = null;
      toast("The microphone could not be used. Allow it in the browser and try again.");
    }
  }

  async function stop(number: number) {
    if (timer.current) clearTimeout(timer.current);
    mic.current?.close();
    mic.current = null;
    setRecording(null);
    if (!pieces.current.length) return;
    setBusy(true);
    try {
      await api(`${PATH}/${number}`, { login: true, sound: toWav(pieces.current) });
      toast(`Sentence ${number} is saved`);
      refresh(number);
    } catch (e) {
      const why = e instanceof ApiError ? e.code : "";
      toast(why === "wrong_length" ? "Too short or too long: say the whole sentence, in at most 20 seconds." : why === "test_site_only" ? "Not allowed on the live site." : "It was not saved. Try again.");
    }
    setBusy(false);
  }

  async function listen(number: number) {
    try {
      const url = URL.createObjectURL(await loadFile(`${PATH}/${number}/audio`));
      setSounds((old) => ({ ...old, [number]: url }));
    } catch {
      toast("It could not be loaded.");
    }
  }

  async function remove(number: number) {
    setBusy(true);
    try {
      await api(`${PATH}/${number}/remove`, { login: true, method: "POST" });
      toast(`Sentence ${number} is removed`);
      refresh(number);
    } catch {
      toast("It was not removed. Try again.");
    }
    setBusy(false);
  }

  async function keepSaid(number: number, sentence: string, form: HTMLFormElement) {
    const typed = String(new FormData(form).get("said") ?? "").trim();
    setBusy(true);
    try {
      // The same as the written sentence: nothing to keep
      await api(`${PATH}/${number}/said`, { login: true, body: { said: typed === sentence ? "" : typed } });
      toast(`Your words for sentence ${number} are saved`);
      setAgain((n) => n + 1);
    } catch {
      toast("Your words were not saved. Try again.");
    }
    setBusy(false);
  }

  const done = saved?.length ?? 0;
  return (
    <Card title="Your voice: the 10 test sentences" icon="mic">
      <p className="text-sm text-ink-2">
        Press Record, read the sentence as you would on the phone, then press Stop. It is saved at once; record it again to replace it. If you said other words than the written ones (for example &ldquo;यार&rdquo; or &ldquo;भैया&rdquo;), change the words under the recording to what you really said, so the ears are not blamed for them. The comparison then also tells how many words each company&apos;s ears get wrong in a real voice. These recordings go to the companies being compared, and are kept only until you remove them.
      </p>
      <p className="mt-3 text-sm font-medium" aria-live="polite">{saved === null ? "Please wait…" : `${done} of ${TEST_SENTENCES.length} recorded`}</p>
      <ol className="mt-3 divide-y divide-line">
        {TEST_SENTENCES.map((sentence, i) => {
          const number = i + 1;
          const mine = saved?.find((r) => r.number === number);
          const now = recording === number;
          return (
            <li key={number} className="flex flex-col gap-2 py-3">
              <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                <span className="text-sm text-ink-2 tabular-nums">{number}.</span>
                <span lang="hi" className="text-base">{sentence}</span>
                {mine ? <Badge tone="closed">Recorded, {mine.seconds} s</Badge> : <Badge tone="todo">Not yet</Badge>}
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {now ? (
                  <Button kind="primary" onClick={() => void stop(number)}>Stop and save</Button>
                ) : (
                  <Button kind={mine ? undefined : "primary"} disabled={busy || recording !== null} onClick={() => void start(number)}>{mine ? "Record again" : "Record"}</Button>
                )}
                {now ? <span role="status" className="text-sm font-medium text-[var(--delayed)]">Recording… speak now</span> : null}
                {mine && !now ? (
                  sounds[number] ? <audio controls src={sounds[number]} className="h-11" aria-label={`Your recording of sentence ${number}`} />
                    : <Button disabled={busy} onClick={() => void listen(number)}>Listen</Button>
                ) : null}
                {mine && !now ? <Button disabled={busy || recording !== null} onClick={() => void remove(number)}>Remove</Button> : null}
              </div>
              {mine && !now ? (
                <form
                  key={`${mine.recorded_at}-${mine.said ?? ""}`}
                  className="flex flex-wrap items-end gap-2"
                  onSubmit={(e) => { e.preventDefault(); void keepSaid(number, sentence, e.currentTarget); }}
                >
                  <div className="min-w-0 flex-1 basis-72">
                    <Field label="What you really said">
                      <input className={control} name="said" lang="hi" defaultValue={mine.said ?? sentence} maxLength={300} autoComplete="off" />
                    </Field>
                  </div>
                  <Button type="submit" disabled={busy}>Save words</Button>
                  <p className="basis-full text-sm text-ink-2">{mine.said ? "Your own words are used when counting." : "As written. Change it if you said other words."}</p>
                </form>
              ) : null}
            </li>
          );
        })}
      </ol>
    </Card>
  );
}
