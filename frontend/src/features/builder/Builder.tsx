import { useMemo, useState } from "react";

import { api } from "../../api/client";
import { CATEGORY_LABELS, type Part, type PartChoice, type Preset, type RadiatorPosition } from "../../api/types";
import { useApi } from "../../api/useApi";
import { Card, UnverifiedBadge } from "../../components/verdict";
import { Diagnostics } from "../diagnostics/Diagnostics";
import { SetupAdvisor } from "../setup/SetupAdvisor";
import { PartPicker } from "./PartPicker";
import { Presets } from "./Presets";
import {
  MAX_DRIVES,
  SINGLE_CATEGORIES,
  effectiveRadiator,
  partSlugs,
  selectionFrom,
  stockCoolerName,
  usesRadiator,
  usesStockCooler,
  type Selection,
} from "./selection";
import { SharePanel } from "./SharePanel";

const fetchReport = (key: string) => api.analyze(JSON.parse(key) as PartChoice);

interface Props {
  parts: Part[];
  initial: Selection;
}

export function Builder({ parts, initial }: Props) {
  const [selection, setSelection] = useState(initial);
  const partsBySlug = useMemo(() => new Map(parts.map((p) => [p.slug, p])), [parts]);
  const byCategory = useMemo(() => {
    const groups = new Map<string, Part[]>();
    for (const part of parts) groups.set(part.category, [...(groups.get(part.category) ?? []), part]);
    return groups;
  }, [parts]);

  const slugs = partSlugs(selection);
  const radiator = effectiveRadiator(selection, partsBySlug);
  const stock = usesStockCooler(selection, partsBySlug);
  const stockName = stockCoolerName(selection, partsBySlug);
  const choice: PartChoice = { part_slugs: slugs, radiator_position: radiator, stock_cooler: stock };
  const analysis = useApi(slugs.length ? JSON.stringify(choice) : null, fetchReport);

  const update = (change: Partial<Selection>) => setSelection((s) => ({ ...s, ...change }));
  const setDrive = (index: number, slug: string | undefined) =>
    setSelection((s) => {
      const storage = [...s.storage];
      if (slug) storage[index] = slug;
      else storage.splice(index, 1);
      return { ...s, storage };
    });

  function loadPreset(preset: Preset) {
    setSelection(
      selectionFrom(preset.part_slugs, partsBySlug, {
        radiatorPosition: preset.radiator_position ?? null,
        workload: preset.workload,
        stockCooler: preset.stock_cooler ?? false,
      }),
    );
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
      <div className="space-y-6">
        <Card title="Parts" aside={<span className="text-xs text-stone-500">{slugs.length} chosen</span>}>
          <div className="divide-y divide-stone-100">
            {SINGLE_CATEGORIES.map((category) =>
              category === "cooler" && stock && stockName ? (
                <StockCooler
                  key={category}
                  name={stockName}
                  cpu={partsBySlug.get(selection.single.cpu ?? "")}
                  onChoosePart={() => update({ stockCooler: false })}
                />
              ) : (
                <div key={category}>
                  <PartPicker
                    id={`pick-${category}`}
                    label={CATEGORY_LABELS[category]}
                    parts={byCategory.get(category) ?? []}
                    value={selection.single[category]}
                    onChange={(slug) =>
                      update({
                        single: { ...selection.single, [category]: slug },
                        ...(category === "cooler" && slug ? { stockCooler: false } : {}),
                      })
                    }
                  />
                  {category === "cooler" && stockName && (
                    <button
                      type="button"
                      onClick={() =>
                        update({ stockCooler: true, single: { ...selection.single, cooler: undefined } })
                      }
                      className="-mt-1 mb-2 text-xs font-medium text-indigo-700 hover:text-indigo-900"
                    >
                      Use the included stock cooler ({stockName})
                    </button>
                  )}
                </div>
              ),
            )}
            {selection.storage.map((slug, index) => (
              <PartPicker
                key={`drive-${index}`}
                id={`pick-storage-${index}`}
                label={`Storage drive ${index + 1}`}
                parts={byCategory.get("storage") ?? []}
                value={slug}
                onChange={(next) => setDrive(index, next)}
                onRemove={() => setDrive(index, undefined)}
              />
            ))}
            {selection.storage.length < MAX_DRIVES && (
              <PartPicker
                key={`drive-new-${selection.storage.length}`}
                id="pick-storage-new"
                label={selection.storage.length ? "Add another drive" : "Storage"}
                parts={byCategory.get("storage") ?? []}
                value={undefined}
                onChange={(slug) => slug && update({ storage: [...selection.storage, slug] })}
              />
            )}
          </div>
          {usesRadiator(selection, partsBySlug) && (
            <RadiatorChoice value={selection.radiatorPosition} onChange={(p) => update({ radiatorPosition: p })} />
          )}
          <div className="mt-3 flex justify-end">
            <button
              type="button"
              onClick={() =>
                setSelection({ ...initial, single: {}, storage: [], radiatorPosition: null, stockCooler: false })
              }
              className="text-xs font-medium text-stone-500 hover:text-stone-800"
            >
              Clear all parts
            </button>
          </div>
        </Card>

        <Card title="Share this build">
          <SharePanel build={{ ...choice, workload: selection.workload }} />
        </Card>

        <Card title="Starter builds">
          <Presets onLoad={loadPreset} />
        </Card>
      </div>

      <div className="space-y-6">
        <Diagnostics
          report={analysis.data}
          loading={analysis.loading}
          error={analysis.error}
          empty={slugs.length === 0}
        />
        <SetupAdvisor
          input={{ ...choice, workload: selection.workload }}
          onWorkload={(workload) => update({ workload })}
        />
      </div>
    </div>
  );
}

function StockCooler({ name, cpu, onChoosePart }: { name: string; cpu?: Part; onChoosePart: () => void }) {
  const source = cpu && typeof cpu.specs.included_cooler_source_url === "string"
    ? cpu.specs.included_cooler_source_url
    : cpu?.spec_source_url;
  return (
    <div className="py-3" data-testid="stock-cooler">
      <div className="flex items-center justify-between gap-2">
        <span className="text-sm font-medium text-stone-700">{CATEGORY_LABELS.cooler}</span>
        <button type="button" onClick={onChoosePart} className="text-xs font-medium text-stone-500 hover:text-stone-800">
          Choose a cooler instead
        </button>
      </div>
      <p className="mt-1 rounded-lg border border-stone-200 bg-stone-50 px-3 py-2 text-sm text-stone-800">
        Stock cooler: {name}, in the box with the {cpu?.model ?? "CPU"}
      </p>
      <div className="mt-1.5 flex flex-wrap items-center gap-x-3 text-xs text-stone-500">
        {cpu?.spec_status === "unverified" && <UnverifiedBadge />}
        {source && (
          <a href={source} target="_blank" rel="noreferrer" className="underline hover:text-stone-800">
            Where the maker says it's included
          </a>
        )}
      </div>
    </div>
  );
}

function RadiatorChoice({
  value,
  onChange,
}: {
  value: RadiatorPosition | null;
  onChange: (position: RadiatorPosition | null) => void;
}) {
  return (
    <fieldset className="mt-3 rounded-lg bg-stone-50 p-3">
      <legend className="sr-only">Radiator position</legend>
      <p className="text-sm font-medium text-stone-700">Where will the radiator go?</p>
      <div className="mt-2 flex gap-4 text-sm">
        {(["front", "top"] as const).map((position) => (
          <label key={position} className="flex items-center gap-1.5">
            <input
              type="radio"
              name="radiator"
              checked={value === position}
              onChange={() => onChange(position)}
            />
            {position === "front" ? "Front" : "Top"}
          </label>
        ))}
        <label className="flex items-center gap-1.5">
          <input type="radio" name="radiator" checked={value === null} onChange={() => onChange(null)} />
          Not decided
        </label>
      </div>
    </fieldset>
  );
}
