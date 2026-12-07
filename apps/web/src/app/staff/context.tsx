"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { ToastProvider } from "@/components/polaris/toast";
import { Icon } from "@/components/icon";
import { Logo } from "@/components/logo";
import { ArchIcon, Button, control, Loading } from "@/components/polaris/ui";
import { ErrorNote } from "@/components/public-page";
import { api, ApiError, errorText, logout } from "@/lib/api";
import { setLocale, setTheme, useText, useTheme } from "@/lib/browser";
import { staffMenu } from "@/lib/menu";

export type Me = { role: string; full_name: string; ward_no: number | null };
export type Ward = { id: number; ward_no: number; name: string };
export type Category = { id: number; parent_id: number | null; name_en: string; name_hi: string };
type Staff = { me: Me; admin: boolean; wards: Ward[]; categories: Category[]; ward: number | null; query: string; openWard: (id: number | null) => Promise<void>; leave: () => Promise<void> };

/** These pages are the same for every ward, so they need no ward list. */
const SAME_FOR_ALL = ["/staff/account", "/staff/activity", "/staff/keeping", "/staff/limits", "/staff/messages"];

const StaffContext = createContext<Staff | null>(null);

export function useStaff(): Staff {
  const staff = useContext(StaffContext);
  if (!staff) throw new Error("useStaff needs StaffArea");
  return staff;
}

type Loaded = { me: Me; wards: Ward[]; categories: Category[] };

/** Checks the login, shows the menu, and lets an admin open one ward. */
export function StaffArea({ children }: { children: ReactNode }) {
  const { t, locale } = useText();
  const router = useRouter();
  const path = usePathname();
  const theme = useTheme();
  const [menu, setMenu] = useState(false);
  const [data, setData] = useState<Loaded | null>(null);
  const [ward, setWard] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const me = await api<Me>("/auth/me", { login: true });
        if (me.role === "WORKER") return router.replace("/worker");
        const catalog = await api<{ wards: Ward[]; categories: Category[] }>("/public/catalog");
        if (active) setData({ me, ...catalog });
      } catch (e) {
        if (!active) return;
        if (e instanceof ApiError && e.status === 401) router.replace("/login");
        else setError(errorText(e, t));
      }
    }
    void load();
    return () => { active = false; };
  }, [router, t]);

  const admin = data?.me.role === "NIGAM_ADMIN" || data?.me.role === "DEV_ADMIN";
  const opened = data?.wards.find((w) => w.id === ward);

  async function openWard(id: number | null) {
    setError(null);
    try {
      // The server keeps a record before anything is shown.
      if (id) await api(`/staff/wards/${id}/open`, { login: true, method: "POST" });
      setWard(id);
      if (id && ["/staff/city", "/staff/parshads"].includes(path)) router.push("/staff");
    } catch (e) {
      setError(errorText(e, t));
    }
  }

  async function leave() {
    await logout().catch(() => undefined);
    router.replace("/login");
  }

  const groups = staffMenu(t, admin);
  const lookName = theme === "dark" ? t.lightMode : t.darkMode;
  const item = "flex min-h-11 items-center gap-3 rounded-xl px-3 text-sm hover:bg-[var(--sidebar-hover)] aria-[current=page]:bg-[var(--sidebar-hover)] aria-[current=page]:font-semibold aria-[current=page]:shadow-[inset_3px_0_0_#f9cf74] [&[aria-current=page]_svg]:text-[#f9cf74]";
  const small = "flex min-h-14 flex-col items-center justify-center gap-1 rounded-xl px-1 text-xs hover:bg-[var(--sidebar-hover)]";
  return (
    <ToastProvider>
      <div lang={locale} className="min-h-dvh bg-canvas text-ink md:flex">
        <a href="#page" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-card focus:p-3">{t.skip}</a>
        <aside className="sticky top-0 z-30 bg-[var(--sidebar)] text-[var(--on-dark)] md:flex md:h-dvh md:w-64 md:shrink-0 md:flex-col">
          <div aria-hidden="true" className="pointer-events-none absolute inset-0"><div className="jaali h-full" /></div>
          <div className="relative flex items-center gap-3 px-4 py-2 md:px-5 md:py-5">
            <Logo />
            <span className="font-display text-xl">{t.title}</span>
            <button type="button" aria-expanded={menu} aria-controls="menu" aria-label={menu ? t.closeMenu : t.openMenu} onClick={() => setMenu(!menu)}
              className="ml-auto grid size-11 place-items-center rounded-xl hover:bg-[var(--sidebar-hover)] md:hidden"><Icon name={menu ? "close" : "menu"} size={24} /></button>
          </div>
          <div id="menu" className={`${menu ? "flex" : "hidden"} relative max-h-[calc(100dvh-3.75rem)] flex-col gap-3 overflow-y-auto px-3 pb-4 md:flex md:max-h-none md:min-h-0 md:flex-1`}>
            <nav aria-label={t.menu} className="flex flex-1 flex-col gap-4">
              {groups.map((g) => (
                <div key={g.name}>
                  <p className="px-3 pb-1 text-xs font-medium text-[var(--sidebar-ink-2)]">{g.name}</p>
                  {g.items.map((x) => <Link key={x.href} href={x.href} aria-current={path === x.href ? "page" : undefined} onClick={() => setMenu(false)} className={item}><Icon name={x.icon} />{x.text}</Link>)}
                </div>
              ))}
            </nav>
            <div className="border-t border-white/15 pt-2">
              <Link href="/staff/account" aria-current={path === "/staff/account" ? "page" : undefined} onClick={() => setMenu(false)} className={item}><Icon name="user" />{t.account}</Link>
              <div className="mt-1 grid grid-cols-3 gap-1">
                <button type="button" aria-label={`${t.lookShort}: ${lookName}`} className={small} onClick={() => setTheme(theme === "dark" ? "light" : "dark")}><Icon name={theme === "dark" ? "sun" : "moon"} size={18} /><span aria-hidden="true">{t.lookShort}</span></button>
                <button type="button" lang={locale === "en" ? "hi" : "en"} className={`${small} phone-font`} onClick={() => setLocale(locale === "en" ? "hi" : "en")}><Icon name="language" size={18} />{t.language}</button>
                <button type="button" className={small} onClick={() => void leave()}><Icon name="out" size={18} />{t.logout}</button>
              </div>
            </div>
          </div>
        </aside>
        <div className="min-w-0 flex-1">
          <p className="no-print bg-[var(--progress-bg)] px-4 py-1.5 text-center text-xs text-[var(--progress)] sm:text-sm">{t.notice}</p>
          <main id="page" className="mx-auto flex max-w-6xl flex-col gap-5 p-4 md:p-8">
            <ErrorNote text={error} />
            {data ? (
              <>
                <div className="flex flex-wrap items-center justify-between gap-3 text-sm">
                  <span className="flex items-center gap-3"><ArchIcon icon="user" size={40} /><span><span className="block font-medium">{data.me.full_name}{data.me.ward_no ? ` · ${t.ward} ${data.me.ward_no}` : ""}</span></span></span>
                  {admin && !SAME_FOR_ALL.includes(path) ? (
                    <select aria-label={t.openWard} className={`${control} no-print w-full sm:w-64`} value={ward ?? ""} onChange={(e) => void openWard(Number(e.target.value) || null)}>
                      <option value="">{t.allWards}</option>
                      {data.wards.map((w) => <option key={w.id} value={w.id}>{w.ward_no} · {w.name}</option>)}
                    </select>
                  ) : null}
                </div>
                {opened ? (
                  <div className="flex flex-wrap items-center gap-3 rounded-2xl bg-[var(--approval-bg)] px-4 py-3 text-sm text-[var(--approval)]">
                    <Icon name="map" /><span className="flex-1">{t.viewingWard} {opened.ward_no}. {t.viewRecorded}</span>
                    <Button onClick={() => void openWard(null)}>{t.allWards}</Button>
                  </div>
                ) : null}
                <StaffContext.Provider value={{ ...data, admin, ward, query: ward ? `ward=${ward}` : "", openWard, leave }}>
                  {/* A new ward starts every page again, so old data is never mixed in. */}
                  <div key={ward ?? "all"} className="rise flex flex-col gap-5">{children}</div>
                </StaffContext.Provider>
              </>
            ) : error ? <Link className="underline" href="/login">{t.login}</Link> : <Loading text={t.wait} />}
          </main>
        </div>
      </div>
    </ToastProvider>
  );
}
