"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { Icon } from "@/components/icon";
import { Logo } from "@/components/logo";
import { Loading } from "@/components/polaris/ui";
import { ErrorNote } from "@/components/public-page";
import { api, ApiError, errorText, logout } from "@/lib/api";
import { useText } from "@/lib/browser";

type Me = { role: string; full_name: string; ward_no: number | null };
type Worker = { me: Me; leave: () => Promise<void> };
const WorkerContext = createContext<Worker | null>(null);

export function useWorker(): Worker {
  const worker = useContext(WorkerContext);
  if (!worker) throw new Error("useWorker needs WorkerFrame");
  return worker;
}

/** Made for a phone: the name at the top, big buttons at the bottom. */
export function WorkerFrame({ children }: { children: ReactNode }) {
  const { t, locale } = useText();
  const router = useRouter();
  const path = usePathname();
  const [me, setMe] = useState<Me | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api<Me>("/auth/me", { login: true }).then(
      (person) => { if (active) setMe(person); },
      (e: unknown) => {
        if (!active) return;
        if (e instanceof ApiError && e.status === 401) router.replace("/login");
        else setError(errorText(e, t));
      });
    return () => { active = false; };
  }, [router, t]);

  const leave = useCallback(async () => {
    await logout().catch(() => undefined);
    router.replace("/login");
  }, [router]);

  const tabs = [["/worker", "list", t.tasksShort], ["/worker/messages", "chat", t.messages], ["/worker/me", "user", t.account]] as const;
  return (
    <div lang={locale} className="flex min-h-dvh flex-col">
      <p className="bg-[var(--progress-bg)] px-4 py-1.5 text-center text-xs text-[var(--progress)] sm:text-sm">{t.notice}</p>
      <header className="dusk sticky top-0 z-20">
        <div className="mx-auto flex max-w-xl items-center gap-3 px-4 py-2">
          <Logo />
          <span className="min-w-0 flex-1 truncate font-medium">{me ? <>{me.full_name}{me.ward_no ? <span className="block text-xs font-normal text-[var(--sidebar-ink-2)]">{t.ward} {me.ward_no}</span> : null}</> : t.title}</span>
          <button type="button" aria-label={t.logout} className="grid size-11 place-items-center rounded-xl hover:bg-[var(--sidebar-hover)]" onClick={() => void leave()}><Icon name="out" /></button>
        </div>
      </header>
      <main id="page" className="mx-auto flex w-full max-w-xl flex-1 flex-col gap-4 px-4 pt-5 pb-28">
        <ErrorNote text={error} />
        {!me ? (error ? null : <Loading text={t.wait} />) : me.role === "WORKER" ? <WorkerContext.Provider value={{ me, leave }}>{children}</WorkerContext.Provider> : (
          <><p>{t.notWorker}</p><Link className="underline" href="/staff/overview">{t.goStaff}</Link></>
        )}
      </main>
      <nav aria-label={t.menu} className="fixed inset-x-0 bottom-0 z-20 border-t border-line bg-card/95 pb-[env(safe-area-inset-bottom)] backdrop-blur-md">
        <ul className="mx-auto grid max-w-xl grid-cols-3">
          {tabs.map(([href, icon, text]) => (
            <li key={href}>
              <Link href={href} aria-current={path === href ? "page" : undefined} className="group flex min-h-16 flex-col items-center justify-center gap-1 text-xs text-ink-2 aria-[current=page]:font-semibold aria-[current=page]:text-brand"><span className="grid h-8 w-16 place-items-center rounded-full group-aria-[current=page]:bg-wall"><Icon name={icon} size={24} /></span>{text}</Link>
            </li>
          ))}
        </ul>
      </nav>
    </div>
  );
}
