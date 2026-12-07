"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState, type PointerEvent, type ReactNode } from "react";
import { api } from "@/lib/api";
import { useText } from "@/lib/browser";
import { draw, MOST_ZOOM, part, type CityMap, type MapWard } from "@/lib/map";
import { Icon } from "./icon";
import type { Tone } from "./polaris/ui";

type Props = {
  /** Wards to point out, for example those that a search found. */
  marked?: Set<number> | null;
  tones?: Map<number, Tone>;
  /** What is shown for the pressed ward. A link to its public page if empty. */
  about?: (ward: MapWard) => ReactNode;
};

let mapLoad: Promise<CityMap> | null = null;
/** Starts loading the drawing once; a page can call it early so it comes at the same time as the list. */
export function loadMap(): Promise<CityMap> {
  mapLoad ??= api<CityMap>("/public/map").catch((e: unknown) => { mapLoad = null; throw e; });
  return mapLoad;
}

/** A drawing of all wards. Every page that shows it also has the same wards in a list, for keyboards and screen readers. */
export function WardMap({ marked = null, tones, about }: Props) {
  const { t, locale } = useText();
  const [city, setCity] = useState<CityMap | null>(null);
  const [chosen, setChosen] = useState<number | null>(null);
  const [zoom, setZoom] = useState(1);
  const [centre, setCentre] = useState<{ x: number; y: number } | null>(null);
  const drag = useRef<{ x: number; y: number; from: { x: number; y: number }; moved: boolean } | null>(null);

  useEffect(() => {
    let active = true;
    // The list still works if the map cannot be loaded.
    loadMap().then((c) => { if (active) setCity(c); }, () => undefined);
    return () => { active = false; };
  }, []);
  const { shapes, view } = useMemo(() => draw(city?.wards ?? []), [city]);
  if (!city || shapes.length === 0) return null;

  const at = centre ?? { x: view.width / 2, y: view.height / 2 };
  const shown = part(view, zoom, at.x, at.y);
  const ward = city.wards.find((w) => w.ward_no === chosen) ?? null;

  function step(next: number) {
    const wanted = Math.min(Math.max(next, 1), MOST_ZOOM);
    const target = shapes.find((s) => s.ward.ward_no === chosen);
    if (wanted > zoom && target) setCentre({ x: target.x, y: target.y }); // zoom in on the pressed ward
    if (wanted === 1) setCentre(null);
    setZoom(wanted);
  }
  function down(event: PointerEvent<SVGSVGElement>) {
    drag.current = { x: event.clientX, y: event.clientY, from: { x: shown.x + shown.width / 2, y: shown.y + shown.height / 2 }, moved: false };
  }
  function move(event: PointerEvent<SVGSVGElement>) {
    const start = drag.current;
    if (!start || zoom === 1) return;
    const [dx, dy] = [event.clientX - start.x, event.clientY - start.y];
    if (!start.moved && Math.hypot(dx, dy) < 6) return;
    if (!start.moved) event.currentTarget.setPointerCapture(event.pointerId);
    start.moved = true;
    const scale = shown.width / event.currentTarget.clientWidth;
    setCentre({ x: start.from.x - dx * scale, y: start.from.y - dy * scale });
  }
  const press = (n: number) => { if (!drag.current?.moved) setChosen(n); };
  const name = (w: MapWard) => (locale === "hi" && w.name_hi) || w.name;
  const button = "grid size-11 place-items-center rounded-xl border border-line bg-card text-xl disabled:opacity-40 hover:border-rose hover:bg-subdued";
  return (
    <section aria-label={t.mapTitle} className="flex flex-col gap-2">
      <div className="flex items-center justify-between gap-3">
        {city.official ? <span /> : <p className="flex items-center gap-2 text-sm text-[var(--progress)]"><Icon name="warning" size={16} />{t.mapTest}</p>}
        <div className="flex shrink-0 gap-2">
          {zoom > 1 ? <button type="button" aria-label={t.wholeCity} title={t.wholeCity} className={button} onClick={() => step(1)}><Icon name="map" /></button> : null}
          <button type="button" aria-label={t.zoomOut} className={button} disabled={zoom === 1} onClick={() => step(zoom / 2)}>−</button>
          <button type="button" aria-label={t.zoomIn} className={button} disabled={zoom >= MOST_ZOOM} onClick={() => step(zoom * 2)}>+</button>
        </div>
      </div>
      <div className="overflow-hidden rounded-2xl border border-line bg-subdued">
        <svg role="img" aria-label={`${t.mapTitle}. ${t.mapHelp}`} viewBox={`${shown.x} ${shown.y} ${shown.width} ${shown.height}`}
          className="mx-auto block max-h-[70dvh] w-full select-none" style={{ touchAction: zoom === 1 ? "auto" : "none" }}
          onPointerDown={down} onPointerMove={move} onPointerCancel={() => { drag.current = null; }}>
          {shapes.map(({ ward: w, path, x, y, size }) => {
            const tone = tones?.get(w.ward_no);
            const on = w.ward_no === chosen;
            const dim = marked !== null && !marked.has(w.ward_no);
            const fill = on ? "var(--brand)" : tone ? `var(--${tone}-bg)` : marked?.has(w.ward_no) ? "var(--wall)" : "var(--card)";
            return (
              <g key={w.ward_no} data-ward={w.ward_no} onClick={() => press(w.ward_no)} className="cursor-pointer" opacity={dim && !on ? 0.4 : 1}>
                <title>{`${t.ward} ${w.ward_no} · ${name(w)}`}</title>
                <path d={path} fill={fill} fillRule="evenodd" stroke="var(--line-strong)" strokeWidth={1} vectorEffect="non-scaling-stroke" />
                <text x={x} y={y} fontSize={Math.min(size * 0.42, 40)} textAnchor="middle" dominantBaseline="central"
                  fill={on ? "var(--on-brand)" : tone ? `var(--${tone})` : "var(--ink)"} pointerEvents="none">{w.ward_no}</text>
              </g>
            );
          })}
        </svg>
      </div>
      <div role="status" className="flex min-h-11 flex-wrap items-center justify-between gap-2 text-sm">
        {ward ? (
          <>
            <span><strong>{t.ward} {ward.ward_no}</strong> · {name(ward)}</span>
            {about ? about(ward) : <Link href={`/ward/${ward.ward_no}`} className="flex min-h-11 items-center gap-2 rounded-xl bg-brand px-4 font-medium text-on-brand hover:bg-[var(--brand-2)]">{t.openWardPage}<Icon name="arrow" size={16} /></Link>}
          </>
        ) : <span className="text-ink-2">{t.mapHelp}{zoom > 1 ? ` ${t.mapDrag}` : ""}</span>}
      </div>
    </section>
  );
}
