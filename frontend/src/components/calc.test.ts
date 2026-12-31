import { describe, expect, it } from "vitest";

import { calcLines } from "./calc";

describe("calcLines", () => {
  it("splits steps and puts each result in its own column", () => {
    expect(calcLines("305-348 W steady; x 1.3 headroom = 452 W. The GPU maker recommends 650 W.")).toEqual([
      { expr: "305-348 W steady" },
      { expr: "× 1.3 headroom", result: "452 W" },
      { expr: "The GPU maker recommends 650 W" },
    ]);
  });

  it("sets minus and divide signs and keeps decimals whole", () => {
    expect(calcLines("(348 W PC + 30 W monitor) / 0.6 power factor x 1.25 margin = 788 VA")).toEqual([
      { expr: "(348 W PC + 30 W monitor) ÷ 0.6 power factor × 1.25 margin", result: "788 VA" },
    ]);
    expect(calcLines("360 mm limit - 120 mm radiator = 240 mm, enough")).toEqual([
      { expr: "360 mm limit − 120 mm radiator", result: "240 mm, enough" },
    ]);
  });
});
