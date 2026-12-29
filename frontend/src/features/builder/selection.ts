import type { Category, Part, RadiatorPosition, Workload } from "../../api/types";

/** Every category but storage takes one part; storage takes up to MAX_DRIVES. */
export type SingleCategory = Exclude<Category, "storage">;
export const SINGLE_CATEGORIES: SingleCategory[] = [
  "cpu",
  "motherboard",
  "ram",
  "gpu",
  "cooler",
  "psu",
  "case",
];
export const MAX_DRIVES = 4;

export interface Selection {
  single: Partial<Record<SingleCategory, string>>;
  storage: string[];
  radiatorPosition: RadiatorPosition | null;
  workload: Workload | null;
  /** Use the cooler that comes in the CPU's box instead of a cooler part. */
  stockCooler: boolean;
}

export const EMPTY_SELECTION: Selection = {
  single: {},
  storage: [],
  radiatorPosition: null,
  workload: null,
  stockCooler: false,
};

export interface SelectionChoices {
  radiatorPosition?: RadiatorPosition | null;
  workload?: Workload | null;
  stockCooler?: boolean;
}

/** The slugs to send to the API, in category order; a drive can repeat. */
export function partSlugs(selection: Selection): string[] {
  const singles = SINGLE_CATEGORIES.map((c) => selection.single[c]).filter(
    (slug): slug is string => Boolean(slug),
  );
  return [...singles, ...selection.storage];
}

/** Rebuild a selection from parts given by slug, e.g. a saved build or a preset. */
export function selectionFrom(
  slugs: string[],
  partsBySlug: Map<string, Part>,
  choices: SelectionChoices = {},
): Selection {
  const selection: Selection = {
    single: {},
    storage: [],
    radiatorPosition: choices.radiatorPosition ?? null,
    workload: choices.workload ?? null,
    stockCooler: choices.stockCooler ?? false,
  };
  for (const slug of slugs) {
    const part = partsBySlug.get(slug);
    if (!part) continue;
    if (part.category === "storage") selection.storage.push(slug);
    else selection.single[part.category] = slug;
  }
  return selection;
}

/**
 * The name of the cooler in the chosen CPU's box, or null. Only when the CPU maker says
 * one is included: a CPU whose box contents aren't published gets no stock option.
 */
export function stockCoolerName(selection: Selection, partsBySlug: Map<string, Part>): string | null {
  const cpu = selection.single.cpu && partsBySlug.get(selection.single.cpu);
  if (!cpu || cpu.specs.cooler_included !== true) return null;
  return typeof cpu.specs.included_cooler === "string" ? cpu.specs.included_cooler : null;
}

/** Whether to ask the API for the stock cooler: chosen, and the CPU has one. */
export function usesStockCooler(selection: Selection, partsBySlug: Map<string, Part>): boolean {
  return selection.stockCooler && stockCoolerName(selection, partsBySlug) !== null;
}

/** A radiator position only matters with a liquid cooler. */
export function usesRadiator(selection: Selection, partsBySlug: Map<string, Part>): boolean {
  const cooler = selection.single.cooler && partsBySlug.get(selection.single.cooler);
  return Boolean(cooler && cooler.specs.cooler_type === "aio");
}

/** The radiator position to send: none unless a liquid cooler is chosen. */
export function effectiveRadiator(
  selection: Selection,
  partsBySlug: Map<string, Part>,
): RadiatorPosition | null {
  return usesRadiator(selection, partsBySlug) ? selection.radiatorPosition : null;
}

export function partName(part: Part): string {
  return `${part.brand} ${part.model}`;
}

export function shareUrl(slug: string): string {
  return `${window.location.origin}/b/${slug}`;
}
