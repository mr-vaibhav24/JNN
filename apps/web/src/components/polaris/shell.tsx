"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { setTheme, useTheme } from "@/lib/browser";
import { Icon, type IconName } from "../icon";
import { Logo } from "../logo";

type Props = { name: string; nav: { href: string; label: string; icon: IconName }[]; children: ReactNode };

export function Shell({ name, nav, children }: Props) {
  const path = usePathname();
  const dark = useTheme() === "dark";
  return (
    <div className="min-h-dvh bg-canvas text-ink md:flex">
      <aside className="bg-[var(--sidebar)] p-4 text-[var(--on-dark)] md:sticky md:top-0 md:h-dvh md:w-60 md:shrink-0">
        <p className="mb-5 flex items-center gap-3"><Logo /><span className="font-display text-xl">{name}</span></p>
        <nav aria-label="Main" className="flex flex-wrap gap-1 md:flex-col">
          {nav.map((n) => (
            <Link
              key={n.href}
              href={n.href}
              aria-current={path === n.href ? "page" : undefined}
              className="flex min-h-11 items-center gap-3 rounded-xl px-3 text-sm hover:bg-[var(--sidebar-hover)] aria-[current=page]:bg-[var(--sidebar-hover)] aria-[current=page]:font-semibold aria-[current=page]:shadow-[inset_3px_0_0_#f9cf74] [&[aria-current=page]_svg]:text-[#f9cf74]"
            >
              <Icon name={n.icon} />{n.label}
            </Link>
          ))}
        </nav>
        <button type="button" onClick={() => setTheme(dark ? "light" : "dark")} className="mt-4 flex min-h-11 items-center gap-3 rounded-xl px-3 text-sm hover:bg-[var(--sidebar-hover)]">
          <Icon name={dark ? "sun" : "moon"} size={18} />{dark ? "Light mode" : "Dark mode"}
        </button>
      </aside>
      <main className="min-w-0 flex-1 p-4 md:p-8">
        <div className="mx-auto max-w-6xl">{children}</div>
      </main>
    </div>
  );
}
