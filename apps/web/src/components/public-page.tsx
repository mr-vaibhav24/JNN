"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { Dropdown, type DropItem } from "@/components/dropdown";
import { Icon } from "@/components/icon";
import { Logo } from "@/components/logo";
import { Badge, type Tone } from "@/components/polaris/ui";
import { setLocale, setTheme, useText, useTheme } from "@/lib/browser";
import type { Messages } from "@/lib/messages";
import { onlyOn, useSwitches } from "@/lib/switches";

type Frame = {
  title: string; help?: string; wide?: boolean;
  /** Shown instead of the title band. It must hold the page's only h1. */
  hero?: ReactNode;
  /** Without the bar at the bottom of a phone, so that nothing stands between a person and a form. */
  quiet?: boolean;
  children: ReactNode;
};

/** The frame of every public page. `wide` is for pages with two columns on a computer. */
export function PublicPage({ title, help, wide = false, hero, quiet = false, children }: Frame) {
  const { t, locale } = useText();
  const theme = useTheme();
  const path = usePathname();
  const switches = useSwitches();
  const other = locale === "en" ? "hi" : "en";
  const width = wide ? "max-w-6xl" : "max-w-2xl";
  const top: DropItem[] = [
    { href: "/complain", text: t.goComplain, icon: "plus" }, { href: "/track", text: t.goTrack, icon: "search" },
    { href: "/services", text: t.servicesTitle, icon: "tools" }, { href: "/wards", text: t.wardsTitle, icon: "map" },
  ];
  const more: DropItem[] = onlyOn<DropItem>([
    { href: "/events", text: t.newsTitle, icon: "news", help: t.moreNewsText }, { href: "/talk-to-neha", text: t.nehaTitle, icon: "mic", help: t.moreNehaText },
    { href: "/call-back", text: t.callTitle, icon: "phone", help: t.moreCallText }, { href: "/help", text: t.helpTitle, icon: "help", help: t.moreHelpText },
    { href: "/about", text: t.aboutTitle, icon: "badge", help: t.moreAboutText },
  ], switches, (x) => x.href);
  const bar = onlyOn([["/", "home", t.home], ["/track", "search", t.barTrack], ["/complain", "plus", t.barReport], ["/talk-to-neha", "mic", t.barNeha], ["/help", "help", t.helpTitle]] as const, switches, (x) => x[0]);
  const columns = [
    [t.footCitizens, onlyOn([["/complain", t.goComplain], ["/track", t.goTrack], ["/talk-to-neha", t.nehaTitle], ["/call-back", t.callTitle], ["/privacy", t.goPrivacy]] as const, switches, (x) => x[0])],
    [t.footCity, [["/services", t.servicesTitle], ["/wards", t.wardsTitle], ["/events", t.newsTitle], ["/help", t.helpTitle], ["/about", t.aboutTitle]]],
    [t.footStaff, [["/worker", t.goWorker], ["/staff", t.goStaff]]],
  ] as const;
  const small = "inline-flex min-h-11 items-center gap-2 rounded-xl border border-line px-3 text-sm hover:border-rose hover:bg-subdued";
  const lookName = theme === "dark" ? t.lightMode : t.darkMode;
  const look = (words: boolean) => (
    <button type="button" className={small} aria-label={lookName} title={lookName} onClick={() => setTheme(theme === "dark" ? "light" : "dark")}><Icon name={theme === "dark" ? "sun" : "moon"} size={18} />{words ? lookName : null}</button>
  );
  return (
    <div lang={locale} className="flex min-h-dvh flex-col">
      <a href="#page" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-card focus:p-3">{t.skip}</a>
      <p className="no-print bg-[var(--progress-bg)] px-4 py-1.5 text-center text-xs text-[var(--progress)] sm:text-sm">{t.notice}</p>
      <header className="no-print sticky top-0 z-30 border-b border-line bg-card/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center gap-2 px-4 py-2">
          <Link href="/" aria-label={`${t.title}, ${t.home}`} className="mr-auto flex min-h-11 min-w-0 items-center gap-2.5">
            <Logo />
            <span className="truncate font-display text-xl leading-tight text-brand">{t.title}</span>
          </Link>
          <nav aria-label={t.menu} className="hidden items-center gap-1 text-sm lg:flex">
            {top.slice(1).map((x) => (
              <Link key={x.href} href={x.href} aria-current={path === x.href ? "page" : undefined} className="flex min-h-11 items-center rounded-xl px-3 hover:bg-subdued aria-[current=page]:bg-wall aria-[current=page]:font-semibold aria-[current=page]:text-brand">{x.text}</Link>
            ))}
          </nav>
          <div className="hidden lg:block">
            <Dropdown name={t.more} items={more} buttonClass="group flex min-h-11 items-center gap-1 rounded-xl px-3 text-sm hover:bg-subdued aria-expanded:bg-wall"
              button={<>{t.more}<span className="transition-[rotate] duration-200 group-aria-expanded:rotate-180"><Icon name="down" size={16} /></span></>} />
          </div>
          <button type="button" lang={other} className={`${small} phone-font`} onClick={() => setLocale(other)}><Icon name="language" size={18} />{t.language}</button>
          <span className="hidden sm:block">{look(false)}</span>
          <Link href="/complain" className="hidden min-h-11 items-center gap-2 rounded-xl bg-brand px-4 text-sm font-medium text-on-brand shadow-soft hover:bg-[var(--brand-2)] hover:shadow-lift lg:flex"><Icon name="plus" size={18} />{t.goComplain}</Link>
          <div className="lg:hidden">
            <Dropdown name={t.openMenu} list={t.menu} items={[...top, ...more]} button={<Icon name="menu" />} buttonClass="grid size-11 place-items-center rounded-xl border border-line hover:border-rose hover:bg-subdued aria-expanded:bg-wall"><span className="sm:hidden">{look(true)}</span></Dropdown>
          </div>
        </div>
      </header>
      {hero ?? (
        <div>
          <div className="jaali bg-wall text-brand">
            <div className={`mx-auto px-4 py-8 sm:py-10 ${width}`}>
              <h1 className="font-display text-3xl leading-tight text-balance sm:text-4xl">{title}</h1>
              {help ? <p className="mt-2 max-w-2xl text-ink-2">{help}</p> : null}
            </div>
          </div>
          <div aria-hidden="true" className="arches" />
        </div>
      )}
      <main id="page" className={`mx-auto flex w-full flex-1 flex-col gap-5 px-4 py-6 sm:py-8 ${width}`}>{children}</main>
      <footer className={`dusk jaali mt-10 ${quiet ? "" : "pb-20 lg:pb-0"}`}>
        <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 text-sm sm:grid-cols-2 lg:grid-cols-[2fr_1fr_1fr_1fr]">
          <div className="flex flex-col gap-3">
            <span className="flex items-center gap-3"><Logo size={44} /><span className="font-display text-2xl">{t.title}</span></span>
            <p className="max-w-xs text-[#f3d3c6]">{t.footText}</p>
            <p className="flex items-center gap-2 text-[#f9cf74]"><Icon name="warning" size={18} />{t.nehaEmergency}</p>
          </div>
          {columns.map(([name, links]) => (
            <nav key={name} aria-label={name} className="flex flex-col">
              <p className="pb-1 font-semibold text-[#f9cf74]">{name}</p>
              {links.map(([href, text]) => <Link key={href} href={href} className="py-2 text-[#f3d3c6] hover:text-white hover:underline">{text}</Link>)}
            </nav>
          ))}
        </div>
      </footer>
      {quiet ? null : (
        <nav aria-label={t.quickLinks} className="no-print fixed inset-x-0 bottom-0 z-30 border-t border-line bg-card/95 pb-[env(safe-area-inset-bottom)] backdrop-blur-md lg:hidden">
          <ul className={`mx-auto grid max-w-xl ${bar.length === 5 ? "grid-cols-5" : "grid-cols-4"}`}>
            {bar.map(([href, icon, text]) => (
              <li key={href}>
                <Link href={href} aria-current={path === href ? "page" : undefined} className="group flex min-h-16 flex-col items-center justify-center gap-0.5 text-xs text-ink-2 aria-[current=page]:font-semibold aria-[current=page]:text-brand">
                  {href === "/complain" ? <span className="grid h-7 place-items-center"><span className="-mt-6 grid size-13 place-items-center rounded-full bg-brand text-on-brand shadow-lift ring-4 ring-[var(--card)]"><Icon name={icon} size={24} /></span></span>
                    : <span className="grid h-7 w-12 place-items-center rounded-full group-aria-[current=page]:bg-wall"><Icon name={icon} /></span>}
                  {text}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      )}
    </div>
  );
}

export function ErrorNote({ text }: { text: string | null }) {
  return (
    <div role="alert" aria-live="assertive" className="empty:absolute">
      {text ? <p className="flex items-start gap-2 rounded-xl bg-[var(--delayed-bg)] px-4 py-3 text-sm text-[var(--delayed)]"><Icon name="warning" size={18} />{text}</p> : null}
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
