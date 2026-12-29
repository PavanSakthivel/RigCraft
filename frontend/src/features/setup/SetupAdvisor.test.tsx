import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ADVICE } from "../../test/fixtures";
import { AdviceView } from "./SetupAdvisor";

describe("setup advisor", () => {
  it("shows the PSU method and asks for monitor watts instead of guessing", () => {
    render(<AdviceView advice={ADVICE} />);

    expect(screen.getByText("305-348 W steady")).toBeInTheDocument();
    expect(screen.getByText(/Enter your monitor's power/)).toBeInTheDocument();
    expect(screen.getByText("Choose what the PC is mainly for.")).toBeInTheDocument();
  });

  it("labels the workload guide as rough and names the review sites", () => {
    render(
      <AdviceView
        advice={{
          ...ADVICE,
          workload: {
            workload: "1440p gaming",
            label: "Rough guide only.",
            lines: [{ what: "GPU tier", have: 2, rough_minimum: 3, verdict: "warning", message: "2, below the rough minimum of 3." }],
            reviews: [
              "https://www.techpowerup.com/review/",
              "https://gamersnexus.net/",
              "https://www.youtube.com/@Hardwareunboxed",
            ],
          },
        }}
      />,
    );

    expect(screen.getByText("Rough guide only.")).toBeInTheDocument();
    expect(screen.getByText(/below the rough minimum of 3/)).toBeInTheDocument();
    for (const name of ["TechPowerUp", "Gamers Nexus", "Hardware Unboxed"]) {
      expect(screen.getByRole("link", { name })).toBeInTheDocument();
    }
    expect(document.body.textContent).not.toMatch(/%|fps/i);
  });
});
