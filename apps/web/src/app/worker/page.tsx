"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Icon } from "@/components/icon";
import { ArchIcon, Badge, Button, Empty, Loading, Segment } from "@/components/polaris/ui";
import { ErrorNote, showTime, StatusBadge } from "@/components/public-page";
import { api, ApiError, errorText } from "@/lib/api";
import { hoursLeft, isOpen, workerTab, type WorkerTab } from "@/lib/board";
import { getPlace, shrinkPhoto, useText } from "@/lib/browser";
import { kindIcon } from "@/lib/kinds";
import { mapLink } from "@/lib/mobile";

type Task = {
  id: string; ticket_code: string; status: string; category_en: string; category_hi: string; description: string;
  colony: string | null; address: string; landmark: string | null; lat: number | null; lon: number | null;
  escalate_at: string | null; escalation_level: number; has_after_photo: boolean;
};

export default function WorkerPage() {
  const { t, locale } = useText();
  const router = useRouter();
  const [data, setData] = useState<{ tasks: Task[]; at: number } | null>(null);
  const [tab, setTab] = useState<WorkerTab>("todo");
  const [busy, setBusy] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const tasks = await api<Task[]>("/staff/tickets", { login: true });
      setData({ tasks, at: Date.now() });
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
    <label className="flex min-h-20 flex-1 cursor-pointer flex-col items-center justify-center gap-1 rounded-2xl border-2 border-dashed border-[var(--line-strong)] bg-subdued px-2 text-center text-sm font-medium hover:border-rose hover:bg-wall focus-within:outline-2">
      <span className="text-rose"><Icon name="camera" size={24} /></span>{kind === "AFTER" ? t.addAfter : t.addBefore}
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

  function due(task: Task) {
    if (!task.escalate_at || !isOpen(task.status)) return null;
    const hours = hoursLeft(task.escalate_at, data?.at ?? 0);
    return <Badge tone={hours < 0 ? "delayed" : hours < 6 ? "progress" : "neutral"}>{Math.abs(hours)} {hours < 0 ? t.overHours : t.leftHours}</Badge>;
  }

  const tasks = data?.tasks ?? [];
  const shown = tasks.filter((x) => workerTab(x.status) === tab);
  const tabs = [["todo", t.tabTodo], ["wait", t.tabWait], ["done", t.tabDone]] as const;
  return (
    <>
      <h1 className="font-display text-3xl text-brand">{t.tasks}</h1>
      <ErrorNote text={error} />
      <p aria-live="polite" className="flex items-center gap-3 rounded-xl bg-[var(--closed-bg)] px-4 py-3 text-sm text-[var(--closed)] empty:absolute empty:p-0">{note}</p>
      {!data ? (error ? null : <Loading text={t.wait} />) : tasks.length === 0 ? <Empty icon="check" text={t.noTasks} /> : (
        <>
          <Segment label={t.view} value={tab} onChange={setTab} className="w-full" options={tabs.map(([key, name]) => [key, `${name} · ${tasks.filter((x) => workerTab(x.status) === key).length}`])} />
          {shown.length === 0 ? <Empty icon="check" text={t.noTasksTab} /> : null}
        </>
      )}
      {shown.map((task) => (
        <section key={task.id} className="rise overflow-hidden rounded-3xl border border-line bg-card shadow-soft">
          <div className="jaali flex items-center gap-4 bg-wall px-5 py-4">
            <ArchIcon icon={kindIcon(task.category_en)} size={52} />
            <h2 className="min-w-0"><span className="block text-lg leading-tight font-semibold text-brand">{locale === "hi" ? task.category_hi : task.category_en}</span><span className="font-mono text-sm font-normal text-ink-2">{task.ticket_code}</span></h2>
          </div>
          <div className="flex flex-col gap-4 p-5 text-sm">
            <p className="flex flex-wrap gap-2">
              <StatusBadge status={task.status} />
              {due(task)}
              {task.escalation_level > 0 && isOpen(task.status) ? <Badge tone="delayed">{t.late}</Badge> : null}
            </p>
            <p className="text-base">{task.description}</p>
            <p className="flex items-start gap-3"><span className="text-rose"><Icon name="pin" /></span>{[task.address, task.colony, task.landmark].filter(Boolean).join(", ")}</p>
            {task.escalate_at && isOpen(task.status) ? <p className="flex items-center gap-3 text-ink-2"><span className="text-rose"><Icon name="clock" /></span>{t.deadline}: {showTime(task.escalate_at, locale)}</p> : null}
            {tab === "done" ? null : (
              <div className="flex gap-2">
                {task.lat !== null && task.lon !== null ? (
                  <a className="flex min-h-13 flex-1 items-center justify-center gap-2 rounded-xl border border-line px-3 font-medium hover:border-rose hover:bg-subdued" href={mapLink(task.lat, task.lon, navigator.userAgent)}><Icon name="map" />{t.map}</a>
                ) : null}
                <Button aria-label={t.chatAbout} className="!min-h-13 flex-1" disabled={busy !== ""} onClick={() => openChat(task)}><span className="flex items-center justify-center gap-2 text-left"><Icon name="chat" />{t.message}</span></Button>
              </div>
            )}
            {["TODO", "REOPENED"].includes(task.status) ? (
              <Button kind="primary" className="!min-h-14 text-base" loading={busy === task.id} loadingLabel={t.wait} onClick={() => step(task, "start")}>{t.start}</Button>
            ) : null}
            {task.status === "IN_PROGRESS" ? (
              <>
                <div className="flex gap-3">{photoButton(task, "BEFORE")}{photoButton(task, "AFTER")}</div>
                {task.has_after_photo ? <p className="flex items-center gap-2 text-[var(--closed)]"><Icon name="check" size={18} />{t.afterReady}</p> : null}
                <Button kind="primary" className="!min-h-14 text-base" loading={busy === task.id} loadingLabel={t.wait} disabled={!task.has_after_photo} onClick={() => step(task, "finish")}>
                  {t.finish}
                </Button>
              </>
            ) : null}
          </div>
        </section>
      ))}
    </>
  );
}
