import type { Verdict } from "../api/types";
import { VERDICT_META } from "./verdictMeta";

export function VerdictBadge({ verdict }: { verdict: Verdict }) {
  const meta = VERDICT_META[verdict];
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-semibold ring-1 ring-inset ${meta.badge}`}
    >
      <span aria-hidden="true">{meta.icon}</span>
      {meta.label}
    </span>
  );
}

export function UnverifiedBadge() {
  return (
    <span
      title="Specs typed in from the maker's page but not yet hand-checked by a person"
      className="inline-flex items-center rounded-full bg-amber-50 px-2 py-0.5 text-xs font-medium text-amber-800 ring-1 ring-inset ring-amber-300"
    >
      Unverified specs
    </span>
  );
}

export function Card({ title, children, aside }: { title: string; children: React.ReactNode; aside?: React.ReactNode }) {
  return (
    <section className="rounded-xl border border-stone-200 bg-white p-5 shadow-sm">
      <div className="mb-4 flex items-baseline justify-between gap-3">
        <h2 className="text-base font-semibold tracking-tight">{title}</h2>
        {aside}
      </div>
      {children}
    </section>
  );
}

export function Method({ children }: { children: React.ReactNode }) {
  return (
    <p className="mt-2 rounded-md bg-stone-100 px-3 py-2 font-mono text-xs leading-relaxed text-stone-700">
      {children}
    </p>
  );
}
