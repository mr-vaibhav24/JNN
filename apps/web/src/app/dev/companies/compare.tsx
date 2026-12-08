"use client";

import { useEffect, useState } from "react";
import { Badge, Button, Card } from "@/components/polaris/ui";
import { useToast } from "@/components/polaris/toast";
import { api, ApiError } from "@/lib/api";

type Part = "ears" | "voice" | "brain";
type Example = { sentence: string; got: string; seconds: number; tools: string[] };
type Row = {
  part: Part; sounds: "computer" | "owner"; who: "ours" | "sarvam" | "groq"; name: string; model: string; tried: number; failed: number;
  seconds: number | null; wrong_words: number | null; hindi: number | null; own_tools: number | null; note: string; examples: Example[];
};
type Report = { state: "idle" | "running" | "done" | "failed"; started_at: string | null; finished_at: string | null; sentences: number; rows: Row[]; note: string };

const PATH = "/dev/voice-companies/compare";
type Table = { part: Part; sounds?: "computer" | "owner"; title: string; measure: string; caption: string };
const TABLES: Table[] = [
  { part: "ears", sounds: "computer", title: "Hearing our computer voice", measure: "Words heard wrongly", caption: "Our voice says each sentence; each company writes down what it heard. Lower is better." },
  { part: "ears", sounds: "owner", title: "Hearing your voice", measure: "Words heard wrongly", caption: "Your recordings of the sentences; each company writes down what it heard. Lower is better. This is the fairer test." },
  { part: "voice", title: "Voice", measure: "Words our ears could not get back", caption: "Each company says each sentence; our ears hear it back. Lower means a clearer voice. Listen too: clear is not the same as natural." },
  { part: "brain", title: "Thinking", measure: "Answers in Hindi", caption: "Each company gets the sentence as a caller's first words. Read the answers: a good one is short, kind and asks for the place." },
];
const percent = (n: number | null) => (n === null ? "–" : `${Math.round(n * 100)}%`);
const secs = (n: number | null) => (n === null ? "–" : `${n.toFixed(2)} s`);

/** The best value of a part: the lowest share of wrong words, or the shortest time. */
function best(rows: Row[], pick: (r: Row) => number | null): number | null {
  const values = rows.map(pick).filter((v): v is number => v !== null);
  return values.length > 1 ? Math.min(...values) : null;
}

function Measure({ value, top, text }: { value: number | null; top: number | null; text: string }) {
  return <>{text}{value !== null && value === top ? <> <Badge tone="closed">Best</Badge></> : null}</>;
}

/** Compares every company that has a key with our own models (JNN-069), on 10 made-up complaints. */
export function Compare({ keys }: { keys: number }) {
  const toast = useToast();
  const [report, setReport] = useState<Report | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [asked, setAsked] = useState(0);
  const running = report?.state === "running";

  useEffect(() => {
    let active = true;
    const read = () => api<Report>(PATH, { login: true }).then(
      (found) => { if (active) { setReport(found); setProblem(null); } },
      (e: unknown) => { if (active) setProblem(e instanceof ApiError && e.code === "neha_not_set_up" ? "Neha's key (JNN_NEHA_KEY) is not set on the server." : "Neha's service did not answer. Is it running?"); });
    read();
    const timer = running ? window.setInterval(read, 3000) : undefined;
    return () => { active = false; window.clearInterval(timer); };
  }, [running, asked]);

  async function start() {
    try {
      setReport(await api<Report>(PATH, { login: true, body: {} }));
      toast("The comparison has started");
    } catch (e) {
      toast(e instanceof ApiError && e.code === "test_site_only" ? "Not allowed on the live site." : "Neha's service did not answer.");
    }
    setAsked((n) => n + 1);
  }

  return (
    <Card title="Compare with our own models" icon="chart">
      <p className="text-sm text-ink-2">
        Neha says the 10 made-up complaints of the owner&apos;s guide to every company that has a key (switched on or not) and to our own models, one at a time, and measures them. It takes a few minutes. The test sounds come from our own voice, which may favour our own ears, so your recordings above are heard too.
      </p>
      <div className="mt-4 flex flex-wrap items-center gap-3">
        <Button kind="primary" disabled={running} onClick={start}>{running ? "Comparing…" : "Compare now"}</Button>
        <span className="text-sm text-ink-2" aria-live="polite">
          {running ? `Started ${report?.started_at ?? ""}; this page updates by itself.`
            : report?.state === "done" ? `Last comparison finished ${report.finished_at ?? ""}.`
            : report?.state === "failed" ? `The last comparison failed (${report.note}).`
            : keys ? `${keys} ${keys === 1 ? "company has" : "companies have"} a key.` : "No company has a key yet: only our own models will be measured."}
        </span>
      </div>
      {problem ? <p className="mt-3 text-sm font-medium">{problem}</p> : null}
      {report?.note && report.state === "done" ? <p className="mt-3 text-sm text-ink-2">{report.note}</p> : null}
      {report && report.rows.length ? TABLES.map((table) => {
        const { part } = table;
        const rows = report.rows.filter((r) => r.part === part && (!table.sounds || r.sounds === table.sounds));
        if (!rows.length) return null;
        const fast = best(rows, (r) => r.seconds);
        const fewest = best(rows, (r) => r.wrong_words);
        return (
          <section key={`${part}-${table.sounds ?? ""}`} className="mt-6" aria-labelledby={`compare-${part}-${table.sounds ?? ""}`}>
            <h3 id={`compare-${part}-${table.sounds ?? ""}`} className="text-base font-semibold">{table.title}</h3>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[36rem] text-sm">
                <caption className="mb-2 text-left text-ink-2">{table.caption}</caption>
                <thead>
                  <tr className="border-b border-line text-left text-ink-2">
                    <th scope="col" className="py-2 pr-3 font-medium">Company</th>
                    <th scope="col" className="py-2 pr-3 text-right font-medium">Worked</th>
                    <th scope="col" className="py-2 pr-3 text-right font-medium">{table.measure}</th>
                    {part === "brain" ? <th scope="col" className="py-2 pr-3 text-right font-medium">Only Neha&apos;s tools</th> : null}
                    <th scope="col" className="py-2 pr-3 text-right font-medium">Seconds (average)</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r) => (
                    <tr key={r.who} className="border-b border-line align-top last:border-0">
                      <th scope="row" className="py-2 pr-3 text-left font-medium">
                        {r.name}{r.model ? <span className="block font-normal text-ink-2">{r.model}</span> : null}
                        {r.note ? <span className="block font-normal text-ink-2">{r.note}</span> : null}
                        {r.examples.length ? (
                          <details className="mt-1 font-normal">
                            <summary className="min-h-11 cursor-pointer py-2 text-rose">What it {part === "brain" ? "answered" : "heard"}</summary>
                            <ol className="list-decimal space-y-2 pl-5">
                              {r.examples.map((x, i) => (
                                <li key={i}>
                                  <span className="block text-ink-2" lang="hi">{x.sentence}</span>
                                  <span className="block" lang="hi">{x.got || "(nothing)"}</span>
                                  {x.tools.length ? <span className="block text-xs text-ink-2">Tools: {x.tools.join(", ")}</span> : null}
                                </li>
                              ))}
                            </ol>
                          </details>
                        ) : null}
                      </th>
                      <td className="py-2 pr-3 text-right tabular-nums">{r.tried - r.failed} of {r.tried}</td>
                      <td className="py-2 pr-3 text-right tabular-nums">
                        {part === "brain" ? (r.hindi === null || r.tried === r.failed ? "–" : `${r.hindi} of ${r.tried - r.failed}`)
                          : <Measure value={r.wrong_words} top={fewest} text={percent(r.wrong_words)} />}
                      </td>
                      {part === "brain" ? <td className="py-2 pr-3 text-right tabular-nums">{r.own_tools === null || r.tried === r.failed ? "–" : `${r.own_tools} of ${r.tried - r.failed}`}</td> : null}
                      <td className="py-2 pr-3 text-right tabular-nums"><Measure value={r.seconds} top={fast} text={secs(r.seconds)} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        );
      }) : null}
      <p className="mt-4 text-sm text-ink-2">The last result is kept until Neha&apos;s service restarts. The keys are never shown; the activity list says only that a comparison was started.</p>
    </Card>
  );
}
