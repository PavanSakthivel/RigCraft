import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { report } from "../../test/fixtures";
import { Report } from "./Diagnostics";

const link = {
  slug: "cpu-a",
  category: "cpu" as const,
  spec_source_url: "https://example.com/cpu-a",
  manual_url: null,
  spec_status: "unverified" as const,
};

describe("diagnostics", () => {
  it("groups results as Errors, Warnings, Unknowns, Passes, in that order", () => {
    render(
      <Report
        report={report({
          results: [
            { check_id: "p", title: "Pass check", verdict: "pass", message: "ok" },
            { check_id: "u", title: "Unknown check", verdict: "unknown", message: "?" },
            { check_id: "e", title: "Error check", verdict: "error", message: "bad", math: "1 + 1 = 3" },
            { check_id: "w", title: "Warning check", verdict: "warning", message: "hmm" },
          ],
          counts: { error: 1, warning: 1, unknown: 1, pass: 1 },
        })}
      />,
    );

    const headings = screen.getAllByRole("heading", { level: 3 }).map((h) => h.textContent);
    expect(headings).toEqual(["Errors (1)", "Warnings (1)", "Unknowns (1)", "Passes (1)"]);
    expect(screen.getByRole("group", { name: "How this was worked out" })).toHaveTextContent("1 + 1= 3");
    expect(screen.getByRole("status")).toHaveTextContent("Not compatible");
  });

  it("says Compatible only when the report says every check passed", () => {
    render(
      <Report
        report={report({
          results: [{ check_id: "p", title: "Pass check", verdict: "pass", message: "ok" }],
          counts: { error: 0, warning: 0, unknown: 0, pass: 1 },
          compatible: true,
        })}
      />,
    );

    expect(screen.getByRole("status")).toHaveTextContent("Compatible");
  });

  it("never says Compatible with unknowns left, and names what is missing", () => {
    render(
      <Report
        report={report({
          results: [
            {
              check_id: "u",
              title: "GPU length",
              verdict: "unknown",
              message: "Can't check yet.",
              missing_parts: ["gpu"],
              missing_fields: ["case.max_gpu_length_mm"],
            },
          ],
          counts: { error: 0, warning: 0, unknown: 1, pass: 0 },
        })}
      />,
    );

    const status = screen.getByRole("status");
    expect(status).toHaveTextContent("Not confirmed yet");
    expect(status).toHaveTextContent("1 unknown still need a look");
    expect(screen.getByText(/Choose: Graphics card/)).toBeInTheDocument();
    expect(screen.getByText("case.max_gpu_length_mm")).toBeInTheDocument();
  });

  it("links each part's source and flags unverified specs", () => {
    render(
      <Report
        report={report({
          results: [{ check_id: "s", title: "CPU socket", verdict: "pass", message: "ok", links: [link] }],
          counts: { error: 0, warning: 0, unknown: 0, pass: 1 },
          compatible: true,
        })}
      />,
    );

    const item = screen.getByText("CPU socket").closest("li")!;
    expect(within(item).getByRole("link", { name: "CPU source" })).toHaveAttribute("href", link.spec_source_url);
    expect(within(item).getByText("Unverified specs")).toBeInTheDocument();
  });

  it("lists the checks that don't apply", () => {
    render(
      <Report report={report({ not_applicable: [{ check_id: "r", title: "Radiator size", reason: "Air cooler." }] })} />,
    );

    expect(screen.getByText("1 checks don't apply to this build")).toBeInTheDocument();
  });
});
