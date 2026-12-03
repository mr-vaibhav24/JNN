import Link from "next/link";
import type { ButtonHTMLAttributes, ReactNode } from "react";
import { Icon, type IconName } from "../icon";

export type Tone = "neutral" | "todo" | "progress" | "approval" | "closed" | "delayed";

export function Badge({ tone = "neutral", children }: { tone?: Tone; children: ReactNode }) {
  return (
    <span
      className="inline-block whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-medium"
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
  primary: "bg-brand text-on-brand",
  secondary: "border border-line bg-card text-ink hover:bg-subdued",
  danger: "bg-[var(--delayed-bg)] text-[var(--delayed)]",
};
export function Button({ kind = "secondary", loading = false, loadingLabel = "Please wait…", children, className = "", ...rest }: ButtonProps) {
  return (
    <button
      type="button"
      {...rest}
      disabled={loading || rest.disabled}
      aria-busy={loading}
      className={`min-h-10 rounded-lg px-4 text-sm font-medium disabled:opacity-50 ${kinds[kind]} ${className}`}
    >
      {loading ? loadingLabel : children}
    </button>
  );
}

export function Card({ title, children }: { title?: string; children: ReactNode }) {
  return (
    <section className="rounded-xl border border-line bg-card p-5 shadow-xs">
      {title ? <h2 className="mb-3 font-semibold">{title}</h2> : null}
      {children}
    </section>
  );
}

type KpiProps = { label: string; value: string | number; icon?: IconName; tone?: Tone; help?: string; href?: string };
/** One number. With `href` the whole box is a link. */
export function Kpi({ label, value, icon, tone = "neutral", help, href }: KpiProps) {
  const box = "flex flex-col rounded-xl border border-line bg-card p-4 shadow-xs";
  const inside = (
    <>
      <span className="flex items-center justify-between gap-2 text-sm text-ink-2">
        {label}
        {icon ? <span className="grid size-8 place-items-center rounded-lg" style={{ background: `var(--${tone}-bg)`, color: `var(--${tone})` }}><Icon name={icon} size={18} /></span> : null}
      </span>
      <span className="mt-1 text-2xl font-semibold tabular-nums">{value}</span>
      {help ? <span className="mt-1 text-xs text-ink-2">{help}</span> : null}
    </>
  );
  return href ? <Link href={href} className={`${box} hover:-translate-y-0.5 hover:shadow-md`}>{inside}</Link> : <div className={box}>{inside}</div>;
}

/** The top of a staff page: its name, one line of help, and its main buttons. */
export function PageHead({ title, help, children }: { title: string; help?: string; children?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-3">
      <div className="min-w-0">
        <h1 className="text-2xl font-semibold">{title}</h1>
        {help ? <p className="mt-1 max-w-2xl text-sm text-ink-2">{help}</p> : null}
      </div>
      {children ? <div className="no-print flex flex-wrap gap-2">{children}</div> : null}
    </div>
  );
}

/** Shown when a list has nothing in it. */
export function Empty({ icon, text, children }: { icon: IconName; text: string; children?: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-xl border border-dashed border-[var(--line-strong)] bg-card px-4 py-10 text-center text-sm text-ink-2">
      <span className="grid size-12 place-items-center rounded-full bg-[var(--neutral-bg)]"><Icon name={icon} size={24} /></span>
      <p>{text}</p>
      {children}
    </div>
  );
}

/** Grey boxes while a page loads. */
export function Loading({ text }: { text: string }) {
  return (
    <div role="status" className="flex flex-col gap-3">
      <span className="sr-only">{text}</span>
      <div aria-hidden="true" className="shine grid grid-cols-2 gap-3 lg:grid-cols-4">{[0, 1, 2, 3].map((n) => <div key={n} className="h-24 rounded-xl bg-[var(--neutral-bg)]" />)}</div>
      <div aria-hidden="true" className="shine h-56 rounded-xl bg-[var(--neutral-bg)]" />
    </div>
  );
}

/** The same table look on every page. */
export function Table({ label, head, children }: { label: string; head: string[]; children: ReactNode }) {
  return (
    <div className="overflow-x-auto rounded-xl border border-line bg-card shadow-xs" tabIndex={0} role="region" aria-label={label}>
      <table className="w-full text-left text-sm">
        <thead className="bg-subdued text-ink-2"><tr>{head.map((h, n) => <th key={n} scope="col" className="whitespace-nowrap px-4 py-3 font-medium">{h}</th>)}</tr></thead>
        <tbody>{children}</tbody>
      </table>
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

export const control = "min-h-10 rounded-lg border border-[var(--line-strong)] bg-card px-3 text-sm text-ink";

type FieldProps = { label: string; help?: string; error?: string; children: ReactNode };
export function Field({ label, help, error, children }: FieldProps) {
  return (
    <label className="flex flex-col gap-1 text-sm">
      <span className="font-medium">{label}</span>
      {children}
      {help ? <span className="text-ink-2">{help}</span> : null}
      {error ? <span className="text-[var(--delayed)]">{error}</span> : null}
    </label>
  );
}
