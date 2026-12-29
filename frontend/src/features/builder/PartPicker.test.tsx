import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { Part } from "../../api/types";
import { PartPicker } from "./PartPicker";

const gpu = (slug: string, brand: string, model: string): Part =>
  ({
    slug,
    category: "gpu",
    brand,
    model,
    spec_source_url: `https://example.com/${slug}`,
    manual_url: null,
    spec_status: "unverified",
    verified_at: null,
    specs: {},
  }) as unknown as Part;

const PARTS = [
  gpu("msi-4060", "MSI", "GeForce RTX 4060 VENTUS"),
  gpu("msi-3060", "MSI", "GeForce RTX 3060 VENTUS"),
  gpu("gb-4060", "GIGABYTE", "GeForce RTX 4060 WINDFORCE"),
  gpu("gb-5060", "GIGABYTE", "GeForce RTX 5060 WINDFORCE"),
  gpu("sapphire-7600", "Sapphire", "PULSE Radeon RX 7600"),
  gpu("pc-6600", "PowerColor", "Fighter Radeon RX 6600"),
  gpu("asrock-b580", "ASRock", "Arc B580 Challenger"),
];

function options() {
  const select = screen.getByLabelText("Graphics card", { selector: "select" });
  return within(select)
    .getAllByRole("option")
    .map((o) => o.textContent)
    .filter((t) => !t?.startsWith("Choose") && !t?.startsWith("Nothing"));
}

describe("PartPicker", () => {
  it("groups by brand and filters by search words and brand", () => {
    render(<PartPicker id="gpu" label="Graphics card" parts={PARTS} value={undefined} onChange={vi.fn()} />);
    expect(options()).toHaveLength(7);

    fireEvent.change(screen.getByLabelText("Search graphics card"), { target: { value: "4060" } });
    expect(options()).toEqual([
      "GIGABYTE GeForce RTX 4060 WINDFORCE (unverified)",
      "MSI GeForce RTX 4060 VENTUS (unverified)",
    ]);
    expect(screen.getByText("Showing 2 of 7.")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Graphics card brand"), { target: { value: "MSI" } });
    expect(options()).toEqual(["MSI GeForce RTX 4060 VENTUS (unverified)"]);
  });

  it("keeps the chosen part listed while filtering", () => {
    render(<PartPicker id="gpu" label="Graphics card" parts={PARTS} value="pc-6600" onChange={vi.fn()} />);
    fireEvent.change(screen.getByLabelText("Search graphics card"), { target: { value: "4060" } });
    expect(options()).toContain("PowerColor Fighter Radeon RX 6600 (unverified)");
  });

  it("has no filter for short lists", () => {
    render(<PartPicker id="gpu" label="Graphics card" parts={PARTS.slice(0, 3)} value={undefined} onChange={vi.fn()} />);
    expect(screen.queryByLabelText("Search graphics card")).not.toBeInTheDocument();
  });
});
