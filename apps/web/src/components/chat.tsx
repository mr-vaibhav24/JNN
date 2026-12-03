"use client";

import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { Badge, Button, Card, control, Field } from "@/components/polaris/ui";
import { ErrorNote, showTime } from "@/components/public-page";
import { api, errorText, liveToken } from "@/lib/api";
import { useText } from "@/lib/browser";

type Thread = { id: string; kind: string; title: string; can_post: boolean; last_at: string; last_id: number; unread: number };
type Message = { id: number; sender: string; mine: boolean; body: string; at: string };
type Person = { id: string; name: string; role: string; ward_no: number | null };
const wide = `${control} w-full`;
const POLL_MS = 30_000;
const PAGE = 100;

/** Tells when there may be news. The live line only carries ids; every 30 seconds it looks anyway. */
function useNews(look: () => void): void {
  useEffect(() => {
    let closed = false;
    let socket: WebSocket | null = null;
    let wait: ReturnType<typeof setTimeout> | undefined;
    async function connect() {
      try {
        const token = await liveToken();
        if (closed) return;
        const address = new URL("/api/v1/staff/chat/live", window.location.href);
        address.protocol = address.protocol === "https:" ? "wss:" : "ws:";
        socket = new WebSocket(address);
        socket.onopen = () => socket?.send(token);
        socket.onmessage = look;
        socket.onclose = () => { if (!closed) wait = setTimeout(() => void connect(), 10_000); };
      } catch {
        if (!closed) wait = setTimeout(() => void connect(), POLL_MS);
      }
    }
    void connect();
    const poll = setInterval(look, POLL_MS);
    return () => {
      closed = true;
      clearTimeout(wait);
      clearInterval(poll);
      socket?.close();
    };
  }, [look]);
}

/** Chat for workers, Parshads and admins. The address may end with #<id> of one chat. */
export function Chat({ role }: { role: string }) {
  const { t, locale } = useText();
  const [threads, setThreads] = useState<Thread[] | null>(null);
  const [open, setOpen] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [more, setMore] = useState(false);
  const [people, setPeople] = useState<Person[] | null>(null);
  const [form, setForm] = useState<"" | "person" | "notice">("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const end = useRef<HTMLDivElement>(null);
  const shown = useRef("");
  const admin = role === "NIGAM_ADMIN" || role === "DEV_ADMIN";

  const look = useCallback(() => {
    async function load() {
      try {
        if (open) {
          const list = await api<Message[]>(`/staff/chat/threads/${open}/messages`, { login: true });
          if (shown.current !== open) return; // another chat was opened meanwhile
          const first = list[0]?.id ?? 0;
          setMessages((old) => [...old.filter((m) => m.id < first), ...list]);
          setMore((was) => was || list.length === PAGE);
          const last = list.at(-1);
          if (last && document.visibilityState === "visible") await api(`/staff/chat/threads/${open}/read`, { login: true, body: { to: last.id } });
        }
        setThreads(await api<Thread[]>("/staff/chat/threads", { login: true }));
      } catch (e) {
        setError(errorText(e, t));
      }
    }
    void load();
  }, [open, t]);

  useEffect(() => {
    shown.current = open;
    const timer = setTimeout(look, 0);
    return () => clearTimeout(timer);
  }, [open, look]);
  useNews(look);

  // Read after the page has opened: while it is being drawn, the address is still the old page's.
  useEffect(() => {
    const read = () => setOpen(window.location.hash.slice(1));
    const timer = setTimeout(read, 0);
    window.addEventListener("hashchange", read);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("hashchange", read);
    };
  }, []);

  const newest = messages.at(-1)?.id;
  useEffect(() => { end.current?.scrollIntoView({ block: "nearest" }); }, [newest]);

  function show(id: string) {
    setMessages([]);
    setMore(false);
    setError(null);
    setForm("");
    setOpen(id);
    window.history.replaceState(null, "", id ? `#${id}` : window.location.pathname);
  }

  async function run(work: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await work();
    } catch (e) {
      setError(errorText(e, t));
    }
    setBusy(false);
  }

  async function earlier() {
    const id = open;
    const list = await api<Message[]>(`/staff/chat/threads/${id}/messages?before=${messages[0]?.id}`, { login: true });
    if (shown.current !== id) return;
    setMessages((old) => [...list, ...old]);
    setMore(list.length === PAGE);
  }

  function post(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const box = event.currentTarget;
    const body = String(new FormData(box).get("body")).trim();
    if (body) void run(async () => {
      await api(`/staff/chat/threads/${open}/messages`, { login: true, body: { body } });
      box.reset();
      look();
    });
  }

  function start(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    void run(async () => {
      const made = form === "person"
        ? await api<{ id: string }>(`/staff/chat/people/${String(data.get("person"))}`, { login: true, method: "POST" })
        : await api<{ id: string }>("/staff/chat/notices", { login: true, body: { title: data.get("title"), body: data.get("body"), audience: data.get("audience") } });
      show(made.id);
    });
  }

  function newChat() {
    setForm("person");
    if (!people) void run(async () => setPeople(await api<Person[]>("/staff/chat/people", { login: true })));
  }

  const thread = threads?.find((x) => x.id === open);
  return (
    <>
      <ErrorNote text={error} />
      <div className="flex flex-wrap gap-2">
        {open ? <Button onClick={() => show("")}>{t.allChats}</Button> : null}
        <Button kind="primary" onClick={newChat}>{t.newChat}</Button>
        {role === "WORKER" ? null : <Button onClick={() => setForm("notice")}>{t.newNotice}</Button>}
      </div>
      {form ? (
        <Card title={form === "person" ? t.newChat : t.newNotice}>
          <form key={form} className="flex flex-col gap-3" onSubmit={start}>
            {form === "person" ? (
              <Field label={t.chatWith}>
                <select className={wide} name="person" required defaultValue="">
                  <option value="">{people ? t.choose : t.wait}</option>
                  {people?.map((p) => <option key={p.id} value={p.id}>{p.name}{p.ward_no ? ` · ${t.ward} ${p.ward_no}` : ""}</option>)}
                </select>
              </Field>
            ) : (
              <>
                <Field label={t.noticeFor}>
                  <select className={wide} name="audience">
                    <option value="WORKER">{t.forWorkers}</option>
                    {admin ? <><option value="PARSHAD">{t.forParshads}</option><option value="ALL">{t.forAll}</option></> : null}
                  </select>
                </Field>
                <Field label={t.noticeTitle}><input className={wide} name="title" required minLength={3} maxLength={100} /></Field>
                <Field label={t.message}><textarea className={wide} name="body" rows={4} required maxLength={4000} /></Field>
              </>
            )}
            <Button kind="primary" type="submit" loading={busy} loadingLabel={t.wait}>{form === "person" ? t.openChat : t.send}</Button>
            <Button onClick={() => setForm("")}>{t.back}</Button>
          </form>
        </Card>
      ) : open ? (
        <Card title={thread?.title ?? t.messages}>
          <p className="mb-3 text-sm text-ink-2">{t.chatWarning}</p>
          {more ? <Button disabled={busy} onClick={() => run(earlier)}>{t.earlier}</Button> : null}
          <ol aria-live="polite" aria-label={t.messages} className="flex max-h-[60dvh] flex-col gap-2 overflow-y-auto py-3">
            {messages.map((m) => (
              <li key={m.id} className={`max-w-[85%] rounded-xl px-3 py-2 text-sm ${m.mine ? "self-end bg-[var(--progress-bg)]" : "self-start bg-subdued"}`}>
                {m.mine ? null : <strong className="block">{m.sender}</strong>}
                <span className="whitespace-pre-wrap break-words">{m.body}</span>
                <span className="block text-xs text-ink-2">{showTime(m.at, locale)}</span>
              </li>
            ))}
            <div ref={end} />
          </ol>
          {thread && !thread.can_post ? <p className="text-sm text-ink-2">{t.readOnly}</p> : (
            <form className="flex gap-2" onSubmit={post}>
              <textarea aria-label={t.message} className={wide} name="body" rows={2} required maxLength={4000} />
              <Button kind="primary" type="submit" loading={busy} loadingLabel={t.wait}>{t.send}</Button>
            </form>
          )}
        </Card>
      ) : threads === null ? <p>{error ? "" : t.wait}</p> : threads.length === 0 ? <p>{t.noChats}</p> : (
        <ul className="flex flex-col gap-2">
          {threads.map((x) => (
            <li key={x.id}>
              <button type="button" className="flex w-full items-center justify-between gap-3 rounded-xl border border-line bg-card p-4 text-left text-sm" onClick={() => show(x.id)}>
                <span><strong>{x.title}</strong><br /><span className="text-ink-2">{x.kind === "NOTICE" ? `${t.noticeWord} · ` : ""}{showTime(x.last_at, locale)}</span></span>
                {x.unread ? <Badge tone="delayed">{x.unread} {t.unread}</Badge> : null}
              </button>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
