"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Icon } from "@/components/icon";
import { ArchIcon, Loading } from "@/components/polaris/ui";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import { kindIcon } from "@/lib/kinds";

type Category = { id: number; parent_id: number | null; name_en: string; name_hi: string };
type Time = { category_id: number; hours: number; round_the_clock: boolean };

/** Every kind of problem. Choosing one shows its exact problems at once, each a link to the form. */
export default function ServicesPage() {
  const { t, locale } = useText();
  const [data, setData] = useState<{ categories: Category[]; times: Time[] } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState<number | null>(null);
  const opened = useRef<HTMLLIElement>(null);

  useEffect(() => {
    let active = true;
    Promise.all([api<{ categories: Category[] }>("/public/catalog"), api<Time[]>("/public/times")]).then(
      ([c, times]) => { if (active) { setData({ categories: c.categories, times }); setError(null); } },
      (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [t]);
  useEffect(() => { if (open !== null) opened.current?.scrollIntoView({ block: "nearest", behavior: "smooth" }); }, [open]);

  const nameOf = (c: Category) => (locale === "hi" ? c.name_hi : c.name_en);
  return (
    <PublicPage title={t.servicesTitle} help={t.servicesHelp} wide>
      <ErrorNote text={error} />
      {!data ? (error ? null : <Loading text={t.wait} />) : (
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {data.categories.filter((c) => c.parent_id === null).map((c) => {
            const time = data.times.find((x) => x.category_id === c.id);
            const finer = data.categories.filter((x) => x.parent_id === c.id);
            const isOpen = open === c.id;
            return (
              <li key={c.id} ref={isOpen ? opened : undefined} className={`flex flex-col gap-3 rounded-2xl border bg-card p-5 shadow-soft ${isOpen ? "border-rose sm:col-span-2 lg:col-span-3" : "border-line"}`}>
                <button type="button" aria-expanded={isOpen} aria-controls={`kinds-${c.id}`} onClick={() => setOpen(isOpen ? null : c.id)}
                  className="flex min-h-14 items-center gap-4 rounded-xl text-left">
                  <ArchIcon icon={kindIcon(c.name_en)} size={56} />
                  <span className="flex flex-1 flex-col">
                    <h2 className="text-lg font-semibold">{nameOf(c)}</h2>
                    {finer.length ? <span className="text-sm text-ink-2">{finer.length} {finer.length === 1 ? t.servicesKind : t.servicesKinds}</span> : null}
                  </span>
                  <span className={`text-rose transition-[rotate] duration-200 ${isOpen ? "rotate-180" : ""}`}><Icon name="down" size={20} /></span>
                </button>
                {time ? <p className="flex items-center gap-2 text-sm"><span className="text-rose"><Icon name="clock" size={18} /></span>{t.plannedTime}: {Math.round(time.hours * 10) / 10} {time.round_the_clock ? t.hoursDayNight : t.hoursWork}</p> : null}
                {isOpen ? (
                  <div id={`kinds-${c.id}`} className="rise flex flex-col gap-3">
                    {finer.length ? (
                      <>
                        <p className="text-sm font-medium">{t.servicesPick}</p>
                        <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                          {finer.map((f) => (
                            <li key={f.id}>
                              <Link href={`/complain#type-${c.id}-${f.id}`} className="flex min-h-11 items-center justify-between gap-2 rounded-xl border border-line px-3 py-2 text-sm hover:border-rose hover:bg-subdued">
                                {nameOf(f)}<span className="shrink-0 text-rose"><Icon name="arrow" size={16} /></span>
                              </Link>
                            </li>
                          ))}
                        </ul>
                      </>
                    ) : null}
                    <Link href={`/complain#type-${c.id}`} aria-label={`${t.reportThis}: ${nameOf(c)}`} className="flex min-h-11 items-center justify-between gap-2 rounded-xl bg-subdued px-4 text-sm font-medium text-rose hover:bg-wall">{finer.length ? t.servicesNotListed : t.reportThis}<Icon name="arrow" size={18} /></Link>
                  </div>
                ) : null}
              </li>
            );
          })}
        </ul>
      )}
    </PublicPage>
  );
}
