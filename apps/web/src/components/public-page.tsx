"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { Badge, type Tone } from "@/components/polaris/ui";
import { setLocale, useText } from "@/lib/browser";
import type { Messages } from "@/lib/messages";

/** The frame of every public page. `wide` is for pages with two columns on a computer. */
export function PublicPage({ title, wide = false, children }: { title: string; wide?: boolean; children: ReactNode }) {
  const { t, locale } = useText();
  const other = locale === "en" ? "hi" : "en";
  const width = wide ? "max-w-5xl" : "max-w-xl";
  const top = [["/complain", t.goComplain], ["/track", t.goTrack], ["/talk-to-neha", t.nehaTitle]] as const;
  const bottom = [["/call-back", t.callTitle], ["/privacy", t.goPrivacy], ["/worker", t.goWorker], ["/staff", t.goStaff]] as const;
  return (
    <div lang={locale} className="flex min-h-dvh flex-col">
      <a href="#page" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-card focus:p-3">{t.skip}</a>
      <p className="bg-[var(--progress-bg)] px-4 py-2 text-center text-sm text-[var(--progress)]">{t.notice}</p>
      <header className="border-b border-line bg-card">
        <div className={`mx-auto flex items-center gap-4 px-4 py-2 ${width}`}>
          <Link href="/" aria-label={t.home} className="flex min-h-11 items-center gap-2 font-semibold">
            <span aria-hidden="true" className="grid size-8 place-items-center rounded-lg bg-[var(--brand-jaipur)] text-sm text-white">J</span>
            <span>{t.title}</span>
          </Link>
          {wide ? (
            <nav className="hidden gap-1 text-sm md:flex">
              {top.map(([href, text]) => <Link key={href} href={href} className="rounded-lg px-3 py-3 hover:bg-subdued">{text}</Link>)}
            </nav>
          ) : null}
          <button type="button" lang={other} className="ml-auto min-h-11 rounded-lg border border-line px-3 text-sm hover:bg-subdued" onClick={() => setLocale(other)}>
            {t.language}
          </button>
        </div>
      </header>
      <main id="page" className={`mx-auto flex w-full flex-1 flex-col gap-4 px-4 py-6 ${width}`}>
        <h1 className="text-2xl font-semibold text-[var(--brand-jaipur)]">{title}</h1>
        {children}
      </main>
      <footer className="border-t border-line bg-card">
        <nav className={`mx-auto flex flex-wrap gap-x-5 px-4 py-2 text-sm text-ink-2 ${width}`}>
          {bottom.map(([href, text]) => <Link key={href} href={href} className="py-3 hover:underline">{text}</Link>)}
        </nav>
      </footer>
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
