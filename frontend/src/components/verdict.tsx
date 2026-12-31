import type { Verdict } from "../api/types";
import { calcLines } from "./calc";
import { VERDICT_META } from "./verdictMeta";

export function VerdictBadge({ verdict }: { verdict: Verdict }) {
  const meta = VERDICT_META[verdict];
  return (
    <span className={`mark ${meta.text}`}>
      <span aria-hidden="true">{meta.icon}</span>
      {meta.label}
    </span>
  );
}

export function UnverifiedBadge() {
  return (
    <span
      title="Specs typed in from the maker's page but not yet hand-checked by a person"
      className="inline-flex items-center gap-1 text-xs font-medium text-warn before:size-1.5 before:rounded-full before:border before:border-current before:content-['']"
    >
      Unverified specs
    </span>
  );
}

/**
 * A surface on the bench. "tray" holds things you pick; "sheet" holds what RigCraft found.
 */
export function Card({
  title,
  children,
  aside,
  surface = "tray",
}: {
  title: string;
  children: React.ReactNode;
  aside?: React.ReactNode;
  surface?: "tray" | "sheet";
}) {
  return (
    <section className={surface}>
      <div className="mb-4 flex items-baseline justify-between gap-3">
        <h2 className="wide text-lg font-bold leading-tight">{title}</h2>
        {aside}
      </div>
      {children}
    </section>
  );
}

/** Quiet status text beside a surface's heading, such as "Checking…". */
export function Aside({ children }: { children: React.ReactNode }) {
  return <span className="text-xs text-ink-soft">{children}</span>;
}

/**
 * The worked maths behind a verdict, set as a calculation. The backend sends one string
 * with steps split by "; " or sentences; each step with " = " puts its result in a column.
 */
export function Method({ children }: { children: string }) {
  return (
    <div className="calc" role="group" aria-label="How this was worked out">
      {calcLines(children).map((line, i) =>
        line.result ? (
          <p key={i} className="calc-line">
            <span className="calc-expr">{line.expr}</span>
            <span className="calc-result">= {line.result}</span>
          </p>
        ) : (
          <p key={i} className="calc-note">
            {line.expr}
          </p>
        ),
      )}
    </div>
  );
}
