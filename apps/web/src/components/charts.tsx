"use client";

import { useState, type KeyboardEvent, type PointerEvent } from "react";
import { useText } from "@/lib/browser";
import { chartTop, linePoints, type Day } from "@/lib/chart";
import { Icon } from "./icon";

const series = [["filed", "var(--chart-1)"], ["closed", "var(--chart-2)"]] as const;

/** Two lines over time: new and closed complaints. The same numbers are in a table below. */
export function TrendChart({ days }: { days: Day[] }) {
  const { t, locale } = useText();
  const [at, setAt] = useState<number | null>(null);
  const top = chartTop(days.flatMap((d) => [d.filed, d.closed]));
  const last = days.length - 1;
  const names = { filed: t.chartFiled, closed: t.chartClosed };
  const showDay = (day: string) => new Date(`${day}T00:00:00Z`).toLocaleDateString(locale === "hi" ? "hi-IN" : "en-IN", { timeZone: "UTC", day: "numeric", month: "short" });
  const point = at === null ? undefined : days[at];

  function move(e: PointerEvent<HTMLDivElement>) {
    const box = e.currentTarget.getBoundingClientRect();
    setAt(Math.max(0, Math.min(last, Math.round(((e.clientX - box.left) / box.width) * last))));
  }
  function keys(e: KeyboardEvent) {
    const step = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
    if (!step) return;
    e.preventDefault();
    setAt(Math.max(0, Math.min(last, (at ?? last) + step)));
  }

  return (
    <div className="flex flex-col gap-3">
      <ul className="flex flex-wrap gap-x-5 gap-y-1 text-sm">
        {series.map(([key, colour]) => (
          <li key={key} className="flex items-center gap-2"><span aria-hidden="true" className="h-0.5 w-5 rounded" style={{ background: colour }} />{names[key]} <strong className="tabular-nums">{days.reduce((n, d) => n + d[key], 0)}</strong></li>
        ))}
      </ul>
      <div className="flex gap-2">
        <div aria-hidden="true" className="flex w-8 flex-col justify-between text-right text-xs tabular-nums text-ink-2">
          <span>{top}</span><span>{top / 2}</span><span>0</span>
        </div>
        <div className="relative h-48 flex-1 touch-pan-y" role="group" tabIndex={0} aria-label={`${t.chartTitle}. ${t.chartKeys}`}
          onPointerMove={move} onPointerDown={move} onPointerLeave={() => setAt(null)} onKeyDown={keys} onBlur={() => setAt(null)}>
          <svg aria-hidden="true" viewBox="0 0 100 100" preserveAspectRatio="none" className="absolute inset-0 size-full overflow-visible">
            {[0, 50, 100].map((y) => <line key={y} x1="0" x2="100" y1={y} y2={y} stroke="var(--line)" strokeWidth="1" vectorEffect="non-scaling-stroke" />)}
            {series.map(([key, colour]) => (
              <polyline key={key} points={linePoints(days.map((d) => d[key]), top)} fill="none" stroke={colour} strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" vectorEffect="non-scaling-stroke" />
            ))}
          </svg>
          {point && at !== null ? (
            <>
              <span aria-hidden="true" className="absolute inset-y-0 w-px bg-[var(--line-strong)]" style={{ left: `${(at / Math.max(1, last)) * 100}%` }} />
              {series.map(([key, colour]) => (
                <span key={key} aria-hidden="true" className="absolute size-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-[var(--card)]"
                  style={{ background: colour, left: `${(at / Math.max(1, last)) * 100}%`, top: `${100 - (point[key] / top) * 100}%` }} />
              ))}
              <div role="status" className={`pointer-events-none absolute top-1 z-10 rounded-xl border border-line bg-card px-3 py-2 text-xs shadow-lift ${at > last / 2 ? "-translate-x-full" : ""}`} style={{ left: `${(at / Math.max(1, last)) * 100}%` }}>
                <strong className="whitespace-nowrap">{showDay(point.day)}</strong>
                {series.map(([key]) => <p key={key} className="whitespace-nowrap tabular-nums">{names[key]}: {point[key]}</p>)}
              </div>
            </>
          ) : null}
        </div>
      </div>
      <div aria-hidden="true" className="flex justify-between pl-10 text-xs text-ink-2">
        {days.length > 2 ? [0, Math.floor(last / 2), last].map((i) => <span key={i}>{showDay(days[i]?.day ?? "")}</span>) : null}
      </div>
      <details className="text-sm">
        <summary className="inline-flex min-h-11 items-center gap-2 rounded-xl px-2 font-medium text-rose hover:bg-subdued">{t.chartTable}<span className="turn"><Icon name="down" size={18} /></span></summary>
        <div className="mt-2 max-h-64 overflow-auto rounded-xl border border-line" tabIndex={0} role="region" aria-label={t.chartTable}>
          <table className="w-full text-left">
            <thead className="bg-subdued text-ink-2"><tr>{[t.dayWord, t.chartFiled, t.chartClosed].map((h) => <th key={h} scope="col" className="px-3 py-2 font-medium">{h}</th>)}</tr></thead>
            <tbody>
              {[...days].reverse().map((d) => <tr key={d.day} className="border-t border-line tabular-nums"><td className="px-3 py-1.5">{showDay(d.day)}</td><td className="px-3 py-1.5">{d.filed}</td><td className="px-3 py-1.5">{d.closed}</td></tr>)}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  );
}

type Bar = { key: string | number; name: string; value: number; note?: string };

/** Bars with the number written next to each one. */
export function BarList({ items }: { items: Bar[] }) {
  const most = Math.max(1, ...items.map((x) => x.value));
  return (
    <ul className="flex flex-col gap-3 text-sm">
      {items.map((x) => (
        <li key={x.key} className="flex flex-col gap-1">
          <span className="flex items-baseline justify-between gap-3">
            <span>{x.name}</span>
            <span className="whitespace-nowrap tabular-nums text-ink-2">{x.note ? `${x.note} · ` : ""}<strong className="text-ink">{x.value}</strong></span>
          </span>
          <span aria-hidden="true" className="block h-2 rounded-r bg-[var(--neutral-bg)]"><span className="block h-full min-w-1 rounded-r" style={{ width: `${(x.value / most) * 100}%`, background: "var(--chart-2)" }} /></span>
        </li>
      ))}
    </ul>
  );
}
