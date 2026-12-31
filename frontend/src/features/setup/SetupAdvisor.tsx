import { useState } from "react";

import { api } from "../../api/client";
import { WORKLOADS, type AdviceIn, type SetupAdvice, type Workload } from "../../api/types";
import { useApi } from "../../api/useApi";
import { Aside, Card, Method, VerdictBadge } from "../../components/verdict";

// Same defaults as the backend (DEFAULT_UPS_POWER_FACTOR / DEFAULT_UPS_RUNTIME_MARGIN).
const DEFAULT_POWER_FACTOR = 0.6;
const DEFAULT_RUNTIME_MARGIN = 1.25;

const fetchAdvice = (key: string) => api.advise(JSON.parse(key) as AdviceIn);

interface Props {
  input: Omit<AdviceIn, "monitor_w" | "ups_power_factor" | "ups_runtime_margin">;
  onWorkload: (workload: Workload | null) => void;
}

export function SetupAdvisor({ input, onWorkload }: Props) {
  const [monitorW, setMonitorW] = useState("");
  const [powerFactor, setPowerFactor] = useState(String(DEFAULT_POWER_FACTOR));
  const [margin, setMargin] = useState(String(DEFAULT_RUNTIME_MARGIN));

  const monitor = parseWhole(monitorW);
  const pf = parseNumber(powerFactor, DEFAULT_POWER_FACTOR);
  const rm = parseNumber(margin, DEFAULT_RUNTIME_MARGIN);
  const key = input.part_slugs.length
    ? JSON.stringify({ ...input, monitor_w: monitor, ups_power_factor: pf, ups_runtime_margin: rm })
    : null;
  const { data, error, loading } = useApi(key, fetchAdvice);

  return (
    <Card surface="sheet" title="Setup advisor" aside={loading && <Aside>Working…</Aside>}>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="What is the PC mainly for?" htmlFor="workload">
          <select
            id="workload"
            value={input.workload ?? ""}
            onChange={(e) => onWorkload((e.target.value || null) as Workload | null)}
            className={inputClass}
          >
            <option value="">Choose…</option>
            {Object.entries(WORKLOADS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Monitor power (W), from its label" htmlFor="monitor-w">
          <input
            id="monitor-w"
            inputMode="numeric"
            placeholder="e.g. 30"
            value={monitorW}
            onChange={(e) => setMonitorW(e.target.value)}
            className={inputClass}
          />
        </Field>
        <Field label="UPS power factor" htmlFor="ups-pf">
          <input id="ups-pf" inputMode="decimal" value={powerFactor} onChange={(e) => setPowerFactor(e.target.value)} className={inputClass} />
        </Field>
        <Field label="UPS margin" htmlFor="ups-margin">
          <input id="ups-margin" inputMode="decimal" value={margin} onChange={(e) => setMargin(e.target.value)} className={inputClass} />
        </Field>
      </div>

      <div className="mt-6 border-t border-rule pt-5">
        {!key ? (
          <p className="text-sm text-ink-soft">Choose parts to get PSU, UPS and airflow advice.</p>
        ) : error ? (
          <p role="alert" className="text-sm text-err">{error}</p>
        ) : data ? (
          <AdviceView advice={data} />
        ) : null}
      </div>
    </Card>
  );
}

const inputClass = "field mt-1";

function Field({ label, htmlFor, children }: { label: string; htmlFor: string; children: React.ReactNode }) {
  return (
    <div>
      <label htmlFor={htmlFor} className="text-sm font-semibold">
        {label}
      </label>
      {children}
    </div>
  );
}

/** A whole number of watts, or null (so the backend says it's missing rather than guessing). */
function parseWhole(text: string): number | null {
  const value = Number(text.trim());
  return text.trim() && Number.isInteger(value) && value >= 0 && value <= 1000 ? value : null;
}

function parseNumber(text: string, fallback: number): number {
  const value = Number(text.trim());
  return text.trim() && Number.isFinite(value) ? value : fallback;
}

export function AdviceView({ advice }: { advice: SetupAdvice }) {
  const { power, ups, airflow, workload } = advice;
  return (
    <div className="space-y-6">
      <Section title="Power supply" verdict={power.verdict} message={power.message}>
        {power.method && <Method>{power.method}</Method>}
        {(power.notes ?? []).map((note) => (
          <p key={note} className="mt-2 max-w-prose text-sm text-warn">{note}</p>
        ))}
      </Section>

      <Section title="UPS" verdict={ups.verdict} message={ups.message}>
        {ups.method && <Method>{ups.method}</Method>}
        {ups.waveform && <p className="mt-2 max-w-prose text-sm text-ink-soft">{ups.waveform}</p>}
      </Section>

      <div>
        <h3 className="semiwide font-bold">Airflow and cooling</h3>
        <ul className="mt-2 divide-y divide-rule">
          {airflow.map((item) => (
            <li key={item.topic} className="flex items-start justify-between gap-3 py-2 text-sm">
              <span className="min-w-0 max-w-prose break-words">
                <span className="font-semibold">{item.topic}:</span> {item.message}
              </span>
              <VerdictBadge verdict={item.verdict} />
            </li>
          ))}
        </ul>
      </div>

      <div>
        <h3 className="semiwide font-bold">
          Workload guide{workload.workload ? `: ${workload.workload}` : ""}
        </h3>
        {workload.message ? (
          <p className="mt-1 text-sm text-ink-soft">{workload.message}</p>
        ) : (
          <>
            <p className="mt-1 text-xs text-ink-soft">{workload.label}</p>
            <ul className="mt-2 divide-y divide-rule">
              {(workload.lines ?? []).map((line) => (
                <li key={line.what} className="flex items-start justify-between gap-3 py-2 text-sm">
                  <span className="min-w-0 max-w-prose">
                    <span className="font-semibold">{line.what}:</span> {line.message}
                  </span>
                  <VerdictBadge verdict={line.verdict} />
                </li>
              ))}
            </ul>
            {workload.balance && <p className="mt-2 max-w-prose text-sm text-warn">{workload.balance}</p>}
            <p className="mt-2 text-xs text-ink-soft">
              Independent reviews:{" "}
              {(workload.reviews ?? []).map((url, i) => (
                <span key={url}>
                  {i > 0 && ", "}
                  <a href={url} target="_blank" rel="noreferrer" className="underline hover:text-ink">
                    {reviewName(url)}
                  </a>
                </span>
              ))}
            </p>
          </>
        )}
      </div>
    </div>
  );
}

const REVIEW_NAMES: Record<string, string> = {
  "techpowerup.com": "TechPowerUp",
  "gamersnexus.net": "Gamers Nexus",
};

/** A readable name for a review site link; YouTube channels by their handle. */
function reviewName(url: string): string {
  const { hostname, pathname } = new URL(url);
  const host = hostname.replace(/^www\./, "");
  if (host === "youtube.com" && pathname.toLowerCase().includes("hardwareunboxed")) return "Hardware Unboxed";
  return REVIEW_NAMES[host] ?? host;
}

function Section({ title, verdict, message, children }: { title: string; verdict: SetupAdvice["power"]["verdict"]; message: string; children?: React.ReactNode }) {
  return (
    <div>
      <div className="flex items-center gap-2">
        <h3 className="semiwide font-bold">{title}</h3>
        <VerdictBadge verdict={verdict} />
      </div>
      <p className="mt-1 max-w-prose text-sm">{message}</p>
      {children}
    </div>
  );
}
