import { describe, expect, it } from "vitest";

import { cn } from "@/lib/utils";

describe("cn", () => {
  it("resolves through the @/ alias and lets the later Tailwind class win", () => {
    const hidden = false;
    expect(cn("px-2 text-ink", hidden && "hidden", "px-4")).toBe("text-ink px-4");
  });
});
