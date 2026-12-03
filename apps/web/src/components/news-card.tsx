"use client";

import { Icon } from "@/components/icon";
import { showDay } from "@/components/public-page";
import { useText } from "@/lib/browser";

export type News = { id: string; title: string; description: string; event_date: string; photos: string[]; ward_no: number };

/** One published event. The first photo is the picture. */
export function NewsCard({ item }: { item: News }) {
  const { t, locale } = useText();
  return (
    <article className="flex h-full flex-col overflow-hidden rounded-2xl border border-line bg-card shadow-soft">
      {item.photos[0] ? (
        // eslint-disable-next-line @next/next/no-img-element -- photos come from our own server
        <img src={`/api/v1/public/events/${item.id}/photos/${item.photos[0]}`} alt="" loading="lazy" className="aspect-video w-full object-cover" />
      ) : <div aria-hidden="true" className="jaali grid aspect-video place-items-center bg-wall text-rose"><Icon name="news" size={36} /></div>}
      <div className="flex flex-col gap-2 p-5 text-sm">
        <p className="flex flex-wrap items-center justify-between gap-2 text-ink-2"><span>{showDay(item.event_date, locale)}</span><span className="rounded-full bg-wall px-2.5 py-0.5 text-xs font-medium text-brand">{t.ward} {item.ward_no}</span></p>
        <h3 className="text-base font-semibold break-words">{item.title}</h3>
        <p className="line-clamp-4 whitespace-pre-wrap break-words">{item.description}</p>
      </div>
    </article>
  );
}
