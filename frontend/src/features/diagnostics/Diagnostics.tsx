import { CATEGORY_LABELS, type BuildReport, type CheckResult, type PartLink } from "../../api/types";
import { Aside, Card, Method, UnverifiedBadge, VerdictBadge } from "../../components/verdict";
import { VERDICT_META, VERDICT_ORDER } from "../../components/verdictMeta";

interface Props {
  report: BuildReport | undefined;
  loading: boolean;
  error: string | undefined;
  empty: boolean;
}

export function Diagnostics({ report, loading, error, empty }: Props) {
  return (
    <Card surface="sheet" title="Compatibility" aside={loading && <Aside>Checking…</Aside>}>
      {empty ? (
        <p className="text-sm text-ink-soft">Choose parts and every check runs as you go.</p>
      ) : error ? (
        <p role="alert" className="text-sm text-err">{error}</p>
      ) : report ? (
        <Report report={report} />
      ) : null}
    </Card>
  );
}

export function Report({ report }: { report: BuildReport }) {
  return (
    <div className="space-y-6">
      <Summary report={report} />
      {VERDICT_ORDER.map((verdict) => {
        const results = report.results.filter((r) => r.verdict === verdict);
        if (!results.length) return null;
        return (
          <section key={verdict} aria-labelledby={`group-${verdict}`}>
            <h3
              id={`group-${verdict}`}
              className={`semiwide border-b-2 pb-1 text-sm font-bold ${VERDICT_META[verdict].text} ${VERDICT_META[verdict].rule}`}
            >
              {VERDICT_META[verdict].plural} ({results.length})
            </h3>
            <ul className="divide-y divide-rule">
              {results.map((result) => (
                <CheckItem key={result.check_id} result={result} />
              ))}
            </ul>
          </section>
        );
      })}
      {report.not_applicable.length > 0 && (
        <details className="border-t border-rule pt-3 text-sm text-ink-soft">
          <summary className="cursor-pointer font-semibold text-ink">
            {report.not_applicable.length} checks don't apply to this build
          </summary>
          <ul className="mt-2 list-disc space-y-1 pl-5">
            {report.not_applicable.map((s) => (
              <li key={s.check_id}>
                <span className="font-medium">{s.title}:</span> {s.reason}
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

function Summary({ report }: { report: BuildReport }) {
  const { error = 0, warning = 0, unknown = 0 } = report.counts;
  const [tone, heading, detail] = report.compatible
    ? ["text-pass", "Compatible", "Every check that applies to this build passed."]
    : error > 0
      ? ["text-err", "Not compatible", `${plural(error, "problem")} must be fixed.`]
      : [
          "text-warn",
          "Not confirmed yet",
          `No errors, but ${[warning && plural(warning, "warning"), unknown && plural(unknown, "unknown")]
            .filter(Boolean)
            .join(" and ")} still need a look.`,
        ];
  return (
    <div role="status" className="flex flex-wrap items-center gap-x-5 gap-y-2">
      <p key={heading} className={`stamp wide text-2xl font-extrabold leading-tight ${tone}`}>
        {heading}
      </p>
      <p className="max-w-xs text-sm text-ink-soft">{detail}</p>
    </div>
  );
}

function plural(n: number, word: string): string {
  return `${n} ${word}${n === 1 ? "" : "s"}`;
}

export function CheckItem({ result }: { result: CheckResult }) {
  const missingParts = result.missing_parts ?? [];
  const missingChoices = result.missing_choices ?? [];
  const missingFields = result.missing_fields ?? [];
  return (
    <li className="py-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-semibold">{result.title}</span>
        <VerdictBadge verdict={result.verdict} />
      </div>
      <p className="mt-1 max-w-prose break-words text-sm">{result.message}</p>
      {result.math && <Method>{result.math}</Method>}
      {missingParts.length > 0 && (
        <p className="mt-2 text-xs text-ink-soft">
          Choose: {missingParts.map((c) => CATEGORY_LABELS[c]).join(", ")}
        </p>
      )}
      {missingChoices.length > 0 && (
        <p className="mt-2 text-xs text-ink-soft">Still to decide: {missingChoices.join(", ").replaceAll("_", " ")}</p>
      )}
      {missingFields.length > 0 && (
        <p className="mt-2 text-xs text-ink-soft">
          Not published by the maker: <span className="font-semibold text-ink">{missingFields.join(", ")}</span>
        </p>
      )}
      {(result.links ?? []).length > 0 && <Sources links={result.links ?? []} />}
    </li>
  );
}

function Sources({ links }: { links: PartLink[] }) {
  return (
    <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-soft">
      {links.map((link) => (
        <li key={link.slug} className="flex items-center gap-1.5">
          <a href={link.spec_source_url} target="_blank" rel="noreferrer" className="underline hover:text-ink">
            {CATEGORY_LABELS[link.category]} source
          </a>
          {link.manual_url && (
            <a href={link.manual_url} target="_blank" rel="noreferrer" className="underline hover:text-ink">
              manual
            </a>
          )}
          {link.spec_status === "unverified" && <UnverifiedBadge />}
        </li>
      ))}
    </ul>
  );
}
