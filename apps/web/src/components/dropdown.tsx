"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Icon, type IconName } from "./icon";

export type DropItem = { href: string; text: string; icon: IconName; help?: string };
type Props = { name: string; /** The name of the list, if it is not the name of the button. */ list?: string; button: ReactNode; buttonClass: string; items: DropItem[]; children?: ReactNode };

/** A menu that opens under its button. It closes with Escape, after a choice, and when something else is pressed. */
export function Dropdown({ name, list = name, button, buttonClass, items, children }: Props) {
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const opener = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    const outside = (e: Event) => { if (!box.current?.contains(e.target as Node)) setOpen(false); };
    const keys = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      setOpen(false);
      opener.current?.focus();
    };
    document.addEventListener("pointerdown", outside);
    document.addEventListener("focusin", outside);
    document.addEventListener("keydown", keys);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("focusin", outside);
      document.removeEventListener("keydown", keys);
    };
  }, [open]);

  return (
    <div ref={box} className="relative">
      <button ref={opener} type="button" aria-expanded={open} aria-label={name} className={buttonClass} onClick={() => setOpen(!open)}>{button}</button>
      {open ? (
        <div className="drop absolute right-0 top-full z-40 mt-2 max-h-[calc(100dvh-7rem)] w-[min(20rem,calc(100vw-2rem))] overflow-y-auto rounded-2xl border border-line bg-card p-2 text-ink shadow-lift">
          <nav aria-label={list} className="flex flex-col">
            {items.map((x) => (
              <Link key={x.href} href={x.href} aria-current={path === x.href ? "page" : undefined} onClick={() => setOpen(false)}
                className="group flex min-h-12 items-center gap-3 rounded-xl px-3 py-2 text-sm hover:bg-subdued aria-[current=page]:font-semibold aria-[current=page]:text-brand">
                <span className="grid size-9 shrink-0 place-items-center rounded-lg bg-wall text-rose"><Icon name={x.icon} size={18} /></span>
                <span>{x.text}{x.help ? <span className="block text-xs font-normal text-ink-2">{x.help}</span> : null}</span>
              </Link>
            ))}
          </nav>
          {children ? <div className="mt-2 flex flex-wrap gap-2 border-t border-line pt-2">{children}</div> : null}
        </div>
      ) : null}
    </div>
  );
}
