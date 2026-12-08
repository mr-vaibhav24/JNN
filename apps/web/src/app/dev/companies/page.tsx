"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Badge, Button, Card, control, Field, Loading, PageHead } from "@/components/polaris/ui";
import { useToast } from "@/components/polaris/toast";
import { api, ApiError } from "@/lib/api";
import { Compare } from "./compare";
import { Recorder } from "./recorder";

type Part = "brain" | "ears" | "voice";
type Company = { part: Part; company: "sarvam" | "groq"; has_key: boolean; model: string; speaker: string; is_on: boolean; changed_at: string };
type Panel = { allowed: boolean; companies: Company[] };

const parts: Record<Part, { title: string; short: string; text: string }> = {
  brain: { title: "Thinking (the language model)", short: "thinking", text: "Understands the caller and decides what Neha says next. Neha's three tools stay the same." },
  ears: { title: "Hearing (speech to text)", short: "hearing", text: "Turns the caller's voice into words." },
  voice: { title: "Voice (text to speech)", short: "voice", text: "Speaks Neha's answers." },
};
const names = { sarvam: "Sarvam AI", groq: "Groq" } as const;
const help = {
  sarvam: "Indian company. Make the key on dashboard.sarvam.ai (API keys).",
  groq: "Very fast thinking. Servers in the USA. Make the key on console.groq.com (API keys).",
} as const;
const models = (c: Company) =>
  c.part === "brain" ? (c.company === "groq" ? "For example llama-3.3-70b-versatile" : "For example sarvam-105b-conversations")
    : c.part === "ears" ? "For example saaras:v4" : "For example bulbul:v3";

/** Outside companies for Neha (JNN-069). Test site only: the server refuses them on the live site. */
export default function CompaniesPage() {
  const toast = useToast();
  const [panel, setPanel] = useState<Panel | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [again, setAgain] = useState(0);

  useEffect(() => {
    let active = true;
    api<Panel>("/dev/voice-companies", { login: true }).then(
      (found) => { if (active) setPanel(found); },
      (e: unknown) => {
        const known = e instanceof ApiError && [401, 403].includes(e.status);
        if (active) setProblem(known ? "Log in as a developer admin to see this page." : "The server did not answer.");
      });
    return () => { active = false; };
  }, [again]);

  async function save(c: Company, change: { key?: string; forget_key?: boolean; model: string; speaker: string; is_on: boolean }, done: string) {
    setBusy(true);
    try {
      const body = { ...change, key: change.key || null };
      await api(`/dev/voice-companies/${c.part}/${c.company}`, { login: true, body });
      toast(done);
      setAgain((n) => n + 1);
    } catch (e) {
      const why = e instanceof ApiError ? e.code : "";
      toast(why === "test_site_only" ? "Not allowed on the live site." : why === "bad_key" ? "The key looks wrong: no spaces." : "Could not save it. A company can be switched on only with a key.");
    } finally {
      setBusy(false);
    }
  }

  function submit(event: FormEvent<HTMLFormElement>, c: Company) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const key = String(form.get("key") ?? "").trim();
    save(c, { key, model: String(form.get("model") ?? ""), speaker: String(form.get("speaker") ?? ""), is_on: c.is_on }, "Saved");
    event.currentTarget.reset();
  }

  return (
    <div className="space-y-5">
      <PageHead title="Outside companies for Neha" help="Let another company think, hear or speak for Neha, to compare them with our own models. Only one company per part can be on." />
      <p role="note" className="rounded-xl bg-[var(--delayed-bg)] p-3 text-sm font-medium text-[var(--delayed)]">
        Test site only, with made-up callers. The caller&apos;s voice and words go to the company&apos;s computers. On the live site the server refuses these companies until the Nagar Nigam agrees (owner&apos;s choice, 8 December 2026).
      </p>
      {problem ? <p className="text-sm text-ink-2">{problem}</p> : !panel ? <Loading text="Please wait…" /> : (
        <>
          {!panel.allowed ? <p className="text-sm font-medium">This is the live site, so nothing here can be switched on.</p> : null}
          {(Object.keys(parts) as Part[]).map((part) => (
            <section key={part} className="space-y-3" aria-labelledby={`part-${part}`}>
              <h2 id={`part-${part}`} className="text-base font-semibold">{parts[part].title}</h2>
              <p className="text-sm text-ink-2">{parts[part].text} When no company is on, Neha uses our own model.</p>
              {panel.companies.filter((c) => c.part === part).map((c) => {
                const label = `${names[c.company]}, ${parts[part].short}`;
                return (
                  <Card key={c.company} title={names[c.company]} icon={part === "brain" ? "chat" : "mic"}>
                    <div className="flex flex-wrap items-center justify-between gap-4">
                      <p className="max-w-xl text-sm text-ink-2">{help[c.company]}</p>
                      <button type="button" role="switch" aria-checked={c.is_on} aria-label={label} disabled={busy || !panel.allowed || (!c.has_key && !c.is_on)}
                        onClick={() => save(c, { model: c.model, speaker: c.speaker, is_on: !c.is_on }, c.is_on ? `${names[c.company]} is off` : `${names[c.company]} is on`)}
                        className="flex min-h-11 items-center gap-3 rounded-full px-1 font-medium disabled:opacity-60">
                        <span className={`relative h-7 w-12 rounded-full transition-colors ${c.is_on ? "bg-[var(--closed)]" : "bg-[var(--line-strong)]"}`}>
                          <span className={`absolute top-1 size-5 rounded-full bg-white shadow transition-[left] ${c.is_on ? "left-6" : "left-1"}`} />
                        </span>
                        {c.is_on ? "On" : "Off"}
                      </button>
                    </div>
                    <p className="mt-3 text-sm">Key: {c.has_key ? <Badge tone="closed">Saved (never shown again)</Badge> : <Badge tone="progress">None yet</Badge>}</p>
                    {panel.allowed ? (
                      <form className="mt-4 grid gap-4 sm:grid-cols-2" onSubmit={(e) => submit(e, c)}>
                        <Field label={c.has_key ? "New key (empty keeps the saved one)" : "Key"}>
                          <input className={control} name="key" type="password" autoComplete="off" spellCheck={false} minLength={16} maxLength={300} />
                        </Field>
                        <Field label="Model" help={models(c)}>
                          <input className={control} name="model" defaultValue={c.model} pattern="[A-Za-z0-9._:\/\-]{0,80}" />
                        </Field>
                        {part === "voice" ? (
                          <Field label="Speaker" help="For example priya, ritu or neha (bulbul:v3)">
                            <input className={control} name="speaker" defaultValue={c.speaker} pattern="[A-Za-z0-9_\-]{0,60}" />
                          </Field>
                        ) : <input type="hidden" name="speaker" value={c.speaker} />}
                        <div className="flex flex-wrap items-end gap-3 sm:col-span-2">
                          <Button type="submit" kind="primary" disabled={busy}>Save</Button>
                          {c.has_key ? (
                            <Button type="button" disabled={busy} onClick={() => save(c, { forget_key: true, model: c.model, speaker: c.speaker, is_on: false }, "Key removed")}>Remove key</Button>
                          ) : null}
                        </div>
                      </form>
                    ) : null}
                  </Card>
                );
              })}
            </section>
          ))}
          <p className="text-sm text-ink-2">A change is used from the next call. Every change is in the activity list; the key itself never is.</p>
          {panel.allowed ? <Recorder /> : null}
          {panel.allowed ? <Compare keys={panel.companies.filter((c) => c.has_key).length} /> : null}
        </>
      )}
    </div>
  );
}
