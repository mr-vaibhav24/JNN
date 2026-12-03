"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { Icon } from "@/components/icon";
import { Badge, type Tone } from "@/components/polaris/ui";
import { setLocale, useText } from "@/lib/browser";
import type { Messages } from "@/lib/messages";

/** The frame of every public page. `wide` is for pages with two columns on a computer. */
export function PublicPage({ title, help, wide = false, children }: { title: string; help?: string; wide?: boolean; children: ReactNode }) {
  const { t, locale } = useText();
  const path = usePathname();
  const other = locale === "en" ? "hi" : "en";
  const width = wide ? "max-w-5xl" : "max-w-xl";
  const top = [["/complain", t.goComplain], ["/track", t.goTrack], ["/services", t.servicesTitle], ["/wards", t.wardsTitle], ["/events", t.newsTitle], ["/help", t.helpTitle]] as const;
  const columns = [
    [t.footCitizens, [["/complain", t.goComplain], ["/track", t.goTrack], ["/talk-to-neha", t.nehaTitle], ["/call-back", t.callTitle], ["/privacy", t.goPrivacy]]],
    [t.footCity, [["/services", t.servicesTitle], ["/wards", t.wardsTitle], ["/events", t.newsTitle], ["/help", t.helpTitle], ["/about", t.aboutTitle]]],
    [t.footStaff, [["/worker", t.goWorker], ["/staff", t.goStaff]]],
  ] as const;
  return (
    <div lang={locale} className="flex min-h-dvh flex-col">
      <a href="#page" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-card focus:p-3">{t.skip}</a>
      <p className="bg-[var(--progress-bg)] px-4 py-2 text-center text-sm text-[var(--progress)]">{t.notice}</p>
      <header className="sticky top-0 z-20 border-b border-line bg-card">
        <div className="mx-auto flex max-w-5xl items-center gap-2 px-4 py-2">
          <Link href="/" aria-label={t.home} className="flex min-h-11 items-center gap-2 font-semibold">
            <span aria-hidden="true" className="grid size-8 place-items-center rounded-lg bg-[var(--brand-jaipur)] text-sm text-white">J</span>
            <span>{t.title}</span>
          </Link>
          <button type="button" lang={other} className="ml-auto min-h-11 rounded-lg border border-line px-3 text-sm hover:bg-subdued" onClick={() => setLocale(other)}>
            {t.language}
          </button>
          <details className="menu relative lg:hidden">
            <summary aria-label={t.openMenu} className="grid size-11 cursor-pointer place-items-center rounded-lg border border-line hover:bg-subdued"><Icon name="menu" /></summary>
            <nav aria-label={t.menu} className="absolute right-0 z-30 mt-2 flex w-64 flex-col rounded-xl border border-line bg-card p-2 text-sm shadow-lg">
              {top.map(([href, text]) => <Link key={href} href={href} aria-current={path === href ? "page" : undefined} className="rounded-lg px-3 py-3 hover:bg-subdued aria-[current=page]:font-semibold">{text}</Link>)}
            </nav>
          </details>
        </div>
        <nav aria-label={t.menu} className="mx-auto hidden max-w-5xl gap-1 px-2 text-sm lg:flex">
          {top.map(([href, text]) => (
            <Link key={href} href={href} aria-current={path === href ? "page" : undefined} className="border-b-2 border-transparent px-3 py-2.5 hover:border-line aria-[current=page]:border-[var(--brand-jaipur)] aria-[current=page]:font-semibold">{text}</Link>
          ))}
        </nav>
      </header>
      <main id="page" className={`mx-auto flex w-full flex-1 flex-col gap-4 px-4 py-6 ${width}`}>
        <h1 className="text-2xl font-semibold text-[var(--brand-jaipur)]">{title}</h1>
        {help ? <p className="-mt-2 max-w-2xl text-ink-2">{help}</p> : null}
        {children}
      </main>
      <footer className="mt-6 border-t border-line bg-card">
        <div className="mx-auto grid max-w-5xl gap-6 px-4 py-6 text-sm sm:grid-cols-3">
          {columns.map(([name, links]) => (
            <nav key={name} aria-label={name} className="flex flex-col">
              <p className="pb-1 font-semibold">{name}</p>
              {links.map(([href, text]) => <Link key={href} href={href} className="py-2 text-ink-2 hover:underline">{text}</Link>)}
            </nav>
          ))}
        </div>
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

/** A date without a time, such as 2026-12-01. */
export function showDay(value: string, locale: "en" | "hi"): string {
  return new Date(`${value}T00:00:00Z`).toLocaleDateString(locale === "hi" ? "hi-IN" : "en-IN", { timeZone: "UTC", dateStyle: "long" });
}
