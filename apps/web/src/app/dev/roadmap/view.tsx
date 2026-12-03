"use client";
import { useState } from "react";
import { Icon } from "@/components/icon";
import { Badge, Button, Card, control, Kpi, KpiRow, PageHead, Progress, Segment, type Tone } from "@/components/polaris/ui";
import { agentPrompt, percentDone, statuses, type Status, type Ticket } from "@/lib/roadmap";

const labels: Record<Status, string> = {
  BACKLOG: "Not started", IN_PROGRESS: "In progress", READY_FOR_QC: "Ready to check",
  CHANGES_REQUESTED: "Needs changes", DONE: "Done", DROPPED: "Dropped",
};
const tones: Record<Status, Tone> = {
  BACKLOG: "todo", IN_PROGRESS: "progress", READY_FOR_QC: "approval", CHANGES_REQUESTED: "delayed", DONE: "closed", DROPPED: "neutral",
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
    <details className="rounded-2xl border border-line bg-card shadow-soft open:border-rose">
      <summary className="rounded-2xl p-4 hover:bg-subdued">
        <span className="flex items-start gap-3">
          <span className="min-w-0 flex-1 text-sm font-medium"><span className="block font-mono text-xs font-normal text-ink-2">{t.id}</span>{t.title}</span>
          <span className="turn text-rose"><Icon name="down" size={18} /></span>
        </span>
        <span className="mt-3 flex flex-wrap gap-1.5">
          <Badge tone={tones[t.status]}>{labels[t.status]}</Badge>
          {t.ready ? <Badge tone="closed">Ready to start</Badge> : null}
          <Badge>{t.priority}</Badge>
          <Badge>{t.owner}</Badge>
        </span>
      </summary>
      <div className="space-y-2 px-4 pb-4 text-sm">
        <p><b>Done when:</b> {t.criteria}</p>
        <p><b>Needs first:</b> {t.needs}</p>
        <Button onClick={copy}><span className="flex items-center gap-2"><Icon name="copy" size={18} />Copy AI prompt</span></Button> <span role="status">{note}</span>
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
      <PageHead title="Roadmap" help="Read live from docs/ROADMAP.md. Change a ticket there, then refresh." />
      <KpiRow>
        <Kpi icon="list" label="All tickets" value={tickets.length} />
        <Kpi icon="check" tone="closed" label="Done" value={tickets.filter((t) => t.status === "DONE").length} />
        <Kpi icon="search" tone="approval" label="Ready to check" value={tickets.filter((t) => t.status === "READY_FOR_QC").length} />
        <Kpi icon="tools" tone="progress" label="Ready to start" value={tickets.filter((t) => t.ready).length} />
      </KpiRow>
      <Card title={`Overall: ${overall}% done`}><Progress value={overall} label="Overall progress" /></Card>
      <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-line bg-card p-3 shadow-soft">
        <Segment label="View" value={view} onChange={setView} options={views.map((v) => [v, v] as const)} />
        <input type="search" className={`${control} min-w-40 flex-1`} placeholder="Search tickets" aria-label="Search tickets" value={query} onChange={(e) => setQuery(e.target.value)} />
        <select className={`${control} min-w-44`} aria-label="Status" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">Any status</option>
          <option value="READY">Ready to start</option>
          {statuses.map((s) => <option key={s} value={s}>{labels[s]}</option>)}
        </select>
        <span className="text-sm text-ink-2" role="status">{shown.length} shown</span>
      </div>
      <div className={board ? "grid gap-3 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-6" : "space-y-6"}>
        {groups.map((g) => {
          const items = shown.filter((t) => keyOf(t) === g);
          if (items.length === 0 && !board) return null;
          return (
            <section key={g} className={`min-w-0 space-y-2 ${board ? "rounded-3xl bg-[var(--neutral-bg)] p-3" : ""}`}>
              <h2 className={board ? "px-1 text-sm font-semibold" : "font-display text-2xl text-brand"}>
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
