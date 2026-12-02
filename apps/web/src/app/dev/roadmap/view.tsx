"use client";
import { useState } from "react";
import { Badge, Button, Card, control, Kpi, Progress, type Tone } from "@/components/polaris/ui";
import { agentPrompt, percentDone, statuses, type Status, type Ticket } from "@/lib/roadmap";

const labels: Record<Status, string> = {
  BACKLOG: "Not started", IN_PROGRESS: "In progress", READY_FOR_QC: "Ready to check",
  CHANGES_REQUESTED: "Needs changes", DONE: "Done",
};
const tones: Record<Status, Tone> = {
  BACKLOG: "todo", IN_PROGRESS: "progress", READY_FOR_QC: "approval", CHANGES_REQUESTED: "delayed", DONE: "closed",
};
const views = ["Phases", "Board", "By owner"] as const;

function TicketCard({ t }: { t: Ticket }) {
  const [note, setNote] = useState("");
  async function copy() {
    try {
      await navigator.clipboard.writeText(agentPrompt(t));
      setNote("Copied");
    } catch {
      setNote("Could not copy");
    }
  }
  return (
    <details className="rounded-lg border border-line bg-card p-3">
      <summary className="cursor-pointer">
        <span className="font-mono text-xs text-ink-2">{t.id}</span>{" "}
        <span className="text-sm font-medium">{t.title}</span>
        <span className="mt-2 flex flex-wrap gap-1">
          <Badge tone={tones[t.status]}>{labels[t.status]}</Badge>
          {t.ready ? <Badge tone="closed">Ready to start</Badge> : null}
          <Badge>{t.priority}</Badge>
          <Badge>{t.owner}</Badge>
        </span>
      </summary>
      <div className="mt-3 space-y-2 text-sm">
        <p><b>Done when:</b> {t.criteria}</p>
        <p><b>Needs first:</b> {t.needs}</p>
        <Button onClick={copy}>Copy AI prompt</Button> <span role="status">{note}</span>
      </div>
    </details>
  );
}

export function RoadmapView({ tickets }: { tickets: Ticket[] }) {
  const [view, setView] = useState<(typeof views)[number]>("Phases");
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("");
  const q = query.trim().toLowerCase();
  const shown = tickets.filter(
    (t) =>
      (!status || (status === "READY" ? t.ready : t.status === status)) &&
      `${t.id} ${t.title} ${t.owner}`.toLowerCase().includes(q),
  );
  const board = view === "Board";
  const keyOf = (t: Ticket): string => (view === "Phases" ? t.phase : board ? t.status : t.owner);
  const groups: string[] = board ? [...statuses] : [...new Set(tickets.map(keyOf))];
  const overall = percentDone(tickets);
  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-semibold">Roadmap</h1>
      <p className="text-ink-2">Read live from docs/ROADMAP.md. Change a ticket there, then refresh.</p>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Kpi label="All tickets" value={tickets.length} />
        <Kpi label="Done" value={tickets.filter((t) => t.status === "DONE").length} />
        <Kpi label="Ready to check" value={tickets.filter((t) => t.status === "READY_FOR_QC").length} />
        <Kpi label="Ready to start" value={tickets.filter((t) => t.ready).length} />
      </div>
      <Card title={`Overall: ${overall}% done`}><Progress value={overall} label="Overall progress" /></Card>
      <div className="flex flex-wrap items-center gap-2">
        {views.map((v) => (
          <Button key={v} kind={v === view ? "primary" : "secondary"} aria-pressed={v === view} onClick={() => setView(v)}>
            {v}
          </Button>
        ))}
        <input className={control} placeholder="Search tickets" aria-label="Search tickets" value={query} onChange={(e) => setQuery(e.target.value)} />
        <select className={control} aria-label="Status" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">Any status</option>
          <option value="READY">Ready to start</option>
          {statuses.map((s) => <option key={s} value={s}>{labels[s]}</option>)}
        </select>
        <span className="text-sm text-ink-2" role="status">{shown.length} shown</span>
      </div>
      <div className={board ? "grid gap-3 lg:grid-cols-5" : "space-y-5"}>
        {groups.map((g) => {
          const items = shown.filter((t) => keyOf(t) === g);
          if (items.length === 0 && !board) return null;
          return (
            <section key={g} className="min-w-0 space-y-2">
              <h2 className="font-semibold">
                {board ? labels[g as Status] : g} <span className="font-normal text-ink-2">({items.length})</span>
              </h2>
              {board ? null : <Progress value={percentDone(tickets.filter((t) => keyOf(t) === g))} label={`${g} progress`} />}
              {items.map((t) => <TicketCard key={t.id} t={t} />)}
            </section>
          );
        })}
      </div>
    </div>
  );
}
