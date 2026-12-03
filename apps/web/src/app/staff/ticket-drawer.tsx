"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Icon } from "@/components/icon";
import { Button, control, Field } from "@/components/polaris/ui";
import { useToast } from "@/components/polaris/toast";
import { ErrorNote, label, showTime, StatusBadge } from "@/components/public-page";
import { api, errorText, loadFile } from "@/lib/api";
import { useText } from "@/lib/browser";
import { isOpen } from "@/lib/board";
import { Calls } from "./calls";
import { useStaff } from "./context";
import type { Ticket } from "./page";

type Detail = {
  worker_id: string | null; worker: string | null; feedback: string | null; rating: number | null;
  events: { kind: string; note: string | null; actor: string | null; at: string }[];
  photos: { id: string; kind: string }[];
};
type Worker = { id: string; name: string; active: boolean; open: number; skills: number[]; ward_no: number };
type Candidate = { id: string; ticket_code: string; status: string; description: string; address: string; created_at: string };
export type Panel = "" | "assign" | "move" | "merge";
type Props = { ticket: Ticket; start: Panel; canMove: boolean; close: () => void; changed: () => void };
const wide = `${control} w-full`;

/** A private photo: it needs the login, so a normal image address cannot be used. */
function usePhoto(id: string): string {
  const [url, setUrl] = useState("");
  useEffect(() => {
    let made = "";
    let active = true;
    loadFile(`/staff/photos/${id}`).then((file) => {
      if (!active) return;
      made = URL.createObjectURL(file);
      setUrl(made);
    }, () => undefined);
    return () => {
      active = false;
      if (made) URL.revokeObjectURL(made);
    };
  }, [id]);
  return url;
}

function PhotoView({ id, name }: { id: string; name: string }) {
  const url = usePhoto(id);
  // eslint-disable-next-line @next/next/no-img-element
  return <figure className="text-xs text-ink-2">{url ? <img src={url} alt={name} className="h-36 w-full rounded-lg object-cover" /> : <div className="h-36 rounded-lg bg-subdued" />}{name}</figure>;
}

/** Drag the line to see the place before and after the work. */
function Compare({ before, after }: { before: string; after: string }) {
  const { t } = useText();
  const [at, setAt] = useState(50);
  const old = usePhoto(before);
  const fresh = usePhoto(after);
  if (!old || !fresh) return <div className="h-56 rounded-lg bg-subdued" />;
  return (
    <div>
      <div className="relative h-56 overflow-hidden rounded-lg">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={fresh} alt={t.photo_AFTER} className="absolute inset-0 size-full object-cover" />
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={old} alt={t.photo_BEFORE} className="absolute inset-0 size-full object-cover" style={{ clipPath: `inset(0 ${100 - at}% 0 0)` }} />
        <span aria-hidden="true" className="absolute inset-y-0 w-1 bg-white shadow" style={{ left: `calc(${at}% - 2px)` }} />
        <span aria-hidden="true" className="absolute bottom-2 left-2 rounded bg-black/70 px-2 py-0.5 text-xs text-white">{t.photo_BEFORE}</span>
        <span aria-hidden="true" className="absolute bottom-2 right-2 rounded bg-black/70 px-2 py-0.5 text-xs text-white">{t.photo_AFTER}</span>
      </div>
      <input type="range" min={0} max={100} value={at} aria-label={t.compare} className="mt-2 w-full accent-[var(--brand)]" onChange={(e) => setAt(Number(e.target.value))} />
    </div>
  );
}

export function TicketDrawer({ ticket, start, canMove, close, changed }: Props) {
  const { t, locale } = useText();
  const { wards, admin } = useStaff();
  const toast = useToast();
  const router = useRouter();
  const box = useRef<HTMLDialogElement>(null);
  const [detail, setDetail] = useState<Detail | null>(null);
  const [workers, setWorkers] = useState<Worker[]>([]);
  const [panel, setPanel] = useState<Panel>(start);
  const [list, setList] = useState<Candidate[] | null>(null);
  const [main, setMain] = useState<Candidate | null>(null);
  const [contact, setContact] = useState<{ name: string; mobile: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const ward = wards.find((w) => w.ward_no === ticket.ward_no);

  useEffect(() => {
    let active = true;
    const fail = (e: unknown) => { if (active) setError(errorText(e, t)); };
    box.current?.showModal();
    api<Detail>(`/staff/tickets/${ticket.id}/detail`, { login: true }).then((d) => { if (active) setDetail(d); }, fail);
    if (ward) api<Worker[]>(`/staff/workers?ward=${ward.id}`, { login: true }).then((w) => { if (active) setWorkers(w.filter((x) => x.active)); }, fail);
    return () => { active = false; };
  }, [ticket.id, ward, t]);

  useEffect(() => {
    if (panel !== "merge") return;
    let active = true;
    api<Candidate[]>(`/staff/tickets/${ticket.id}/duplicates`, { login: true }).then(
      (c) => { if (active) setList(c); }, (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [panel, ticket.id, t]);

  async function send(path: string, body: unknown, done: string) {
    setBusy(true);
    setError(null);
    try {
      await api(path, { login: true, body });
      toast(done);
      changed();
      box.current?.close();
    } catch (e) {
      setError(errorText(e, t));
      setBusy(false);
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const reason = String(form.get("reason") ?? "");
    const choice = String(form.get("choice") ?? "");
    if (panel === "assign") void send(`/staff/tickets/${ticket.id}/assign`, { worker_id: choice, reason }, t.assigned);
    else void send(`/staff/tickets/${ticket.id}/moves`, { to_ward_id: Number(choice), reason }, t.moveAsked);
  }

  async function showContact() {
    setError(null);
    try {
      setContact(await api(`/staff/tickets/${ticket.id}/contact`, { login: true, method: "POST" }));
    } catch (e) {
      setError(errorText(e, t));
    }
  }

  async function openChat() {
    setError(null);
    try {
      const chat = await api<{ id: string }>(`/staff/chat/tickets/${ticket.id}`, { login: true, method: "POST" });
      router.push(`/staff/messages#${chat.id}`);
    } catch (e) {
      setError(errorText(e, t));
    }
  }

  const name = locale === "hi" ? ticket.category_hi : ticket.category_en;
  const before = detail?.photos.find((p) => p.kind === "BEFORE");
  const after = detail?.photos.findLast((p) => p.kind === "AFTER");
  const others = detail?.photos.filter((p) => !before || !after || (p !== before && p !== after)) ?? [];
  const back = <Button onClick={() => { setPanel(""); setMain(null); }}>{t.back}</Button>;
  return (
    <dialog ref={box} onClose={close} aria-label={ticket.ticket_code} className="drawer !my-0 !mr-0 h-dvh !max-h-none w-full max-w-3xl overflow-y-auto bg-card p-6 text-ink">
      <div className="flex flex-col gap-4 text-sm">
        <div className="flex items-start justify-between gap-3">
          <h2 className="text-lg font-semibold">{ticket.ticket_code} · {name}</h2>
          <Button onClick={() => box.current?.close()}>{t.close}</Button>
        </div>
        <ErrorNote text={error} />
        <div className="grid gap-5 md:grid-cols-[1fr_16rem]">
        <div className="order-2 flex min-w-0 flex-col gap-4 md:order-1">
        <p className="text-base">{ticket.description}</p>
        {before && after ? <Compare before={before.id} after={after.id} /> : null}
        {others.length ? (
          <div className="grid grid-cols-2 gap-3">
            {others.map((p) => <PhotoView key={p.id} id={p.id} name={label(t, "photo", p.kind)} />)}
          </div>
        ) : null}
        <Calls ticket={ticket.id} />
        <h3 className="font-semibold">{t.timeline}</h3>
        <ol className="flex flex-col gap-2 border-l-2 border-line pl-4">
          {detail?.events.map((e, i) => (
            <li key={i}>{label(t, "event", e.kind)}{e.actor ? ` · ${e.actor}` : ""}<br /><span className="text-ink-2">{showTime(e.at, locale)} {e.note}</span></li>
          ))}
        </ol>
        </div>
        <div className="order-1 flex h-fit flex-col gap-4 rounded-xl bg-subdued p-4 md:sticky md:top-0 md:order-2">
        <p><StatusBadge status={ticket.status} /> {t.ward} {ticket.ward_no}</p>
        <p className="flex gap-2"><Icon name="pin" size={18} /><span>{[ticket.address, ticket.colony, ticket.landmark].filter(Boolean).join(" · ")}</span></p>
        <p className="flex gap-2"><Icon name="user" size={18} /><span>{t.workerName}: {detail?.worker ?? t.noWorker}</span></p>
        {ticket.escalate_at && isOpen(ticket.status) ? <p className="flex gap-2"><Icon name="clock" size={18} /><span>{t.deadline}: {showTime(ticket.escalate_at, locale)}</span></p> : null}
        {detail?.rating ? <p>{t.ratingShort}: {detail.rating}/5 {detail.feedback}</p> : null}
        {contact ? <p>{contact.name} · <a className="inline-flex min-h-11 items-center underline" href={`tel:${contact.mobile}`}>{contact.mobile}</a></p> : (
          <div><Button onClick={showContact}>{t.showContact}</Button> <span className="text-ink-2">{t.viewRecorded}</span></div>
        )}
        <div><Button onClick={openChat}>{t.chatAbout}</Button></div>
        {isOpen(ticket.status) && panel === "" ? (
          <div className="flex flex-wrap gap-2">
            <Button kind="primary" onClick={() => setPanel("assign")}>{t.assign}</Button>
            {canMove ? <Button onClick={() => setPanel("move")}>{t.move}</Button> : null}
            <Button onClick={() => setPanel("merge")}>{t.merge}</Button>
          </div>
        ) : null}
        {isOpen(ticket.status) && (panel === "assign" || panel === "move") ? (
          <form key={panel} className="flex flex-col gap-3 border-t border-line pt-3" onSubmit={submit}>
            <Field label={panel === "assign" ? t.chooseWorker : t.moveTo}>
              <select className={wide} name="choice" required defaultValue="">
                <option value="">{t.choose}</option>
                {panel === "assign"
                  ? workers.filter((w) => w.id !== ticket.worker_id).map((w) => <option key={w.id} value={w.id}>{w.name} · {t.openWork}: {w.open}</option>)
                  : wards.filter((w) => w.ward_no !== ticket.ward_no).map((w) => <option key={w.id} value={w.id}>{w.ward_no} · {w.name}</option>)}
              </select>
            </Field>
            <Field label={t.why}><textarea className={`${wide} py-2`} name="reason" rows={2} required minLength={3} maxLength={500} /></Field>
            <Button kind="primary" type="submit" loading={busy} loadingLabel={t.wait}>{panel === "assign" ? t.assign : admin ? t.confirm : t.moveSend}</Button>
            {back}
          </form>
        ) : null}
        {isOpen(ticket.status) && panel === "merge" ? (
          <div className="flex flex-col gap-3 border-t border-line pt-3">
            {main ? (
              <>
                <p>{t.mergeAsk} <strong>{ticket.ticket_code} → {main.ticket_code}</strong></p>
                <Button kind="primary" loading={busy} loadingLabel={t.wait} onClick={() => send(`/staff/tickets/${ticket.id}/merge`, { main_id: main.id }, t.merged)}>{t.confirm}</Button>
              </>
            ) : (
              <>
                <p>{list === null ? t.wait : list.length ? t.mergeChoose : t.mergeNone}</p>
                {list?.map((c) => (
                  <button key={c.id} type="button" className="rounded-lg border border-line p-3 text-left" onClick={() => setMain(c)}>
                    <strong>{c.ticket_code}</strong> <StatusBadge status={c.status} /><br />{c.description} · {c.address}
                  </button>
                ))}
              </>
            )}
            {back}
          </div>
        ) : null}
        </div>
        </div>
      </div>
    </dialog>
  );
}
