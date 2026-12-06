"use client";

import { useState, type FormEvent } from "react";
import { Icon } from "@/components/icon";
import { Badge, Button, Card, Check, control, Empty, PageHead } from "@/components/polaris/ui";
import { ErrorNote, showTime } from "@/components/public-page";
import { api, errorText, loadFile } from "@/lib/api";
import { useText } from "@/lib/browser";
import { getMessages } from "@/lib/messages";
import { pieces, plainWords, reviewNote, secondWords, unsureCount } from "@/lib/voice-lab";

type Call = { id: string; at: string; transcript: string; corrected: string | null; usable: boolean | null; has_audio: boolean; check: "unsure" | "sample" | null };

/** Developers correct calls whose callers agreed to training. Every opening and download is recorded. */
export default function VoiceLabPage() {
  const { locale } = useText();
  const t = getMessages("en"); // developer pages are in English
  const [calls, setCalls] = useState<Call[] | null>(null);
  const [sounds, setSounds] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [onlyCheck, setOnlyCheck] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function run(work: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await work();
    } catch (e) {
      setError(errorText(e, t));
    }
    setBusy(false);
  }
  const play = (id: string) => run(async () => {
    const url = URL.createObjectURL(await loadFile(`/dev/calls/${id}/audio`));
    setSounds((old) => ({ ...old, [id]: url }));
  });
  const load = async () => setCalls(await api<Call[]>("/dev/calls", { login: true }));

  function save(event: FormEvent<HTMLFormElement>, call: string) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    void run(async () => {
      await api(`/dev/calls/${call}/review`, { login: true, body: { transcript: form.get("words"), usable: form.get("usable") === "on" } });
      await load();
    });
  }

  const download = () => run(async () => {
    const file = await api<Blob>("/dev/calls/export", { login: true, method: "POST", file: true });
    const url = URL.createObjectURL(file);
    const link = document.createElement("a");
    link.href = url;
    link.download = "jnn-training.jsonl";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 10_000);
  });

  const shown = onlyCheck ? calls?.filter((c) => c.check) : calls;

  return (
    <div className="flex flex-col gap-4">
      <PageHead title="Voice lab" help="Only calls whose callers agreed to training. Calls where Neha was unsure or her two listeners disagreed come first, with unsure words marked and the second listener's words below, and a random 3 of 100 sure calls. Long numbers are hidden. Remove names and addresses before saving. Every opening and download is recorded." />
      <ErrorNote text={error} />
      <span className="flex flex-wrap gap-2">
        <Button kind="primary" disabled={busy} onClick={() => run(load)}><span className="flex items-center gap-2"><Icon name="phone" size={18} />Open calls</span></Button>
        <Button disabled={busy} onClick={download}><span className="flex items-center gap-2"><Icon name="download" size={18} />Download corrected calls</span></Button>
      </span>
      {calls ? <Check checked={onlyCheck} onChange={(e) => setOnlyCheck(e.target.checked)}>Only the check list ({calls.filter((c) => c.check).length} of {calls.length})</Check> : null}
      {shown?.length === 0 ? <Empty icon="phone" text={onlyCheck && calls?.length ? "Nothing on the check list." : "No calls yet."} /> : null}
      {shown?.map((c) => (
        <Card key={c.id} title={showTime(c.at, locale)}>
          <form key={c.corrected} className="flex flex-col gap-3 text-sm" onSubmit={(e) => save(e, c.id)}>
            <span className="flex flex-wrap gap-2"><Badge tone={c.usable === null ? "todo" : c.usable ? "closed" : "neutral"}>{c.usable === null ? "Not checked" : c.usable ? "Good for training" : "Do not use"}</Badge>{c.check === "unsure" ? <Badge tone="delayed">Neha was unsure{unsureCount(c.transcript) ? ` (${unsureCount(c.transcript)} ${unsureCount(c.transcript) === 1 ? "word" : "words"})` : ""}</Badge> : null}{c.check === "sample" ? <Badge tone="progress">Random check</Badge> : null}</span>
            {sounds[c.id] ? <audio controls src={sounds[c.id]} className="w-full" /> : c.has_audio ? <div><Button disabled={busy} onClick={() => play(c.id)}>Listen</Button></div> : null}
            <p className="whitespace-pre-wrap rounded-2xl bg-subdued p-4">{c.transcript.split("\n").filter((line) => !line.startsWith("REVIEW:")).map((line, i) => secondWords(line) !== null ? <span key={i} className="block pl-4 text-ink-2" title="What the second listener heard">Second listener: {secondWords(line)}</span> : <span key={i} className="block">{pieces(line).map((p, j) => p.unsure ? <mark key={j} title="Neha was not sure of this word" className="rounded bg-[var(--delayed-bg)] px-0.5 text-[var(--delayed)] underline decoration-dotted">{p.text}</mark> : <span key={j}>{p.text}</span>)}</span>)}</p>
            {reviewNote(c.transcript) ? <p className="text-ink-2">{reviewNote(c.transcript)}</p> : null}
            <textarea aria-label="Corrected words" className={`${control} w-full py-2.5`} name="words" rows={8} required maxLength={40000} defaultValue={c.corrected ?? plainWords(c.transcript)} />
            <Check name="usable" defaultChecked={c.usable ?? false}>Good for training</Check>
            <div><Button kind="primary" type="submit" disabled={busy}>Save</Button></div>
          </form>
        </Card>
      ))}
    </div>
  );
}
