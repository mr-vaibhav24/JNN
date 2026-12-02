"use client";

import type { ReactNode } from "react";
import { Badge, type Tone } from "@/components/polaris/ui";
import { setLocale, useText } from "@/lib/browser";
import type { Messages } from "@/lib/messages";

export function PublicPage({ title, children }: { title: string; children: ReactNode }) {
  const { t, locale } = useText();
  const other = locale === "en" ? "hi" : "en";
  return (
    <div lang={locale} className="mx-auto flex min-h-dvh max-w-xl flex-col gap-4 px-4 py-5">
      <p className="rounded-lg bg-[var(--progress-bg)] px-3 py-2 text-sm text-[var(--progress)]">{t.notice}</p>
      <header className="flex items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold text-[var(--brand-jaipur)]">{title}</h1>
        <button type="button" lang={other} className="min-h-10 px-2 text-sm underline" onClick={() => setLocale(other)}>
          {t.language}
        </button>
      </header>
      <main className="flex flex-col gap-4">{children}</main>
    </div>
  );
}

export function ErrorNote({ text }: { text: string | null }) {
  return (
    <div role="alert" aria-live="assertive">
      {text ? <p className="rounded-lg bg-[var(--delayed-bg)] px-3 py-2 text-sm text-[var(--delayed)]">{text}</p> : null}
    </div>
  );
}

const tones: Record<string, Tone> = {
  TODO: "todo", IN_PROGRESS: "progress", PENDING_APPROVAL: "approval", REOPENED: "delayed",
  CLOSED: "closed", AUTO_CLOSED: "closed", DUPLICATE: "neutral",
};

export function label(t: Messages, kind: "status" | "event" | "photo", value: string): string {
  return (t as Record<string, string>)[`${kind}_${value}`] ?? value;
}

export function StatusBadge({ status }: { status: string }) {
  const { t } = useText();
  return <Badge tone={tones[status] ?? "neutral"}>{label(t, "status", status)}</Badge>;
}

export function showTime(value: string, locale: "en" | "hi"): string {
  return new Date(value).toLocaleString(locale === "hi" ? "hi-IN" : "en-IN", {
    timeZone: "Asia/Kolkata", dateStyle: "medium", timeStyle: "short",
  });
}
