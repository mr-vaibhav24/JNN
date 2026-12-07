"use client";

import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { Icon, type IconName } from "@/components/icon";
import { ArchIcon, Badge, Button, Card, Empty, Field, FormEnd, Loading, control } from "@/components/polaris/ui";
import { ErrorNote, showTime } from "@/components/public-page";
import { VoicePlayer, VoiceRecorder } from "@/components/voice-note";
import { api, errorText, liveToken } from "@/lib/api";
import { useText } from "@/lib/browser";

type Thread = { id: string; kind: string; title: string; can_post: boolean; last_at: string; last_id: number; unread: number };
type Message = { id: number; sender: string; mine: boolean; body: string; at: string; voice_seconds?: number | null };
type Person = { id: string; name: string; role: string; ward_no: number | null };
const wide = `${control} w-full`;
const icons: Record<string, IconName> = { DIRECT: "user", TICKET: "form", NOTICE: "bell" };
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
  const end = useRef<HTMLLIElement>(null);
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

  function sendVoice(sound: Blob, seconds: number) {
    const form = new FormData();
    form.append("seconds", String(seconds));
    form.append("voice", sound, sound.type.includes("mp4") ? "note.m4a" : sound.type.includes("ogg") ? "note.ogg" : "note.webm");
    void run(async () => {
      await api(`/staff/chat/threads/${open}/voice`, { login: true, form });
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
  const beside = Boolean(form || open); // on a phone the list makes room for it
  const named = (icon: IconName, text: string) => <span className="flex items-center justify-center gap-2 whitespace-nowrap"><Icon name={icon} size={18} />{text}</span>;
  return (
    <div className="@container flex flex-col gap-4">
      <ErrorNote text={error} />
      <div className="grid gap-4 @3xl:grid-cols-[20rem_minmax(0,1fr)] @3xl:items-start">
        <section aria-label={t.allChats} className={`${beside ? "hidden @3xl:flex" : "flex"} min-w-0 flex-col gap-3`}>
          <div className="flex flex-wrap gap-2">
            <Button kind="primary" className="flex-1" onClick={newChat}>{named("plus", t.newChat)}</Button>
            {role === "WORKER" ? null : <Button className="flex-1" onClick={() => setForm("notice")}>{named("bell", t.newNotice)}</Button>}
          </div>
          {threads === null ? (error ? null : <Loading rows text={t.wait} />) : threads.length === 0 ? <Empty icon="chat" text={t.noChats} /> : (
            <ul className="flex flex-col gap-2 @3xl:-mr-2 @3xl:max-h-[70dvh] @3xl:overflow-y-auto @3xl:pr-2">
              {threads.map((x) => (
                <li key={x.id}>
                  <button type="button" aria-current={x.id === open || undefined} className="flex min-h-18 w-full items-center gap-3 rounded-2xl border border-line bg-card p-3 text-left text-sm hover:border-rose hover:bg-subdued aria-[current=true]:border-brand aria-[current=true]:bg-subdued" onClick={() => show(x.id)}>
                    <ArchIcon icon={icons[x.kind] ?? "chat"} size={44} />
                    <span className="min-w-0 flex-1"><strong className="block truncate font-semibold">{x.title}</strong><span className="text-ink-2">{x.kind === "NOTICE" ? `${t.noticeWord} · ` : ""}{showTime(x.last_at, locale)}</span></span>
                    {x.unread ? <Badge tone="delayed">{x.unread} {t.unread}</Badge> : null}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
        {form ? (
          <Card icon={form === "person" ? "chat" : "bell"} title={form === "person" ? t.newChat : t.newNotice}>
            <form key={form} className="flex flex-col gap-4" onSubmit={start}>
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
                  <Field label={t.message}><textarea className={`${wide} py-2.5`} name="body" rows={4} required maxLength={4000} /></Field>
                </>
              )}
              <FormEnd>
                <Button kind="primary" type="submit" loading={busy} loadingLabel={t.wait}>{form === "person" ? t.openChat : t.send}</Button>
                <Button onClick={() => setForm("")}>{t.back}</Button>
              </FormEnd>
            </form>
          </Card>
        ) : open ? (
          <section aria-label={thread?.title ?? t.messages} className="flex min-w-0 flex-col overflow-hidden rounded-2xl border border-line bg-card shadow-soft">
            <div className="flex items-center gap-3 border-b border-line bg-wall px-4 py-3">
              <button type="button" aria-label={t.allChats} className="grid size-11 shrink-0 place-items-center rounded-xl bg-card text-brand @3xl:hidden" onClick={() => show("")}><span className="rotate-180"><Icon name="arrow" /></span></button>
              <ArchIcon icon={icons[thread?.kind ?? ""] ?? "chat"} size={40} />
              <h2 className="min-w-0 flex-1 truncate text-base font-semibold text-brand">{thread?.title ?? t.messages}</h2>
            </div>
            <p className="flex items-start gap-2 border-b border-line bg-subdued px-4 py-2.5 text-xs text-ink-2"><span className="text-rose"><Icon name="lock" size={16} /></span>{t.chatWarning}</p>
            <ol aria-live="polite" aria-label={t.messages} className="flex h-[40dvh] min-h-56 flex-col gap-2 overflow-y-auto p-4 @3xl:h-[52dvh] [&>:first-child]:mt-auto">
              {more ? <li className="self-center"><Button disabled={busy} onClick={() => run(earlier)}>{t.earlier}</Button></li> : null}
              {messages.map((m) => (
                <li key={m.id} className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-sm ${m.mine ? "self-end rounded-br-md bg-brand text-on-brand" : "self-start rounded-bl-md bg-[var(--neutral-bg)]"}`}>
                  {m.mine ? null : <strong className="mb-0.5 block text-xs text-brand">{m.sender}</strong>}
                  {m.voice_seconds ? <VoicePlayer id={m.id} seconds={m.voice_seconds} /> : <span className="whitespace-pre-wrap break-words">{m.body}</span>}
                  <span className={`mt-1 block text-xs ${m.mine ? "text-right opacity-80" : "text-ink-2"}`}>{showTime(m.at, locale)}</span>
                </li>
              ))}
              <li ref={end} aria-hidden="true" />
            </ol>
            {thread && !thread.can_post ? <p className="border-t border-line p-4 text-sm text-ink-2">{t.readOnly}</p> : (
              <div className="flex flex-col gap-2 border-t border-line p-3">
                <form className="flex items-end gap-2" onSubmit={post}>
                  <textarea aria-label={t.message} placeholder={t.message} className={`${wide} py-2.5`} name="body" rows={2} required maxLength={4000} />
                  <Button kind="primary" type="submit" loading={busy} loadingLabel={t.wait}>{named("send", t.send)}</Button>
                </form>
                <div className="flex justify-end"><VoiceRecorder key={open} busy={busy} onSend={sendVoice} onProblem={setError} /></div>
              </div>
            )}
          </section>
        ) : <div className="hidden @3xl:block"><Empty icon="chat" text={t.pickChat} /></div>}
      </div>
    </div>
  );
}
