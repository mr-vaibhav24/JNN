"use client";

import { useEffect, useState } from "react";
import { Icon } from "@/components/icon";
import { Badge, Button, Card, control, Kpi } from "@/components/polaris/ui";
import { useToast } from "@/components/polaris/toast";
import { ErrorNote, label, showTime, StatusBadge } from "@/components/public-page";
import { api, errorText, loadFile } from "@/lib/api";
import { columnOf, columns, dropResult, hoursLeft, type ColumnName } from "@/lib/board";
import { useText } from "@/lib/browser";
import { useStaff } from "./context";
import { TicketDrawer, type Panel } from "./ticket-drawer";

export type Ticket = {
  id: string; ticket_code: string; status: string; ward_no: number; category_en: string; category_hi: string;
  description: string; colony: string | null; address: string; landmark: string | null; escalate_at: string | null;
  escalation_level: number; worker_id: string | null; worker: string | null; late: boolean; reminder_count: number;
};
type Summary = Record<"total" | "todo" | "in_progress" | "waiting" | "closed" | "delayed" | "escalated" | "needs_worker", number>;
type Move = { id: number; ticket_code: string; category_en: string; category_hi: string; from_ward: number; to_ward: number; reason: string };
type Data = { summary: Summary; tickets: Ticket[]; moves: Move[]; at: number };
const PAGE = 100;

/** One bar with a part for every status. The numbers are also written out. */
function Share({ parts }: { parts: [string, number, string][] }) {
  const { t } = useText();
  const total = parts.reduce((sum, [, n]) => sum + n, 0);
  return (
    <section aria-label={t.share} className="rounded-xl border border-line bg-card p-4">
      <div aria-hidden="true" className="flex h-3 gap-0.5 overflow-hidden rounded-full bg-[var(--neutral-bg)]">
        {parts.map(([name, n, tone]) => (n ? <span key={name} style={{ width: `${(n / total) * 100}%`, background: `var(--${tone})` }} /> : null))}
      </div>
      <ul className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-sm">
        {parts.map(([name, n, tone]) => (
          <li key={name} className="flex items-center gap-2"><span aria-hidden="true" className="size-2.5 rounded-full" style={{ background: `var(--${tone})` }} />{name} <strong className="tabular-nums">{n}</strong></li>
        ))}
      </ul>
    </section>
  );
}

export default function StaffPage() {
  const { t, locale } = useText();
  const { admin, categories, query } = useStaff();
  const toast = useToast();
  const [data, setData] = useState<Data | null>(null);
  const [board, setBoard] = useState(false);
  const [status, setStatus] = useState("");
  const [category, setCategory] = useState("");
  const [code, setCode] = useState("");
  const [late, setLate] = useState(false);
  const [offset, setOffset] = useState(0);
  const [again, setAgain] = useState(0);
  const [shown, setShown] = useState<{ ticket: Ticket; panel: Panel } | null>(null);
  const [dragged, setDragged] = useState<Ticket | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const filter = new URLSearchParams(query);
    filter.set("offset", String(offset));
    if (status && !board) filter.set("status", status);
    if (category) filter.set("category", category);
    if (late) filter.set("late", "true");
    const digits = code.replace(/\D/g, "").slice(0, 12);
    if (digits) filter.set("code", digits);
    // A short wait, so that typing does not send many requests.
    const timer = setTimeout(async () => {
      try {
        const [summary, tickets, moves] = await Promise.all([
          api<Summary>(`/staff/summary?${query}`, { login: true }),
          api<Ticket[]>(`/staff/tickets?${filter}`, { login: true }),
          api<Move[]>("/staff/moves", { login: true }),
        ]);
        if (active) setData({ summary, tickets, moves, at: Date.now() });
        if (active) setError(null);
      } catch (e) {
        if (active) setError(errorText(e, t));
      }
    }, 250);
    return () => { active = false; clearTimeout(timer); };
  }, [query, offset, status, category, late, code, board, again, t]);

  const reload = () => setAgain((n) => n + 1);
  const nameOf = (c: { category_en: string; category_hi: string }) => (locale === "hi" ? c.category_hi : c.category_en);

  async function decide(move: Move, approve: boolean) {
    setBusy(true);
    try {
      await api(`/staff/moves/${move.id}/decide`, { login: true, body: { approve } });
      toast(approve ? t.moveApproved : t.moveRefused);
    } catch (e) {
      setError(errorText(e, t));
    }
    reload();
    setBusy(false);
  }

  async function download(file: string) {
    setBusy(true);
    try {
      const url = URL.createObjectURL(await loadFile(`/staff/export/${file}?${query}`));
      const link = document.createElement("a");
      link.href = url;
      link.download = `jnn-${file}`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 10_000);
    } catch (e) {
      setError(errorText(e, t));
    }
    setBusy(false);
  }

  function drop(column: ColumnName) {
    if (!dragged) return;
    const result = dropResult(dragged.status, column);
    if (result === "assign") setShown({ ticket: dragged, panel: "assign" });
    else if (result !== "nothing") toast(t[result]);
    setDragged(null);
  }

  /** How much time is left. */
  function due(ticket: Ticket) {
    if (!ticket.escalate_at || !["TODO", "IN_PROGRESS", "REOPENED"].includes(ticket.status)) return ticket.late ? <Badge tone="delayed">{t.late}</Badge> : null;
    const hours = hoursLeft(ticket.escalate_at, data?.at ?? 0);
    return <Badge tone={hours < 0 ? "delayed" : hours < 6 ? "progress" : "neutral"}>{Math.abs(hours)} {hours < 0 ? t.overHours : t.leftHours}</Badge>;
  }

  function badges(ticket: Ticket) {
    return (
      <>
        {due(ticket)}
        {ticket.escalation_level > 0 ? <Badge tone="delayed">{t.escalated}</Badge> : null}
        {!ticket.worker_id && columnOf(ticket.status) === "TODO" ? <Badge tone="delayed">{t.noWorker}</Badge> : null}
        {ticket.status === "REOPENED" || ticket.status === "AUTO_CLOSED" ? <StatusBadge status={ticket.status} /> : null}
      </>
    );
  }

  const s = data?.summary;
  const tickets = data?.tickets ?? [];
  const first = (change: () => void) => { setOffset(0); change(); };
  return (
    <>
      <h1 className="text-2xl font-semibold">{t.staffTitle}</h1>
      <ErrorNote text={error} />
      {s ? (
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
          <Kpi label={t.kpiTotal} value={s.total} />
          <Kpi label={t.status_IN_PROGRESS} value={s.in_progress} />
          <Kpi label={t.status_PENDING_APPROVAL} value={s.waiting} />
          <Kpi label={t.late} value={s.delayed} />
          <Kpi label={t.status_CLOSED} value={s.closed} />
        </div>
      ) : null}
      {s && s.total > 0 ? <Share parts={[[t.status_TODO, s.todo, "todo"], [t.status_IN_PROGRESS, s.in_progress, "progress"], [t.status_PENDING_APPROVAL, s.waiting, "approval"], [t.status_CLOSED, s.closed, "closed"]]} /> : null}
      {s && s.escalated + s.needs_worker > 0 ? (
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-[var(--delayed)] bg-[var(--delayed-bg)] px-4 py-3 text-sm text-[var(--delayed)]">
          <Icon name="warning" />
          <p role="status" className="flex-1">{t.escalated}: {s.escalated} · {t.noWorker}: {s.needs_worker}. {t.assignNow}</p>
          {late ? null : <Button onClick={() => first(() => setLate(true))}>{t.onlyLate}</Button>}
        </div>
      ) : null}
      {data && data.moves.length > 0 ? (
        <Card title={t.movesTitle}>
          <ul className="flex flex-col gap-4 text-sm">
            {data.moves.map((m) => (
              <li key={m.id} className="flex flex-col gap-2">
                <strong>{m.ticket_code} · {nameOf(m)}</strong>
                <span>{t.ward} {m.from_ward} → {m.to_ward}: {m.reason}</span>
                {admin ? (
                  <span className="flex gap-2">
                    <Button kind="primary" disabled={busy} onClick={() => decide(m, true)}>{t.approve}</Button>
                    <Button kind="danger" disabled={busy} onClick={() => decide(m, false)}>{t.refuse}</Button>
                  </span>
                ) : <span className="text-ink-2">{t.moveWaiting}</span>}
              </li>
            ))}
          </ul>
        </Card>
      ) : null}
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <input aria-label={t.ticketCode} placeholder={t.ticketCode} className={control} value={code} onChange={(e) => first(() => setCode(e.target.value))} />
        {board ? null : (
          <select aria-label={t.statusWord} className={control} value={status} onChange={(e) => first(() => setStatus(e.target.value))}>
            <option value="">{t.allStatuses}</option>
            {["TODO", "IN_PROGRESS", "PENDING_APPROVAL", "REOPENED", "CLOSED", "AUTO_CLOSED", "DUPLICATE"].map((x) => <option key={x} value={x}>{label(t, "status", x)}</option>)}
          </select>
        )}
        <select aria-label={t.category} className={control} value={category} onChange={(e) => first(() => setCategory(e.target.value))}>
          <option value="">{t.allCategories}</option>
          {categories.filter((c) => c.parent_id === null).map((c) => <option key={c.id} value={c.id}>{locale === "hi" ? c.name_hi : c.name_en}</option>)}
        </select>
        <label className="flex min-h-10 items-center gap-2"><input type="checkbox" checked={late} onChange={(e) => first(() => setLate(e.target.checked))} /> {t.onlyLate}</label>
        <div role="group" aria-label={t.view} className="flex rounded-lg bg-[var(--neutral-bg)] p-1">
          <Button aria-pressed={!board} kind={board ? "secondary" : "primary"} onClick={() => setBoard(false)}>{t.list}</Button>
          <Button aria-pressed={board} kind={board ? "primary" : "secondary"} onClick={() => setBoard(true)}>{t.board}</Button>
        </div>
        <Button disabled={busy} onClick={() => download("tickets.xlsx")}>Excel</Button>
        <Button disabled={busy} onClick={() => download("tickets.csv")}>CSV</Button>
      </div>
      {!data ? <p>{t.wait}</p> : tickets.length === 0 ? <p>{t.noTickets}</p> : null}
      {board ? (
        <div className="grid gap-3 md:grid-cols-4">
          {columns.map((column) => (
            <section key={column} aria-label={label(t, "status", column)} className={`rounded-xl border-2 border-dashed bg-subdued p-3 ${dragged && columnOf(dragged.status) !== column ? "border-[var(--line-strong)]" : "border-transparent"}`} onDragOver={(e) => e.preventDefault()} onDrop={() => drop(column)}>
              <h2 className="mb-2 flex items-center justify-between text-sm font-semibold">{label(t, "status", column)}<span className="rounded-full bg-[var(--neutral-bg)] px-2 text-xs tabular-nums text-[var(--neutral)]">{tickets.filter((x) => columnOf(x.status) === column).length}</span></h2>
              <ul className="flex flex-col gap-2">
                {tickets.filter((x) => columnOf(x.status) === column).map((x) => (
                  <li key={x.id}>
                    <button type="button" draggable onDragStart={() => setDragged(x)} onDragEnd={() => setDragged(null)}
                      onClick={() => setShown({ ticket: x, panel: "" })}
                      className={`flex w-full flex-col gap-1 rounded-lg border border-line bg-card p-3 text-left text-sm shadow-xs hover:-translate-y-0.5 hover:shadow-md ${dragged?.id === x.id ? "scale-[1.02] opacity-70 shadow-lg" : ""}`}>
                      <strong>{x.ticket_code}</strong>
                      <span>{nameOf(x)}{x.colony ? ` · ${x.colony}` : ""}</span>
                      <span className="flex items-center gap-1 text-ink-2"><Icon name="user" size={14} />{x.worker ?? t.noWorker}<span className="ml-auto flex items-center gap-1 tabular-nums"><Icon name="bell" size={14} />{x.reminder_count}/2</span></span>
                      <span className="flex flex-wrap gap-1">{badges(x)}</span>
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </div>
      ) : tickets.length > 0 ? (
        <div className="overflow-x-auto rounded-xl border border-line bg-card" tabIndex={0} role="region" aria-label={t.staffTitle}>
          <table className="w-full text-left text-sm">
            <thead className="bg-subdued text-ink-2">
              <tr>{[t.ticketCode, t.category, t.ward, t.statusWord, t.workerName, t.deadline].map((h) => <th key={h} scope="col" className="whitespace-nowrap px-4 py-3 font-medium">{h}</th>)}</tr>
            </thead>
            <tbody>
              {tickets.map((x) => (
                <tr key={x.id} className="border-t border-line hover:bg-subdued">
                  <td className="px-4 py-2"><button type="button" className="min-h-10 whitespace-nowrap font-medium underline" onClick={() => setShown({ ticket: x, panel: "" })}>{x.ticket_code}</button></td>
                  <td className="px-4 py-2">{nameOf(x)}</td>
                  <td className="px-4 py-2">{x.ward_no}</td>
                  <td className="px-4 py-2"><span className="flex flex-wrap gap-1"><StatusBadge status={x.status} />{x.escalation_level > 0 ? <Badge tone="delayed">{t.escalated}</Badge> : null}</span></td>
                  <td className="px-4 py-2">{x.worker ?? t.noWorker}</td>
                  <td className="whitespace-nowrap px-4 py-2">{x.escalate_at && columnOf(x.status) !== "CLOSED" ? <span className="flex items-center gap-2">{showTime(x.escalate_at, locale)} {due(x)}</span> : ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      {offset > 0 || tickets.length === PAGE ? (
        <div className="flex gap-2">
          <Button disabled={offset === 0} onClick={() => setOffset(offset - PAGE)}>{t.back}</Button>
          <Button disabled={tickets.length < PAGE} onClick={() => setOffset(offset + PAGE)}>{t.next}</Button>
        </div>
      ) : null}
      {shown ? (
        <TicketDrawer key={shown.ticket.id} ticket={shown.ticket} start={shown.panel} close={() => setShown(null)} changed={reload}
          canMove={!data?.moves.some((m) => m.ticket_code === shown.ticket.ticket_code)} />
      ) : null}
    </>
  );
}
