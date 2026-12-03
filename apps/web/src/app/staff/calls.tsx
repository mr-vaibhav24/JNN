"use client";

import { useState } from "react";
import { Icon } from "@/components/icon";
import { Button, control } from "@/components/polaris/ui";
import { ErrorNote, showTime } from "@/components/public-page";
import { api, errorText, loadFile } from "@/lib/api";
import { useText } from "@/lib/browser";
import { matches } from "@/lib/calls";

type Call = { id: string; at: string; seconds: number | null; transcript: string | null; has_audio: boolean };

/** Calls with Neha about one complaint. Nothing is loaded until somebody asks: every reading is recorded. */
export function Calls({ ticket }: { ticket: string }) {
  const { t, locale } = useText();
  const [calls, setCalls] = useState<Call[] | null>(null);
  const [search, setSearch] = useState("");
  const [sounds, setSounds] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);

  async function run(work: () => Promise<void>) {
    setError(null);
    try {
      await work();
    } catch (e) {
      setError(errorText(e, t));
    }
  }
  const load = () => run(async () => setCalls(await api<Call[]>(`/staff/tickets/${ticket}/calls`, { login: true })));
  const play = (id: string) => run(async () => {
    const url = URL.createObjectURL(await loadFile(`/staff/calls/${id}/audio`));
    setSounds((old) => ({ ...old, [id]: url }));
  });

  return (
    <div className="flex flex-col gap-3 border-t border-line pt-4">
      <ErrorNote text={error} />
      {calls === null ? <div className="flex flex-wrap items-center gap-3"><Button onClick={load}><span className="flex items-center gap-2"><Icon name="phone" size={18} />{t.showCalls}</span></Button><span className="text-ink-2">{t.viewRecorded}</span></div>
        : calls.length === 0 ? <p className="text-ink-2">{t.noCalls}</p> : (
          <input type="search" aria-label={t.searchCalls} placeholder={t.searchCalls} className={control} value={search} onChange={(e) => setSearch(e.target.value)} />
        )}
      {calls?.map((c) => (
        <section key={c.id} className="flex flex-col gap-3 rounded-2xl bg-subdued p-4">
          <p className="flex items-center gap-2 text-ink-2"><Icon name="clock" size={18} />{showTime(c.at, locale)}{c.seconds === null ? "" : ` · ${c.seconds} s`}</p>
          {sounds[c.id] ? <audio controls src={sounds[c.id]} className="w-full" /> : c.has_audio ? <div><Button onClick={() => play(c.id)}><span className="flex items-center gap-2"><Icon name="mic" size={18} />{t.listen}</span></Button></div> : null}
          {c.transcript ? (
            <ol className="flex flex-col gap-2">
              {matches(c.transcript, search).map((line, n) => <li key={n} className={`max-w-[88%] rounded-2xl px-3.5 py-2 break-words ${line.startsWith("CALLER") ? "self-end rounded-br-md bg-wall" : "self-start rounded-bl-md bg-card"}`}>{line}</li>)}
            </ol>
          ) : <p>{t.noTranscript}</p>}
        </section>
      ))}
    </div>
  );
}
