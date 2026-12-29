import { describe, expect, it } from "vitest";

import { PARTS } from "../../test/fixtures";
import { EMPTY_SELECTION, effectiveRadiator, partSlugs, selectionFrom, usesRadiator } from "./selection";

const bySlug = new Map(PARTS.map((p) => [p.slug, p]));

describe("selection", () => {
  it("lists slugs in category order with storage last, repeats allowed", () => {
    const slugs = partSlugs({
      ...EMPTY_SELECTION,
      single: { case: "case-a", cpu: "cpu-a" },
      storage: ["ssd-a", "ssd-a"],
    });

    expect(slugs).toEqual(["cpu-a", "case-a", "ssd-a", "ssd-a"]);
  });

  it("rebuilds a selection from slugs, skipping unknown ones", () => {
    const selection = selectionFrom(["cpu-a", "ssd-a", "ssd-b", "gone"], bySlug, {
      radiatorPosition: "top",
      workload: "gaming_4k",
    });

    expect(selection.single).toEqual({ cpu: "cpu-a" });
    expect(selection.storage).toEqual(["ssd-a", "ssd-b"]);
    expect(selection.radiatorPosition).toBe("top");
    expect(selection.workload).toBe("gaming_4k");
  });

  it("only sends a radiator position with a liquid cooler", () => {
    const air = { ...EMPTY_SELECTION, single: { cooler: "air-a" }, radiatorPosition: "top" as const };
    const aio = { ...air, single: { cooler: "aio-a" } };

    expect(usesRadiator(air, bySlug)).toBe(false);
    expect(effectiveRadiator(air, bySlug)).toBeNull();
    expect(effectiveRadiator(aio, bySlug)).toBe("top");
  });
});
