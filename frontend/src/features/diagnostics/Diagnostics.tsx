import { CATEGORY_LABELS, type BuildReport, type CheckResult, type PartLink } from "../../api/types";
import { Card, Method, UnverifiedBadge, VerdictBadge } from "../../components/verdict";
import { VERDICT_META, VERDICT_ORDER } from "../../components/verdictMeta";

interface Props {
  report: BuildReport | undefined;
  loading: boolean;
  error: string | undefined;
  empty: boolean;
}

export function Diagnostics({ report, loading, error, empty }: Props) {
  return (
    <Card title="Compatibility" aside={loading && <span className="text-xs text-stone-500">Checking…</span>}>
      {empty ? (
        <p className="text-sm text-stone-600">Choose parts on the left and every check runs as you go.</p>
      ) : error ? (
        <p role="alert" className="text-sm text-red-700">{error}</p>
      ) : report ? (
        <Report report={report} />
      ) : null}
    </Card>
  );
}

export function Report({ report }: { report: BuildReport }) {
  return (
    <div className="space-y-5">
      <Summary report={report} />
      {VERDICT_ORDER.map((verdict) => {
        const results = report.results.filter((r) => r.verdict === verdict);
        if (!results.length) return null;
        return (
          <section key={verdict} aria-labelledby={`group-${verdict}`}>
            <h3 id={`group-${verdict}`} className="mb-2 text-sm font-semibold text-stone-700">
              {VERDICT_META[verdict].plural} ({results.length})
            </h3>
            <ul className="space-y-2">
              {results.map((result) => (
                <CheckItem key={result.check_id} result={result} />
              ))}
            </ul>
          </section>
        );
      })}
      {report.not_applicable.length > 0 && (
        <details className="text-sm text-stone-600">
          <summary className="cursor-pointer font-medium">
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
    ? ["bg-emerald-50 text-emerald-900 ring-emerald-200", "Compatible", "Every check that applies to this build passed."]
    : error > 0
      ? ["bg-red-50 text-red-900 ring-red-200", "Not compatible", `${plural(error, "problem")} must be fixed.`]
      : [
          "bg-amber-50 text-amber-900 ring-amber-200",
          "Not confirmed yet",
          `No errors, but ${[warning && plural(warning, "warning"), unknown && plural(unknown, "unknown")]
            .filter(Boolean)
            .join(" and ")} still need a look.`,
        ];
  return (
    <div role="status" className={`rounded-lg px-4 py-3 ring-1 ring-inset ${tone}`}>
      <p className="text-lg font-semibold">{heading}</p>
      <p className="text-sm">{detail}</p>
    </div>
  );
}

function plural(n: number, word: string): string {
  return `${n} ${word}${n === 1 ? "" : "s"}`;
}

function CheckItem({ result }: { result: CheckResult }) {
  const missingParts = result.missing_parts ?? [];
  const missingChoices = result.missing_choices ?? [];
  const missingFields = result.missing_fields ?? [];
  return (
    <li className={`rounded-lg border border-l-4 border-stone-200 bg-white px-4 py-3 ${VERDICT_META[result.verdict].border}`}>
      <div className="flex flex-wrap items-center gap-2">
        <VerdictBadge verdict={result.verdict} />
        <span className="text-sm font-semibold">{result.title}</span>
      </div>
      <p className="mt-1 break-words text-sm text-stone-700">{result.message}</p>
      {result.math && <Method>{result.math}</Method>}
      {missingParts.length > 0 && (
        <p className="mt-1 text-xs text-stone-600">
          Choose: {missingParts.map((c) => CATEGORY_LABELS[c]).join(", ")}
        </p>
      )}
      {missingChoices.length > 0 && (
        <p className="mt-1 text-xs text-stone-600">Still to decide: {missingChoices.join(", ").replaceAll("_", " ")}</p>
      )}
      {missingFields.length > 0 && (
        <p className="mt-1 text-xs text-stone-600">
          Not published by the maker: <span className="font-mono">{missingFields.join(", ")}</span>
        </p>
      )}
      {(result.links ?? []).length > 0 && <Sources links={result.links ?? []} />}
    </li>
  );
}

function Sources({ links }: { links: PartLink[] }) {
  return (
    <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-stone-500">
      {links.map((link) => (
        <li key={link.slug} className="flex items-center gap-1.5">
          <a href={link.spec_source_url} target="_blank" rel="noreferrer" className="underline hover:text-stone-800">
            {CATEGORY_LABELS[link.category]} source
          </a>
          {link.manual_url && (
            <a href={link.manual_url} target="_blank" rel="noreferrer" className="underline hover:text-stone-800">
              manual
            </a>
          )}
          {link.spec_status === "unverified" && <UnverifiedBadge />}
        </li>
      ))}
    </ul>
  );
}
