"use client";

import { useEffect, useState } from "react";
import { Icon } from "@/components/icon";
import { ArchIcon, Badge, Button, Card, control, Empty, Kpi, KpiRow, Loading, PageHead, Segment, type Tone } from "@/components/polaris/ui";
import { Table } from "@/components/polaris/table";
import { useToast } from "@/components/polaris/toast";
import { ErrorNote, label, showTime, StatusBadge } from "@/components/public-page";
import { api, errorText, saveFile } from "@/lib/api";
import { columnOf, columns, dropResult, hoursLeft, type ColumnName } from "@/lib/board";
import { useNarrow, useText } from "@/lib/browser";
import { kindIcon } from "@/lib/kinds";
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
const tones: Record<ColumnName, Tone> = { TODO: "todo", IN_PROGRESS: "progress", PENDING_APPROVAL: "approval", CLOSED: "closed" };

/** One bar with a part for every status. The numbers are also written out. */
function Share({ parts }: { parts: [string, number, string][] }) {
  const { t } = useText();
  const total = parts.reduce((sum, [, n]) => sum + n, 0);
  return (
    <section aria-label={t.share} className="rounded-2xl border border-line bg-card p-5 shadow-soft">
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
  const narrow = useNarrow();
  const [data, setData] = useState<Data | null>(null);
  const [board, setBoard] = useState(false);
  const [status, setStatus] = useState("");
  const [category, setCategory] = useState("");
  const [code, setCode] = useState("");
  const [late, setLate] = useState(() => new URLSearchParams(window.location.search).get("show") === "late");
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
      await saveFile(`/staff/export/${file}?${query}`, `jnn-${file}`);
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

  /** What a card shows of one complaint. On the board the column already tells the usual status. */
  function inside(x: Ticket, place: string | null, always: boolean) {
    return (
      <>
        <span className="flex items-center gap-3"><ArchIcon icon={kindIcon(x.category_en)} size={40} /><span className="min-w-0"><strong className="block font-mono text-xs">{x.ticket_code}</strong><span className="block font-medium">{nameOf(x)}</span></span></span>
        {place ? <span className="text-ink-2">{place}</span> : null}
        <span className="flex items-center gap-1 text-ink-2"><Icon name="user" size={14} />{x.worker ?? t.noWorker}<span className="ml-auto flex items-center gap-1 tabular-nums"><Icon name="bell" size={14} />{x.reminder_count}/2</span></span>
        <span className="flex flex-wrap gap-1">
          {always || x.status === "REOPENED" || x.status === "AUTO_CLOSED" ? <StatusBadge status={x.status} /> : null}
          {due(x)}
          {x.escalation_level > 0 ? <Badge tone="delayed">{t.escalated}</Badge> : null}
          {!x.worker_id && columnOf(x.status) === "TODO" ? <Badge tone="delayed">{t.noWorker}</Badge> : null}
        </span>
      </>
    );
  }

  const s = data?.summary;
  const tickets = data?.tickets ?? [];
  const first = (change: () => void) => { setOffset(0); change(); };
  /** The list, never the board, on paper. The browser's print window can also save a PDF. */
  function printList() {
    setBoard(false);
    requestAnimationFrame(() => requestAnimationFrame(() => window.print()));
  }
  const chosen = [
    status && label(t, "status", status),
    category && categories.find((c) => String(c.id) === category)?.[locale === "hi" ? "name_hi" : "name_en"],
    late && t.onlyLate,
    code && `${t.ticketCode}: ${code}`,
  ].filter(Boolean).join(" · ");
  return (
    <>
      <PageHead title={t.staffTitle}>
        <Button disabled={busy} onClick={() => download("tickets.xlsx")}><span className="flex items-center gap-2"><Icon name="download" size={18} />Excel</span></Button>
        <Button disabled={busy} onClick={() => download("tickets.csv")}><span className="flex items-center gap-2"><Icon name="download" size={18} />CSV</span></Button>
        <Button disabled={!data} title={t.printPdfHelp} onClick={printList}><span className="flex items-center gap-2"><Icon name="form" size={18} />{t.printPdf}</span></Button>
      </PageHead>
      <p className="hidden text-sm print:block">{t.printedOn} {showTime(new Date().toISOString(), locale)} · {offset + 1}–{offset + tickets.length} {t.printRows}{chosen ? ` · ${chosen}` : ""}</p>
      <ErrorNote text={error} />
      {s ? (
        <KpiRow>
          <Kpi label={t.kpiTotal} icon="list" value={s.total} />
          <Kpi label={t.status_IN_PROGRESS} icon="tools" tone="progress" value={s.in_progress} />
          <Kpi label={t.status_PENDING_APPROVAL} icon="user" tone="approval" value={s.waiting} />
          <Kpi label={t.late} icon="clock" tone="delayed" value={s.delayed} />
          <Kpi label={t.status_CLOSED} icon="check" tone="closed" value={s.closed} />
        </KpiRow>
      ) : null}
      {s && s.total > 0 ? <Share parts={[[t.status_TODO, s.todo, "todo"], [t.status_IN_PROGRESS, s.in_progress, "progress"], [t.status_PENDING_APPROVAL, s.waiting, "approval"], [t.status_CLOSED, s.closed, "closed"]]} /> : null}
      {s && s.escalated + s.needs_worker > 0 ? (
        <div className="no-print flex flex-wrap items-center gap-3 rounded-2xl bg-[var(--delayed-bg)] px-4 py-3 text-sm text-[var(--delayed)]">
          <Icon name="warning" />
          <p role="status" className="flex-1">{t.escalated}: {s.escalated} · {t.noWorker}: {s.needs_worker}. {t.assignNow}</p>
          {late ? null : <Button onClick={() => first(() => setLate(true))}>{t.onlyLate}</Button>}
        </div>
      ) : null}
      {data && data.moves.length > 0 ? (
        <div className="no-print"><Card icon="map" title={t.movesTitle}>
          <ul className="flex flex-col gap-3 text-sm">
            {data.moves.map((m) => (
              <li key={m.id} className="flex flex-wrap items-center gap-4 rounded-2xl bg-subdued p-4">
                <ArchIcon icon={kindIcon(m.category_en)} size={44} />
                <span className="min-w-0 flex-1 basis-56"><strong className="block">{nameOf(m)} <span className="font-mono text-xs font-normal text-ink-2">{m.ticket_code}</span></strong>{t.ward} {m.from_ward} → {m.to_ward}: {m.reason}</span>
                {admin ? (
                  <span className="flex flex-wrap gap-2">
                    <Button kind="primary" disabled={busy} onClick={() => decide(m, true)}>{t.approve}</Button>
                    <Button kind="danger" disabled={busy} onClick={() => decide(m, false)}>{t.refuse}</Button>
                  </span>
                ) : <span className="text-ink-2">{t.moveWaiting}</span>}
              </li>
            ))}
          </ul>
        </Card></div>
      ) : null}
      <div className="no-print grid grid-cols-2 items-center gap-3 rounded-2xl border border-line bg-card p-3 text-sm shadow-soft md:flex md:flex-wrap">
        <input type="search" aria-label={t.ticketCode} placeholder={t.ticketCode} className={`${control} min-w-40 flex-1 ${board ? "" : "max-md:col-span-2"}`} value={code} onChange={(e) => first(() => setCode(e.target.value))} />
        {board ? null : (
          <select aria-label={t.statusWord} className={`${control} min-w-0 md:min-w-44`} value={status} onChange={(e) => first(() => setStatus(e.target.value))}>
            <option value="">{t.allStatuses}</option>
            {["TODO", "IN_PROGRESS", "PENDING_APPROVAL", "REOPENED", "CLOSED", "AUTO_CLOSED", "DUPLICATE"].map((x) => <option key={x} value={x}>{label(t, "status", x)}</option>)}
          </select>
        )}
        <select aria-label={t.category} className={`${control} min-w-0 md:min-w-44`} value={category} onChange={(e) => first(() => setCategory(e.target.value))}>
          <option value="">{t.allCategories}</option>
          {categories.filter((c) => c.parent_id === null).map((c) => <option key={c.id} value={c.id}>{locale === "hi" ? c.name_hi : c.name_en}</option>)}
        </select>
        <label className="flex min-h-11 items-center gap-2 px-1"><input type="checkbox" className="!mt-0" checked={late} onChange={(e) => first(() => setLate(e.target.checked))} /> {t.onlyLate}</label>
        <Segment label={t.view} value={board} onChange={setBoard} options={[[false, t.list], [true, t.board]]} className="justify-self-end" />
      </div>
      {!data ? (error ? null : <Loading text={t.wait} />) : tickets.length === 0 ? <Empty icon="list" text={t.noTickets} /> : null}
      {board ? (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {columns.map((column) => (
            <section key={column} aria-label={label(t, "status", column)} className={`rounded-3xl border-2 border-dashed bg-[var(--neutral-bg)] p-3 ${dragged && columnOf(dragged.status) !== column ? "border-rose" : "border-transparent"}`} onDragOver={(e) => e.preventDefault()} onDrop={() => drop(column)}>
              <h2 className="mb-3 flex items-center gap-2 px-1 text-sm font-semibold"><span aria-hidden="true" className="size-2.5 rounded-full" style={{ background: `var(--${tones[column]})` }} /><span className="flex-1">{label(t, "status", column)}</span><span className="rounded-full bg-card px-2.5 py-0.5 text-xs tabular-nums">{tickets.filter((x) => columnOf(x.status) === column).length}</span></h2>
              <ul className="flex flex-col gap-2">
                {tickets.filter((x) => columnOf(x.status) === column).map((x) => (
                  <li key={x.id}>
                    <button type="button" draggable onDragStart={() => setDragged(x)} onDragEnd={() => setDragged(null)}
                      onClick={() => setShown({ ticket: x, panel: "" })}
                      className={`lift flex w-full flex-col gap-2 rounded-2xl border border-line bg-card p-3.5 text-left text-sm shadow-soft ${dragged?.id === x.id ? "scale-[1.02] opacity-70 shadow-lift" : ""}`}>
                      {inside(x, x.colony, false)}
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </div>
      ) : narrow && tickets.length > 0 ? (
        <div className="@container">
          <ul aria-label={t.staffTitle} className="grid gap-3 @xl:grid-cols-2">
            {tickets.map((x) => (
              <li key={x.id}>
                <button type="button" onClick={() => setShown({ ticket: x, panel: "" })} className="lift flex h-full w-full flex-col gap-2.5 rounded-2xl border border-line bg-card p-4 text-left text-sm shadow-soft">
                  {inside(x, [`${t.ward} ${x.ward_no}`, x.colony].filter(Boolean).join(" · "), true)}
                </button>
              </li>
            ))}
          </ul>
        </div>
      ) : tickets.length > 0 ? (
        <Table label={t.staffTitle} head={[t.ticketCode, t.category, t.ward, t.statusWord, t.workerName, t.deadline]}>
              {tickets.map((x) => (
                <tr key={x.id} className="border-t border-line hover:bg-subdued">
                  <td className="px-4 py-2"><button type="button" className="min-h-11 whitespace-nowrap rounded-lg font-mono font-medium text-rose hover:underline" onClick={() => setShown({ ticket: x, panel: "" })}>{x.ticket_code}</button></td>
                  <td className="px-4 py-2"><span className="flex items-center gap-3"><ArchIcon icon={kindIcon(x.category_en)} size={32} />{nameOf(x)}</span></td>
                  <td className="px-4 py-2">{x.ward_no}</td>
                  <td className="px-4 py-2"><span className="flex flex-wrap gap-1"><StatusBadge status={x.status} />{x.escalation_level > 0 ? <Badge tone="delayed">{t.escalated}</Badge> : null}</span></td>
                  <td className="px-4 py-2">{x.worker ?? t.noWorker}</td>
                  <td className="whitespace-nowrap px-4 py-2">{x.escalate_at && columnOf(x.status) !== "CLOSED" ? <span className="flex items-center gap-2">{showTime(x.escalate_at, locale)} {due(x)}</span> : ""}</td>
                </tr>
              ))}
        </Table>
      ) : null}
      {offset > 0 || tickets.length === PAGE ? (
        <div className="no-print flex gap-2">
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
