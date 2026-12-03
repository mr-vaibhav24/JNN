import Link from "next/link";
import { Children, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode } from "react";
import { Icon, type IconName } from "../icon";

export type Tone = "neutral" | "todo" | "progress" | "approval" | "closed" | "delayed";

export function Badge({ tone = "neutral", children }: { tone?: Tone; children: ReactNode }) {
  return (
    <span
      className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-medium before:size-1.5 before:rounded-full before:bg-current before:content-['']"
      style={{ background: `var(--${tone}-bg)`, color: `var(--${tone})` }}
    >
      {children}
    </span>
  );
}

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  kind?: "primary" | "secondary" | "danger";
  loading?: boolean;
  loadingLabel?: string;
};
const kinds = {
  primary: "bg-brand text-on-brand shadow-soft hover:bg-[var(--brand-2)] hover:shadow-lift",
  secondary: "border border-line bg-card text-ink hover:border-rose hover:bg-subdued",
  danger: "bg-[var(--delayed-bg)] text-[var(--delayed)] hover:shadow-soft",
};
export function Button({ kind = "secondary", loading = false, loadingLabel = "Please wait…", children, className = "", ...rest }: ButtonProps) {
  return (
    <button
      type="button"
      {...rest}
      disabled={loading || rest.disabled}
      aria-busy={loading}
      className={`min-h-11 rounded-xl px-5 py-2 text-sm leading-tight font-medium disabled:opacity-50 ${kinds[kind]} ${className}`}
    >
      {loading ? loadingLabel : children}
    </button>
  );
}

export function Card({ title, icon, children }: { title?: string; icon?: IconName; children: ReactNode }) {
  return (
    <section className="rounded-2xl border border-line bg-card p-5 shadow-soft sm:p-6">
      {title ? <h2 className="mb-4 flex items-center gap-3 text-lg leading-tight font-semibold">{icon ? <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-wall text-rose"><Icon name={icon} /></span> : null}<span className="min-w-0 break-words">{title}</span></h2> : null}
      {children}
    </section>
  );
}

/** A picture in a small Jaipur arch. */
export function ArchIcon({ icon, size = 48 }: { icon: IconName; size?: number }) {
  return <span aria-hidden="true" className="arch grid shrink-0 place-items-center rounded-t-full rounded-b-lg bg-wall text-rose" style={{ width: size, height: size }}><Icon name={icon} size={Math.round(size * 0.46)} /></span>;
}

/** A short fact with its picture. */
export function Fact({ icon, children }: { icon: IconName; children: ReactNode }) {
  return <span className="inline-flex items-center gap-1.5"><span className="text-rose"><Icon name={icon} size={16} /></span><span>{children}</span></span>;
}

/** A quiet line that helps. */
export function Tip({ children }: { children: ReactNode }) {
  return <p className="flex items-center gap-3 rounded-2xl bg-wall px-4 py-3 text-sm"><span className="text-rose"><Icon name="help" /></span><span>{children}</span></p>;
}

/** The buttons at the end of a form. */
export function FormEnd({ children }: { children: ReactNode }) {
  return <div className="flex flex-wrap gap-2 border-t border-line pt-4">{children}</div>;
}

/** Big links under each other, each with its picture. */
export function Ways({ items }: { items: readonly (readonly [href: string, icon: IconName, text: string])[] }) {
  return (
    <ul className="flex flex-col gap-2">
      {items.map(([href, icon, text]) => (
        <li key={href}>
          <Link href={href} className="lift flex min-h-16 items-center gap-4 rounded-2xl border border-line bg-card px-4 font-medium shadow-soft">
            <ArchIcon icon={icon} size={40} /><span className="flex-1">{text}</span><span className="text-rose"><Icon name="arrow" size={18} /></span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

type StepProps = { label: string; names: string[]; /** How many steps are finished. */ done: number; at: number; onPick?: (n: number) => void };
/** Steps in a row, each in an arch. Finished ones can be pressed if `onPick` is given. */
export function StepRow({ label, names, done, at, onPick }: StepProps) {
  return (
    <ol aria-label={label} className="grid text-center text-xs sm:text-sm" style={{ gridTemplateColumns: `repeat(${names.length}, minmax(0, 1fr))` }}>
      {names.map((name, n) => {
        const ready = n < done, now = n === at;
        const inside = (
          <>
            <span aria-hidden="true" className={`grid size-10 place-items-center rounded-t-full rounded-b-lg border-2 font-semibold ${ready ? "border-brand bg-brand text-on-brand" : now ? "border-brand bg-wall text-brand" : "border-line bg-card text-ink-2"}`}>{ready ? <Icon name="check" size={18} /> : n + 1}</span>
            {name}
          </>
        );
        const look = "relative z-10 flex flex-col items-center gap-1.5 rounded-xl px-1 pb-1";
        return (
          <li key={name} aria-current={now ? "step" : undefined} className={`relative flex flex-col items-center ${now ? "font-semibold text-brand" : ready ? "" : "text-ink-2"}`}>
            {n ? <span aria-hidden="true" className="absolute right-1/2 top-5 h-0.5 w-full" style={{ background: n <= Math.max(at, done - 1) ? "var(--brand)" : "var(--line)" }} /> : null}
            {onPick && ready ? <button type="button" className={`${look} hover:text-rose`} onClick={() => onPick(n)}>{inside}</button> : <span className={look}>{inside}</span>}
          </li>
        );
      })}
    </ol>
  );
}

type SegmentProps<T> = { label: string; value: T; options: readonly (readonly [key: T, text: ReactNode])[]; onChange: (key: T) => void; className?: string };
/** A few choices side by side, of which one is on. */
export function Segment<T extends string | number | boolean>({ label, value, options, onChange, className = "" }: SegmentProps<T>) {
  return (
    <div role="group" aria-label={label} className={`inline-flex max-w-full rounded-2xl bg-[var(--neutral-bg)] p-1 ${className}`}>
      {options.map(([key, text]) => (
        <button key={String(key)} type="button" aria-pressed={value === key} onClick={() => onChange(key)}
          className="min-h-11 flex-auto rounded-xl px-4 text-sm font-medium whitespace-nowrap text-[var(--neutral)] hover:text-brand aria-pressed:bg-card aria-pressed:text-brand aria-pressed:shadow-soft">{text}</button>
      ))}
    </div>
  );
}

type Moment = { icon: IconName; title: ReactNode; text: ReactNode };
/** What happened, oldest first. The last one stands out. */
export function Timeline({ items }: { items: Moment[] }) {
  return (
    <ol className="flex flex-col text-sm">
      {items.map((x, n) => (
        <li key={n} className="relative flex gap-4 pb-5 last:pb-0">
          {n < items.length - 1 ? <span aria-hidden="true" className="absolute bottom-0 left-[1.125rem] top-9 w-px bg-[var(--line)]" /> : null}
          <span className={`grid size-9 shrink-0 place-items-center rounded-full ${n === items.length - 1 ? "bg-brand text-on-brand" : "bg-wall text-rose"}`}><Icon name={x.icon} size={18} /></span>
          <span className="min-w-0 pt-0.5 break-words"><span className="block font-medium">{x.title}</span><span className="text-ink-2">{x.text}</span></span>
        </li>
      ))}
    </ol>
  );
}

/** A question that opens and closes. */
export function Fold({ title, children }: { title: ReactNode; children: ReactNode }) {
  return (
    <details className="rounded-2xl border border-line bg-card shadow-soft open:border-rose">
      <summary className="flex min-h-14 items-center justify-between gap-3 rounded-2xl px-5 py-3 font-medium hover:bg-subdued">{title}<span className="turn text-rose"><Icon name="down" /></span></summary>
      <div className="px-5 pb-5 text-ink-2">{children}</div>
    </details>
  );
}

/** A yes-or-no box with room to press. */
export function Check({ children, ...rest }: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <label className="flex min-h-12 items-start gap-3 rounded-xl border border-line p-3 text-sm hover:border-rose has-[:checked]:border-brand has-[:checked]:bg-subdued">
      <input type="checkbox" {...rest} /><span>{children}</span>
    </label>
  );
}

/** A button that opens the phone's photos. */
export function FilePick({ text, ...rest }: InputHTMLAttributes<HTMLInputElement> & { text: string }) {
  return (
    <label className="relative inline-flex min-h-12 cursor-pointer items-center gap-2 self-start rounded-xl border-2 border-dashed border-[var(--line-strong)] bg-subdued px-4 text-sm font-medium hover:border-rose hover:bg-wall has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-brand">
      <span className="text-rose"><Icon name="camera" /></span>{text}
      <input type="file" accept="image/jpeg,image/png,image/webp" {...rest} className="absolute inset-0 cursor-pointer opacity-0" />
    </label>
  );
}

type KpiProps = { label: string; value: string | number; icon?: IconName; tone?: Tone; help?: string; href?: string };
/** One number. With `href` the whole box is a link. */
export function Kpi({ label, value, icon, tone = "neutral", help, href }: KpiProps) {
  const box = "flex flex-col rounded-2xl border border-line bg-card p-4 shadow-soft";
  const inside = (
    <>
      <span className="flex items-center justify-between gap-2 text-sm text-ink-2">
        {label}
        {icon ? <span className="kpi-icon grid size-9 shrink-0 place-items-center rounded-xl" style={{ background: `var(--${tone}-bg)`, color: `var(--${tone})` }}><Icon name={icon} size={18} /></span> : null}
      </span>
      <span className="mt-auto pt-1 text-3xl font-semibold tabular-nums">{value}</span>
      {help ? <span className="mt-1 text-xs text-ink-2">{help}</span> : null}
    </>
  );
  return href ? <Link href={href} className={`${box} lift`}>{inside}</Link> : <div className={box}>{inside}</div>;
}

const boxRows: Record<number, string> = {
  3: "grid-cols-2 max-md:[&>:last-child]:col-span-2 md:grid-cols-3",
  5: "grid-cols-6 max-lg:*:col-span-2 max-lg:[&>:nth-child(n+4)]:col-span-3 max-sm:[&_.kpi-icon]:hidden lg:grid-cols-5",
  7: "grid-cols-2 max-md:[&>:last-child]:col-span-2 md:grid-cols-12 md:*:col-span-3 md:[&>:nth-child(n+5)]:col-span-4",
  9: "grid-cols-2 max-md:[&>:last-child]:col-span-2 md:grid-cols-3",
};

/** A row of number boxes. Every line is full: no box is left alone in a line. */
export function KpiRow({ children }: { children: ReactNode }) {
  return <div className={`grid gap-2 sm:gap-3 ${boxRows[Children.toArray(children).length] ?? "grid-cols-2 lg:grid-cols-4"}`}>{children}</div>;
}

/** The top of a staff page: its name, one line of help, and its main buttons. */
export function PageHead({ title, help, children }: { title: string; help?: string; children?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-3">
      <div className="min-w-0">
        <h1 className="font-display text-3xl leading-tight text-brand">{title}</h1>
        {help ? <p className="mt-1 max-w-2xl text-sm text-ink-2">{help}</p> : null}
      </div>
      {children ? <div className="no-print flex flex-wrap gap-2">{children}</div> : null}
    </div>
  );
}

/** Shown when something is finished. */
export function Done({ children }: { children: ReactNode }) {
  return (
    <div role="status" className="rise jaali flex flex-col items-center gap-4 overflow-hidden rounded-3xl border border-line bg-card px-5 py-12 text-center shadow-soft">
      <span className="grid size-16 place-items-center rounded-full bg-[var(--closed-bg)] text-[var(--closed)]"><Icon name="check" size={32} /></span>
      <p className="max-w-md">{children}</p>
    </div>
  );
}

/** One to five stars. Each star is a normal choice for keyboards and screen readers. */
export function StarRow({ name, required = false }: { name: string; required?: boolean }) {
  return (
    <span className="stars flex gap-1">
      {[1, 2, 3, 4, 5].map((n) => (
        <label key={n} className="relative grid size-12 place-items-center rounded-xl text-[var(--line-strong)] hover:bg-subdued has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-brand">
          <input type="radio" name={name} value={n} required={required} className="absolute inset-0 !m-0 !size-full cursor-pointer opacity-0" />
          <span className="sr-only">{n}</span><Icon name="star" size={32} />
        </label>
      ))}
    </span>
  );
}
export function Stars({ name, legend }: { name: string; legend: string }) {
  return <fieldset><legend className="mb-1 text-sm font-medium">{legend}</legend><StarRow name={name} required /></fieldset>;
}

/** Shown when a list has nothing in it. */
export function Empty({ icon, text, children }: { icon: IconName; text: string; children?: ReactNode }) {
  return (
    <div className="jaali flex flex-col items-center gap-3 rounded-2xl border border-dashed border-[var(--line-strong)] bg-card px-4 py-12 text-center text-sm text-ink-2">
      <span className="grid size-14 place-items-center rounded-full bg-wall text-rose"><Icon name={icon} size={24} /></span>
      <p>{text}</p>
      {children}
    </div>
  );
}

/** Grey boxes while a page loads. With `rows` it looks like a list. */
export function Loading({ text, rows = false }: { text: string; rows?: boolean }) {
  if (rows) return <div role="status" className="shine flex flex-col gap-2"><span className="sr-only">{text}</span>{[0, 1, 2].map((n) => <div key={n} className="h-18 rounded-2xl bg-[var(--neutral-bg)]" />)}</div>;
  return (
    <div role="status" className="flex flex-col gap-3">
      <span className="sr-only">{text}</span>
      <div aria-hidden="true" className="shine grid grid-cols-2 gap-3 lg:grid-cols-4">{[0, 1, 2, 3].map((n) => <div key={n} className="h-24 rounded-2xl bg-[var(--neutral-bg)]" />)}</div>
      <div aria-hidden="true" className="shine h-56 rounded-2xl bg-[var(--neutral-bg)]" />
    </div>
  );
}

export function Progress({ value, label }: { value: number; label: string }) {
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuenow={value}
      aria-valuemin={0}
      aria-valuemax={100}
      className="h-2 overflow-hidden rounded-full bg-[var(--neutral-bg)]"
    >
      <div className="h-full bg-brand" style={{ width: `${value}%` }} />
    </div>
  );
}

export const control = "min-h-11 rounded-xl border border-[var(--line-strong)] bg-card px-3.5 text-sm text-ink";

type FieldProps = { label: string; help?: string; error?: string; children: ReactNode };
export function Field({ label, help, error, children }: FieldProps) {
  return (
    <label className="flex flex-col gap-1.5 text-sm">
      <span className="font-medium">{label}</span>
      {children}
      {help ? <span className="text-ink-2">{help}</span> : null}
      {error ? <span className="text-[var(--delayed)]">{error}</span> : null}
    </label>
  );
}
