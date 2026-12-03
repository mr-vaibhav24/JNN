"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Icon } from "@/components/icon";
import { ArchIcon, Loading } from "@/components/polaris/ui";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";
import { kindIcon } from "@/lib/kinds";

type Category = { id: number; parent_id: number | null; name_en: string; name_hi: string };
type Time = { category_id: number; hours: number; round_the_clock: boolean };

export default function ServicesPage() {
  const { t, locale } = useText();
  const [data, setData] = useState<{ categories: Category[]; times: Time[] } | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([api<{ categories: Category[] }>("/public/catalog"), api<Time[]>("/public/times")]).then(
      ([c, times]) => { if (active) { setData({ categories: c.categories, times }); setError(null); } },
      (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [t]);

  const nameOf = (c: Category) => (locale === "hi" ? c.name_hi : c.name_en);
  return (
    <PublicPage title={t.servicesTitle} help={t.servicesHelp} wide>
      <ErrorNote text={error} />
      {!data ? (error ? null : <Loading text={t.wait} />) : (
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {data.categories.filter((c) => c.parent_id === null).map((c) => {
            const time = data.times.find((x) => x.category_id === c.id);
            return (
              <li key={c.id} className="flex flex-col gap-3 rounded-2xl border border-line bg-card p-5 shadow-soft">
                <span className="flex items-center gap-4"><ArchIcon icon={kindIcon(c.name_en)} size={56} /><h2 className="text-lg font-semibold">{nameOf(c)}</h2></span>
                <p className="text-sm text-ink-2">{data.categories.filter((x) => x.parent_id === c.id).map(nameOf).join(", ")}</p>
                {time ? <p className="flex items-center gap-2 text-sm"><span className="text-rose"><Icon name="clock" size={18} /></span>{t.plannedTime}: {Math.round(time.hours * 10) / 10} {time.round_the_clock ? t.hoursDayNight : t.hoursWork}</p> : null}
                <Link href={`/complain#type-${c.id}`} aria-label={`${t.reportThis}: ${nameOf(c)}`} className="mt-auto flex min-h-11 items-center justify-between gap-2 rounded-xl bg-subdued px-4 text-sm font-medium text-rose hover:bg-wall">{t.reportThis}<Icon name="arrow" size={18} /></Link>
              </li>
            );
          })}
        </ul>
      )}
    </PublicPage>
  );
}
