"use client";

import { useEffect, useState } from "react";
import { NewsCard, type News } from "@/components/news-card";
import { Button, Empty, Loading } from "@/components/polaris/ui";
import { ErrorNote, PublicPage } from "@/components/public-page";
import { api, errorText } from "@/lib/api";
import { useText } from "@/lib/browser";

const PAGE = 12;

export default function NewsPage() {
  const { t } = useText();
  const [list, setList] = useState<News[] | null>(null);
  const [more, setMore] = useState(false);
  const [offset, setOffset] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api<News[]>(`/public/events?offset=${offset}`).then(
      (n) => {
        if (!active) return;
        // The same item is never shown twice, even if something new was published meanwhile.
        setList((old) => (offset === 0 ? n : [...(old ?? []), ...n.filter((x) => !old?.some((o) => o.id === x.id))]));
        setMore(n.length === PAGE);
        setError(null);
      },
      (e: unknown) => { if (active) setError(errorText(e, t)); });
    return () => { active = false; };
  }, [offset, t]);

  return (
    <PublicPage title={t.newsTitle} help={t.newsHelp} wide>
      <ErrorNote text={error} />
      {!list ? (error ? null : <Loading text={t.wait} />) : list.length === 0 ? <Empty icon="news" text={t.noEvents} /> : (
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{list.map((n) => <li key={n.id}><NewsCard item={n} /></li>)}</ul>
      )}
      {more ? <div className="self-center"><Button onClick={() => setOffset(offset + PAGE)}>{t.moreNews}</Button></div> : null}
    </PublicPage>
  );
}
