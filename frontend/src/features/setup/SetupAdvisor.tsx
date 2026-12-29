import { useState } from "react";

import { api } from "../../api/client";
import { WORKLOADS, type AdviceIn, type SetupAdvice, type Workload } from "../../api/types";
import { useApi } from "../../api/useApi";
import { Card, Method, VerdictBadge } from "../../components/verdict";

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
    <Card title="Setup advisor" aside={loading && <span className="text-xs text-stone-500">Working…</span>}>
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

      <div className="mt-5">
        {!key ? (
          <p className="text-sm text-stone-600">Choose parts to get PSU, UPS and airflow advice.</p>
        ) : error ? (
          <p role="alert" className="text-sm text-red-700">{error}</p>
        ) : data ? (
          <AdviceView advice={data} />
        ) : null}
      </div>
    </Card>
  );
}

const inputClass =
  "mt-1 w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200";

function Field({ label, htmlFor, children }: { label: string; htmlFor: string; children: React.ReactNode }) {
  return (
    <div>
      <label htmlFor={htmlFor} className="text-sm font-medium text-stone-700">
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
    <div className="space-y-5">
      <Section title="Power supply" verdict={power.verdict} message={power.message}>
        {power.method && <Method>{power.method}</Method>}
        {(power.notes ?? []).map((note) => (
          <p key={note} className="mt-2 text-sm text-amber-900">{note}</p>
        ))}
      </Section>

      <Section title="UPS" verdict={ups.verdict} message={ups.message}>
        {ups.method && <Method>{ups.method}</Method>}
        {ups.waveform && <p className="mt-2 text-sm text-stone-600">{ups.waveform}</p>}
      </Section>

      <div>
        <h3 className="text-sm font-semibold text-stone-800">Airflow and cooling</h3>
        <ul className="mt-2 space-y-2">
          {airflow.map((item) => (
            <li key={item.topic} className="flex gap-2 text-sm">
              <VerdictBadge verdict={item.verdict} />
              <span className="min-w-0 break-words">
                <span className="font-medium">{item.topic}:</span> {item.message}
              </span>
            </li>
          ))}
        </ul>
      </div>

      <div>
        <h3 className="text-sm font-semibold text-stone-800">
          Workload guide{workload.workload ? `: ${workload.workload}` : ""}
        </h3>
        {workload.message ? (
          <p className="mt-1 text-sm text-stone-600">{workload.message}</p>
        ) : (
          <>
            <p className="mt-1 text-xs text-stone-500">{workload.label}</p>
            <ul className="mt-2 space-y-2">
              {(workload.lines ?? []).map((line) => (
                <li key={line.what} className="flex gap-2 text-sm">
                  <VerdictBadge verdict={line.verdict} />
                  <span>
                    <span className="font-medium">{line.what}:</span> {line.message}
                  </span>
                </li>
              ))}
            </ul>
            {workload.balance && <p className="mt-2 text-sm text-amber-900">{workload.balance}</p>}
            <p className="mt-2 text-xs text-stone-500">
              Independent reviews:{" "}
              {(workload.reviews ?? []).map((url, i) => (
                <span key={url}>
                  {i > 0 && " · "}
                  <a href={url} target="_blank" rel="noreferrer" className="underline hover:text-stone-800">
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
        <h3 className="text-sm font-semibold text-stone-800">{title}</h3>
        <VerdictBadge verdict={verdict} />
      </div>
      <p className="mt-1 text-sm text-stone-700">{message}</p>
      {children}
    </div>
  );
}
