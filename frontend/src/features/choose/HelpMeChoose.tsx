import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { api, ApiError } from "../../api/client";
import {
  CATEGORY_LABELS,
  USE_CASES,
  type CaseSize,
  type Cooling,
  type CpuBrand,
  type GpuBrand,
  type Level,
  type Part,
  type Recommendation,
  type RecommendIn,
  type UseCase,
} from "../../api/types";
import { Card, UnverifiedBadge } from "../../components/verdict";
import { selectionFrom } from "../builder/selection";

type Options<T extends string> = [T, string][];

const LEVELS: Options<Level> = [
  ["entry", "Entry: does the job"],
  ["mid", "Mid-range: comfortable"],
  ["high", "High-end: as much as the catalog has"],
];
const CPU_BRANDS: Options<CpuBrand> = [
  ["any", "No preference"],
  ["amd", "AMD"],
  ["intel", "Intel"],
];
const GPU_BRANDS: Options<GpuBrand> = [
  ["any", "No preference"],
  ["nvidia", "NVIDIA"],
  ["amd", "AMD Radeon"],
  ["intel", "Intel Arc"],
];
const CASE_SIZES: Options<CaseSize> = [
  ["any", "No preference"],
  ["mid_tower", "Mid tower (full ATX)"],
  ["compact", "Compact (Micro-ATX)"],
  ["small", "Small (Mini-ITX)"],
];
const COOLING: Options<Cooling> = [
  ["any", "No preference"],
  ["stock", "The cooler in the CPU box"],
  ["air", "An air cooler"],
  ["liquid", "A liquid (AIO) cooler"],
];
const STORAGE: Options<string> = [
  ["500", "500 GB"],
  ["1000", "1 TB"],
  ["2000", "2 TB"],
];

const START: RecommendIn = {
  use_case: "gaming_1440p",
  level: "mid",
  cpu_brand: "any",
  gpu_brand: "any",
  case_size: "any",
  cooling: "any",
  storage_gb: 1000,
};

export function HelpMeChoose({ parts }: { parts: Part[] }) {
  const [answers, setAnswers] = useState(START);
  const [result, setResult] = useState<Recommendation | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  const set = <K extends keyof RecommendIn>(key: K, value: RecommendIn[K]) => {
    setAnswers((a) => ({ ...a, [key]: value }));
    setResult(null);
  };

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      setResult(await api.recommend(answers));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  function openInBuilder(rec: Recommendation) {
    const bySlug = new Map(parts.map((p) => [p.slug, p]));
    const selection = selectionFrom(rec.part_slugs, bySlug, {
      radiatorPosition: rec.radiator_position,
      workload: rec.workload,
      stockCooler: rec.stock_cooler,
    });
    navigate("/", { state: { selection } });
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
      <Card title="Help me choose">
        <p className="mb-4 text-sm text-stone-600">
          Answer a few questions and RigCraft picks a whole build from its catalog, checked part by part. It asks
          about use and taste, not money: there are no prices yet.
        </p>
        <form onSubmit={submit} className="space-y-4">
          <Choice
            name="use_case"
            legend="What is the PC mainly for?"
            options={Object.entries(USE_CASES) as Options<UseCase>}
            value={answers.use_case}
            onChange={(v) => set("use_case", v)}
          />
          <Choice name="level" legend="How much performance?" options={LEVELS} value={answers.level} onChange={(v) => set("level", v)} />
          <Choice name="cpu_brand" legend="CPU brand" options={CPU_BRANDS} value={answers.cpu_brand} onChange={(v) => set("cpu_brand", v)} />
          <Choice name="gpu_brand" legend="Graphics card brand" options={GPU_BRANDS} value={answers.gpu_brand} onChange={(v) => set("gpu_brand", v)} />
          <Choice name="case_size" legend="Case size" options={CASE_SIZES} value={answers.case_size} onChange={(v) => set("case_size", v)} />
          <Choice name="cooling" legend="CPU cooling" options={COOLING} value={answers.cooling} onChange={(v) => set("cooling", v)} />
          <Choice
            name="storage_gb"
            legend="Storage, at least"
            options={STORAGE}
            value={String(answers.storage_gb)}
            onChange={(v) => set("storage_gb", Number(v))}
          />
          <button
            type="submit"
            disabled={busy}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700 disabled:opacity-60"
          >
            {busy ? "Choosing…" : "Recommend a build"}
          </button>
        </form>
      </Card>

      <div className="space-y-6">
        {error && (
          <p role="alert" className="rounded-lg bg-red-50 p-4 text-sm text-red-800 ring-1 ring-red-200">
            {error}
          </p>
        )}
        {result ? (
          <Result result={result} onOpen={() => openInBuilder(result)} />
        ) : (
          !error && (
            <Card title="Your build">
              <p className="text-sm text-stone-600">Your recommended build will show here, with why each part was picked.</p>
            </Card>
          )
        )}
      </div>
    </div>
  );
}

function Result({ result, onOpen }: { result: Recommendation; onOpen: () => void }) {
  return (
    <Card
      title="Your build"
      aside={
        result.found && (
          <button
            type="button"
            onClick={onOpen}
            className="rounded-lg bg-indigo-600 px-3 py-1.5 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700"
          >
            Open in the builder
          </button>
        )
      }
    >
      <p className="text-sm text-stone-800" data-testid="recommend-message">
        {result.message}
      </p>
      {result.unmet.length > 0 && (
        <ul className="mt-3 space-y-1 rounded-lg bg-amber-50 p-3 text-sm text-amber-900 ring-1 ring-amber-200" aria-label="Answers that couldn't be met">
          {result.unmet.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      )}
      {result.picks.length > 0 && (
        <ol className="mt-4 divide-y divide-stone-100">
          {result.picks.map((pick) => (
            <li key={pick.slug} className="py-3">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <span className="text-xs font-medium uppercase tracking-wide text-stone-500">
                  {CATEGORY_LABELS[pick.category]}
                </span>
                {pick.spec_status === "unverified" && <UnverifiedBadge />}
              </div>
              <p className="text-sm font-medium text-stone-900">{pick.name}</p>
              <p className="mt-0.5 text-sm text-stone-600">{pick.reason}</p>
            </li>
          ))}
        </ol>
      )}
      {result.notes.length > 0 && (
        <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-stone-600">
          {result.notes.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      )}
    </Card>
  );
}

function Choice<T extends string>({
  name,
  legend,
  options,
  value,
  onChange,
}: {
  name: string;
  legend: string;
  options: Options<T>;
  value: T;
  onChange: (value: T) => void;
}) {
  return (
    <fieldset>
      <legend className="text-sm font-medium text-stone-700">{legend}</legend>
      <div className="mt-1.5 flex flex-wrap gap-2">
        {options.map(([optionValue, label]) => (
          <label
            key={optionValue}
            className={`cursor-pointer rounded-lg border px-3 py-1.5 text-sm has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-indigo-300 ${
              value === optionValue
                ? "border-indigo-500 bg-indigo-50 text-indigo-900"
                : "border-stone-300 bg-white text-stone-700 hover:border-stone-400"
            }`}
          >
            <input
              type="radio"
              name={name}
              value={optionValue}
              checked={value === optionValue}
              onChange={() => onChange(optionValue)}
              className="sr-only"
            />
            {label}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
