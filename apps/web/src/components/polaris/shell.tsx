"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, type ReactNode } from "react";

type Props = { name: string; nav: { href: string; label: string }[]; children: ReactNode };

export function Shell({ name, nav, children }: Props) {
  const path = usePathname();
  const [dark, setDark] = useState(false);
  return (
    <div data-theme={dark ? "dark" : "light"} className="min-h-dvh bg-canvas text-ink md:flex">
      <aside className="bg-[var(--sidebar)] p-4 text-[var(--on-dark)] md:sticky md:top-0 md:h-dvh md:w-56 md:shrink-0">
        <p className="mb-4 px-3 font-semibold">{name}</p>
        <nav aria-label="Main" className="flex flex-wrap gap-1 md:flex-col">
          {nav.map((n) => (
            <Link
              key={n.href}
              href={n.href}
              aria-current={path === n.href ? "page" : undefined}
              className="rounded-lg px-3 py-2 text-sm hover:bg-[var(--sidebar-hover)] aria-[current=page]:bg-[var(--sidebar-hover)] aria-[current=page]:font-semibold"
            >
              {n.label}
            </Link>
          ))}
        </nav>
        <button type="button" onClick={() => setDark(!dark)} className="mt-4 rounded-lg px-3 py-2 text-sm underline">
          {dark ? "Light mode" : "Dark mode"}
        </button>
      </aside>
      <main className="min-w-0 flex-1 p-4 md:p-8">
        <div className="mx-auto max-w-6xl">{children}</div>
      </main>
    </div>
  );
}
