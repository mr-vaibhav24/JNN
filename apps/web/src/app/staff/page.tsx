"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Button, Card, control, Field } from "@/components/polaris/ui";
import { ErrorNote, PublicPage, showTime, StatusBadge } from "@/components/public-page";
import { api, ApiError, errorText, logout } from "@/lib/api";
import { useText } from "@/lib/browser";

type Me = { role: string; full_name: string; ward_no: number | null };
type Ticket = { id: string; ticket_code: string; status: string; ward_no: number; category_en: string; category_hi: string; description: string; address: string };
type Move = { id: number; ticket_code: string; category_en: string; category_hi: string; from_ward: number; to_ward: number; reason: string };
type Candidate = { id: string; ticket_code: string; status: string; description: string; address: string; created_at: string };
type Ward = { id: number; ward_no: number; name: string };
type Panel = { ticket: string; kind: "move" } | { ticket: string; kind: "merge"; list: Candidate[]; main: Candidate | null };

const wide = `${control} w-full`;
const open = (status: string) => ["TODO", "IN_PROGRESS", "REOPENED"].includes(status);
const isAdmin = (me: Me | null) => me?.role === "NIGAM_ADMIN" || me?.role === "DEV_ADMIN";

export default function StaffPage() {
  const { t, locale } = useText();
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [moves, setMoves] = useState<Move[]>([]);
  const [wards, setWards] = useState<Ward[]>([]);
  const [panel, setPanel] = useState<Panel | null>(null);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const person = await api<Me>("/auth/me", { login: true });
      if (person.role === "WORKER") return router.replace("/worker");
      const [list, asked, catalog] = await Promise.all([
        api<Ticket[]>("/staff/tickets", { login: true }),
        api<Move[]>("/staff/moves", { login: true }),
        api<{ wards: Ward[] }>("/public/catalog"),
      ]);
      setMe(person);
      setTickets(list);
      setMoves(asked);
      setWards(catalog.wards);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) router.replace("/login");
      else setError(errorText(e, t));
    }
  }, [router, t]);

  useEffect(() => {
    const timer = setTimeout(() => void load(), 0);
    return () => clearTimeout(timer);
  }, [load]);

  async function act(work: () => Promise<void>, done?: string) {
    setBusy(true);
    setError(null);
    setNote("");
    try {
      await work();
      if (done) {
        setPanel(null);
        setNote(done);
      }
    } catch (e) {
      setError(errorText(e, t));
    }
    if (done) await load();
    setBusy(false);
  }

  const post = (path: string, body: unknown) => api<void>(path, { login: true, body });

  function askMove(event: FormEvent<HTMLFormElement>, ticket: string) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    void act(() => post(`/staff/tickets/${ticket}/moves`, {
      to_ward_id: Number(form.get("ward")), reason: String(form.get("reason") ?? ""),
    }), t.moveAsked);
  }

  const openMerge = (ticket: string) => act(async () => {
    const list = await api<Candidate[]>(`/staff/tickets/${ticket}/duplicates`, { login: true });
    setPanel({ ticket, kind: "merge", list, main: null });
  });

  const nameOf = (c: { category_en: string; category_hi: string }) => (locale === "hi" ? c.category_hi : c.category_en);

  function renderPanel(ticket: Ticket) {
    if (panel?.ticket !== ticket.id) return null;
    const cancel = <Button onClick={() => setPanel(null)}>{t.back}</Button>;
    if (panel.kind === "move") {
      return (
        <form className="flex flex-col gap-3 border-t border-line pt-3" onSubmit={(e) => askMove(e, ticket.id)}>
          <Field label={t.moveTo}>
            <select className={wide} name="ward" required defaultValue="">
              <option value="">{t.choose}</option>
              {wards.filter((w) => w.ward_no !== ticket.ward_no).map((w) => <option key={w.id} value={w.id}>{w.ward_no} · {w.name}</option>)}
            </select>
          </Field>
          <Field label={t.moveReason}><textarea className={`${wide} py-2`} name="reason" rows={2} required minLength={3} maxLength={500} /></Field>
          <Button kind="primary" type="submit" loading={busy} loadingLabel={t.wait}>{t.moveSend}</Button>
          {cancel}
        </form>
      );
    }
    const main = panel.main;
    if (main) {
      return (
        <div className="flex flex-col gap-3 border-t border-line pt-3">
          <p>{t.mergeAsk} <strong>{ticket.ticket_code} → {main.ticket_code}</strong></p>
          <Button kind="primary" loading={busy} loadingLabel={t.wait}
            onClick={() => act(() => post(`/staff/tickets/${ticket.id}/merge`, { main_id: main.id }), t.merged)}>{t.confirm}</Button>
          <Button onClick={() => setPanel({ ...panel, main: null })}>{t.back}</Button>
        </div>
      );
    }
    return (
      <div className="flex flex-col gap-3 border-t border-line pt-3">
        <p>{panel.list.length ? t.mergeChoose : t.mergeNone}</p>
        {panel.list.map((c) => (
          <button key={c.id} type="button" className="rounded-lg border border-line p-3 text-left" onClick={() => setPanel({ ...panel, main: c })}>
            <strong>{c.ticket_code}</strong> <StatusBadge status={c.status} /><br />
            {c.description} · {c.address}<br /><span className="text-ink-2">{showTime(c.created_at, locale)}</span>
          </button>
        ))}
        {cancel}
      </div>
    );
  }

  return (
    <PublicPage title={t.staffTitle}>
      {me ? (
        <div className="flex items-center justify-between">
          <span>{me.full_name}{me.ward_no ? ` · ${t.ward} ${me.ward_no}` : ""}</span>
          <Button onClick={async () => { await logout().catch(() => undefined); router.replace("/login"); }}>{t.logout}</Button>
        </div>
      ) : <p>{error ? <Link className="underline" href="/login">{t.login}</Link> : t.wait}</p>}
      <ErrorNote text={error} />
      <p aria-live="polite" className="text-sm text-[var(--closed)]">{note}</p>
      {moves.length > 0 ? (
        <Card title={t.movesTitle}>
          <ul className="flex flex-col gap-4 text-sm">
            {moves.map((m) => (
              <li key={m.id} className="flex flex-col gap-2">
                <strong>{m.ticket_code} · {nameOf(m)}</strong>
                <span>{t.ward} {m.from_ward} → {m.to_ward}: {m.reason}</span>
                {isAdmin(me) ? (
                  <span className="flex gap-2">
                    <Button kind="primary" disabled={busy} onClick={() => act(() => post(`/staff/moves/${m.id}/decide`, { approve: true }), t.moveApproved)}>{t.approve}</Button>
                    <Button kind="danger" disabled={busy} onClick={() => act(() => post(`/staff/moves/${m.id}/decide`, { approve: false }), t.moveRefused)}>{t.refuse}</Button>
                  </span>
                ) : <span className="text-ink-2">{t.moveWaiting}</span>}
              </li>
            ))}
          </ul>
        </Card>
      ) : null}
      {me && tickets.length === 0 ? <p>{t.noTickets}</p> : null}
      {tickets.map((ticket) => (
        <Card key={ticket.id} title={`${ticket.ticket_code} · ${nameOf(ticket)}`}>
          <div className="flex flex-col gap-3 text-sm">
            <p><StatusBadge status={ticket.status} /> {t.ward} {ticket.ward_no}</p>
            <p>{ticket.description} · {ticket.address}</p>
            {open(ticket.status) && panel?.ticket !== ticket.id ? (
              <div className="flex flex-wrap gap-2">
                {moves.some((m) => m.ticket_code === ticket.ticket_code) ? null : (
                  <Button disabled={busy} onClick={() => setPanel({ ticket: ticket.id, kind: "move" })}>{t.move}</Button>
                )}
                <Button disabled={busy} onClick={() => openMerge(ticket.id)}>{t.merge}</Button>
              </div>
            ) : null}
            {renderPanel(ticket)}
          </div>
        </Card>
      ))}
    </PublicPage>
  );
}
