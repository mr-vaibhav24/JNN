"use client";

import { useState, type FormEvent } from "react";
import { Icon } from "@/components/icon";
import { Badge, Button, Card, Check, control, Empty, PageHead } from "@/components/polaris/ui";
import { ErrorNote, showTime } from "@/components/public-page";
import { api, errorText, loadFile } from "@/lib/api";
import { useText } from "@/lib/browser";
import { getMessages } from "@/lib/messages";

type Call = { id: string; at: string; transcript: string; corrected: string | null; usable: boolean | null; has_audio: boolean };

/** Developers correct calls whose callers agreed to training. Every opening and download is recorded. */
export default function VoiceLabPage() {
  const { locale } = useText();
  const t = getMessages("en"); // developer pages are in English
  const [calls, setCalls] = useState<Call[] | null>(null);
  const [sounds, setSounds] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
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

  return (
    <div className="flex flex-col gap-4">
      <PageHead title="Voice lab" help="Only calls whose callers agreed to training. Long numbers are hidden. Remove names and addresses before saving. Every opening and download is recorded." />
      <ErrorNote text={error} />
      <span className="flex flex-wrap gap-2">
        <Button kind="primary" disabled={busy} onClick={() => run(load)}><span className="flex items-center gap-2"><Icon name="phone" size={18} />Open calls</span></Button>
        <Button disabled={busy} onClick={download}><span className="flex items-center gap-2"><Icon name="download" size={18} />Download corrected calls</span></Button>
      </span>
      {calls?.length === 0 ? <Empty icon="phone" text="No calls yet." /> : null}
      {calls?.map((c) => (
        <Card key={c.id} title={showTime(c.at, locale)}>
          <form key={c.corrected} className="flex flex-col gap-3 text-sm" onSubmit={(e) => save(e, c.id)}>
            <span><Badge tone={c.usable === null ? "todo" : c.usable ? "closed" : "neutral"}>{c.usable === null ? "Not checked" : c.usable ? "Good for training" : "Do not use"}</Badge></span>
            {sounds[c.id] ? <audio controls src={sounds[c.id]} className="w-full" /> : c.has_audio ? <div><Button disabled={busy} onClick={() => play(c.id)}>Listen</Button></div> : null}
            <p className="whitespace-pre-wrap rounded-2xl bg-subdued p-4">{c.transcript}</p>
            <textarea aria-label="Corrected words" className={`${control} w-full py-2.5`} name="words" rows={8} required maxLength={40000} defaultValue={c.corrected ?? c.transcript} />
            <Check name="usable" defaultChecked={c.usable ?? false}>Good for training</Check>
            <div><Button kind="primary" type="submit" disabled={busy}>Save</Button></div>
          </form>
        </Card>
      ))}
    </div>
  );
}
