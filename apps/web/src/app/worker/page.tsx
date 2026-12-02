"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Badge, Button, Card } from "@/components/polaris/ui";
import { ErrorNote, PublicPage, showTime, StatusBadge } from "@/components/public-page";
import { api, ApiError, errorText, logout } from "@/lib/api";
import { getPlace, shrinkPhoto, useText } from "@/lib/browser";

type Task = {
  id: string; ticket_code: string; status: string; category_en: string; category_hi: string; description: string;
  colony: string | null; address: string; landmark: string | null; lat: number | null; lon: number | null;
  escalate_at: string | null; escalation_level: number; has_after_photo: boolean;
};
type Me = { role: string; full_name: string };

export default function WorkerPage() {
  const { t, locale } = useText();
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [busy, setBusy] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const person = await api<Me>("/auth/me", { login: true });
      const list = person.role === "WORKER" ? await api<Task[]>("/staff/tickets", { login: true }) : [];
      setMe(person);
      setTasks(list);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) router.replace("/login");
      else setError(errorText(e, t));
    }
  }, [router, t]);

  useEffect(() => {
    // Waits one step, so the page is drawn before loading starts.
    const timer = setTimeout(() => void load(), 0);
    return () => clearTimeout(timer);
  }, [load]);

  async function act(task: Task, work: () => Promise<void>) {
    setBusy(task.id);
    setError(null);
    setNote("");
    try {
      await work();
    } catch (e) {
      setError(e instanceof ApiError ? errorText(e, t) : e instanceof Error ? e.message : t.error_server);
    }
    await load();
    setBusy("");
  }

  const step = (task: Task, name: "start" | "finish") =>
    act(task, () => api(`/staff/tickets/${task.id}/${name}`, { login: true, method: "POST" }));

  const addPhoto = (task: Task, kind: "BEFORE" | "AFTER", file: File) =>
    act(task, async () => {
      const place = await getPlace().catch(() => { throw new Error(t.locationNeeded); });
      const small = await shrinkPhoto(file).catch(() => { throw new Error(t.error_photo); });
      const form = new FormData();
      form.set("kind", kind);
      form.set("lat", String(place.lat));
      form.set("lon", String(place.lon));
      form.set("photo", small, "photo.jpg");
      await api(`/staff/tickets/${task.id}/photos`, { login: true, form });
      setNote(kind === "AFTER" ? t.afterReady : t.beforeSaved);
    });

  const openChat = (task: Task) =>
    act(task, async () => {
      const chat = await api<{ id: string }>(`/staff/chat/tickets/${task.id}`, { login: true, method: "POST" });
      router.push(`/worker/messages#${chat.id}`);
    });

  const photoButton = (task: Task, kind: "BEFORE" | "AFTER") => (
    <label className="flex min-h-11 cursor-pointer items-center justify-center rounded-lg border border-line px-4 text-sm font-medium focus-within:outline-2">
      {kind === "AFTER" ? t.addAfter : t.addBefore}
      <input
        type="file" accept="image/*" capture="environment" className="sr-only" disabled={busy !== ""}
        onChange={(e) => {
          const file = e.target.files?.[0];
          e.target.value = "";
          if (file) void addPhoto(task, kind, file);
        }}
      />
    </label>
  );

  return (
    <PublicPage title={t.tasks}>
      {me ? (
        <div className="flex items-center justify-between">
          <span>{me.full_name}</span>
          <Button onClick={async () => { await logout().catch(() => undefined); router.replace("/login"); }}>{t.logout}</Button>
        </div>
      ) : <p>{error ? "" : t.wait}</p>}
      {me?.role === "WORKER" ? <Link className="py-2 underline" href="/worker/messages">{t.messages}</Link> : null}
      <ErrorNote text={error} />
      <p aria-live="polite" className="text-sm text-[var(--closed)]">{note}</p>
      {me && me.role !== "WORKER" ? <p>{t.notWorker}</p> : null}
      {me?.role === "WORKER" && tasks.length === 0 ? <p>{t.noTasks}</p> : null}
      {tasks.map((task) => (
        <Card key={task.id} title={`${task.ticket_code} · ${locale === "hi" ? task.category_hi : task.category_en}`}>
          <div className="flex flex-col gap-3 text-sm">
            <p className="flex gap-2">
              <StatusBadge status={task.status} />
              {task.escalation_level > 0 && ["TODO", "IN_PROGRESS", "REOPENED"].includes(task.status) ? <Badge tone="delayed">{t.late}</Badge> : null}
            </p>
            <p>{task.description}</p>
            <p>{[task.address, task.colony, task.landmark].filter(Boolean).join(", ")}</p>
            {task.escalate_at ? <p className="text-ink-2">{t.deadline}: {showTime(task.escalate_at, locale)}</p> : null}
            {task.lat !== null && task.lon !== null ? (
              <a className="underline" href={`geo:${task.lat},${task.lon}?q=${task.lat},${task.lon}`}>{t.map}</a>
            ) : null}
            <Button disabled={busy !== ""} onClick={() => openChat(task)}>{t.chatAbout}</Button>
            {["TODO", "REOPENED"].includes(task.status) ? (
              <Button kind="primary" loading={busy === task.id} loadingLabel={t.wait} onClick={() => step(task, "start")}>{t.start}</Button>
            ) : null}
            {task.status === "IN_PROGRESS" ? (
              <>
                {photoButton(task, "BEFORE")}
                {photoButton(task, "AFTER")}
                {task.has_after_photo ? <p className="text-[var(--closed)]">{t.afterReady}</p> : null}
                <Button kind="primary" loading={busy === task.id} loadingLabel={t.wait} disabled={!task.has_after_photo} onClick={() => step(task, "finish")}>
                  {t.finish}
                </Button>
              </>
            ) : null}
          </div>
        </Card>
      ))}
    </PublicPage>
  );
}
