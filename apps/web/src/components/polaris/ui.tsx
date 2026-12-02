import type { ButtonHTMLAttributes, ReactNode } from "react";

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
};
const kinds = {
  primary: "bg-brand text-on-brand",
  secondary: "border border-line bg-card text-ink hover:bg-subdued",
  danger: "bg-[var(--delayed-bg)] text-[var(--delayed)]",
};
export function Button({ kind = "secondary", loading = false, children, className = "", ...rest }: ButtonProps) {
  return (
    <button
      type="button"
      {...rest}
      disabled={loading || rest.disabled}
      aria-busy={loading}
      className={`min-h-10 rounded-lg px-4 text-sm font-medium disabled:opacity-50 ${kinds[kind]} ${className}`}
    >
      {loading ? "Please wait…" : children}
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

export function Kpi({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-xl border border-line bg-card p-4">
      <p className="text-sm text-ink-2">{label}</p>
      <p className="mt-1 text-2xl font-semibold tabular-nums">{value}</p>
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

type TableProps = { label: string; head: string[]; rows: { key: string; cells: ReactNode[] }[] };
export function IndexTable({ label, head, rows }: TableProps) {
  return (
    <div className="overflow-x-auto rounded-xl border border-line bg-card" tabIndex={0} role="region" aria-label={label}>
      <table className="w-full text-left text-sm">
        <thead className="bg-subdued text-ink-2">
          <tr>{head.map((h) => <th key={h} scope="col" className="px-4 py-2 font-medium">{h}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.key} className="border-t border-line">
              {r.cells.map((c, i) => <td key={i} className="px-4 py-3">{c}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
