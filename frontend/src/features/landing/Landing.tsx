import { lazy, Suspense } from "react";
import { Link } from "react-router-dom";

import { api } from "../../api/client";
import type { Part, PartChoice, Preset } from "../../api/types";
import { useApi } from "../../api/useApi";
import { CheckItem } from "../diagnostics/Diagnostics";

// The board brings in the animation library, so only the landing page loads it.
const PartsBoard = lazy(() => import("./PartsBoard").then((m) => ({ default: m.PartsBoard })));

const fetchPresets = () => api.presets();
const fetchReport = (key: string) => api.analyze(JSON.parse(key) as PartChoice);

export function Landing({ parts }: { parts: Part[] }) {
  const presets = useApi("presets", fetchPresets);
  const preset = presets.data?.presets[0];
  const report = useApi(preset ? JSON.stringify(choiceOf(preset)) : null, fetchReport);
  const checks = report.data ? report.data.results.length + report.data.not_applicable.length : null;
  const verified = parts.filter((p) => p.spec_status === "verified").length;
  // A check with worked maths shows what RigCraft does best; the PSU one is the richest.
  const example =
    report.data?.results.find((r) => r.check_id === "psu-wattage") ?? report.data?.results.find((r) => r.math);

  return (
    <div className="space-y-16 pb-6 sm:space-y-24">
      <section className="grid grid-cols-[minmax(0,1fr)] items-center gap-10 pt-4 lg:grid-cols-[minmax(0,6fr)_minmax(0,5fr)] lg:pt-10">
        <div>
          <h1 className="wide text-[2.5rem] font-extrabold leading-[0.95] tracking-tight sm:text-6xl xl:text-7xl">
            Check every part before you buy it.
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-relaxed text-ink-soft">
            RigCraft checks that your parts fit and work together, using the specs each maker publishes. Every
            verdict shows its maths and links to where the numbers came from.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link to="/build" className="btn btn-lg">
              Start a build
            </Link>
            <Link to="/choose" className="btn-plain btn-lg">
              Recommend a build for me
            </Link>
          </div>
        </div>
        <div className="border-l-4 border-signal bg-tray py-4">
          <Suspense fallback={<div className="aspect-[3/2] w-full" />}>
            <PartsBoard />
          </Suspense>
          <p className="px-5 pt-2 text-sm text-ink-soft">
            Each line is a check between two parts: sockets, memory, sizes, lengths and power.
          </p>
        </div>
      </section>

      <section aria-labelledby="facts" className="border-y border-rule py-8">
        <h2 id="facts" className="sr-only">
          The catalog
        </h2>
        <dl className="grid grid-cols-[minmax(0,1fr)] gap-8 sm:grid-cols-3">
          <Fact value={String(parts.length)} label="parts in the catalog" />
          <Fact value={String(verified)} label="checked by hand against the maker's page" />
          {checks !== null && <Fact value={String(checks)} label="compatibility checks on every build" />}
        </dl>
      </section>

      <section aria-labelledby="ways" className="space-y-6">
        <h2 id="ways" className="wide text-2xl font-bold sm:text-3xl">
          Three ways in
        </h2>
        <ul className="divide-y divide-rule border-t-2 border-signal">
          <Way
            to="/build"
            title="Spec sheet builder"
            action="Open the builder"
            text="Pick each part yourself. Every check runs as you choose, with the maths and the maker's spec page behind each verdict, plus PSU, UPS and airflow advice."
          />
          <Way
            to="/choose"
            title="Recommended build"
            action="Answer the questions"
            text="Tell RigCraft what the PC is for and what you prefer. It picks a whole build from the catalog, says why it chose each part, and opens it in the builder."
          />
          <Way
            title="3D build view"
            action="Planned for after launch"
            text="See your chosen parts inside a generic case, as an illustration rather than a fit check, with a step-by-step assembly guide."
          />
        </ul>
      </section>

      {example && preset && (
        <section aria-labelledby="example" className="grid grid-cols-[minmax(0,1fr)] gap-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
          <div>
            <h2 id="example" className="wide text-2xl font-bold sm:text-3xl">
              A real check
            </h2>
            <p className="mt-3 max-w-md text-ink-soft">
              This is the {example.title} check, run just now on the starter build {preset.name}. No
              hidden scores: the numbers and their sources are on the page.
            </p>
          </div>
          <div className="sheet">
            <ul>
              <CheckItem result={example} />
            </ul>
          </div>
        </section>
      )}
    </div>
  );
}

function choiceOf(preset: Preset): PartChoice {
  return {
    part_slugs: preset.part_slugs,
    radiator_position: preset.radiator_position ?? null,
    stock_cooler: preset.stock_cooler ?? false,
  };
}

function Fact({ value, label }: { value: string; label: string }) {
  return (
    <div className="flex flex-col-reverse">
      <dt className="mt-1 text-sm text-ink-soft">{label}</dt>
      <dd className="wide text-5xl font-extrabold text-signal">{value}</dd>
    </div>
  );
}

function Way({ to, title, text, action }: { to?: string; title: string; text: string; action: string }) {
  return (
    <li className="grid grid-cols-[minmax(0,1fr)] gap-x-8 gap-y-2 py-6 md:grid-cols-[16rem_minmax(0,1fr)_auto] md:items-baseline">
      <h3 className="wide text-xl font-bold">{title}</h3>
      <p className="max-w-prose text-ink-soft">{text}</p>
      {to ? (
        <Link to={to} className="font-semibold text-signal underline-offset-4 hover:underline">
          {action}
        </Link>
      ) : (
        <span className="text-sm text-ink-soft">{action}</span>
      )}
    </li>
  );
}
