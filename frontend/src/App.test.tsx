import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import App from "./App";
import { ADVICE, PARTS, report, stubApi } from "./test/fixtures";

function setup(path = "/build", extra: Record<string, (body: unknown) => unknown> = {}) {
  const api = stubApi({
    "GET /parts": () => PARTS,
    "GET /presets": () => ({ presets: [], hidden: [{ slug: "x", name: "X", unverified_parts: ["cpu-a"] }], pricing: "Not available yet." }),
    "POST /analyze": () => report({ counts: { error: 0, warning: 0, unknown: 1, pass: 0 } }),
    "POST /advise": () => ADVICE,
    ...extra,
  });
  vi.stubGlobal("fetch", api.fetchMock);
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
  return api;
}

describe("builder", () => {
  it("analyzes and advises on the chosen parts, with the radiator only for an AIO", async () => {
    const user = userEvent.setup();
    const api = setup();

    await user.selectOptions(await screen.findByLabelText("CPU"), "cpu-a");
    await user.selectOptions(screen.getByLabelText("CPU cooler"), "aio-a");
    await user.click(screen.getByLabelText("Top"));

    await waitFor(() => {
      const last = api.calls.filter((c) => c.path === "/analyze").at(-1);
      expect(last?.body).toEqual({ part_slugs: ["cpu-a", "aio-a"], radiator_position: "top", stock_cooler: false });
    });
    expect(await screen.findByText("Not confirmed yet")).toBeInTheDocument();
    expect(await screen.findByText("An ATX 3.x PSU of 550 W or more.")).toBeInTheDocument();
    expect(screen.getAllByText("Unverified specs").length).toBeGreaterThan(0);

    await user.selectOptions(screen.getByLabelText("CPU cooler"), "air-a");
    expect(screen.queryByLabelText("Top")).not.toBeInTheDocument();
    await waitFor(() => {
      const last = api.calls.filter((c) => c.path === "/analyze").at(-1);
      expect(last?.body).toEqual({ part_slugs: ["cpu-a", "air-a"], radiator_position: null, stock_cooler: false });
    });
  });

  it("lets storage repeat and sends monitor watts only once entered", async () => {
    const user = userEvent.setup();
    const api = setup();

    await user.selectOptions(await screen.findByLabelText("Storage"), "ssd-a");
    await user.selectOptions(screen.getByLabelText("Add another drive"), "ssd-a");
    await waitFor(() =>
      expect(api.calls.filter((c) => c.path === "/advise").at(-1)?.body).toMatchObject({
        part_slugs: ["ssd-a", "ssd-a"],
        monitor_w: null,
      }),
    );

    await user.type(screen.getByLabelText(/Monitor power/), "30");
    await waitFor(() =>
      expect(api.calls.filter((c) => c.path === "/advise").at(-1)?.body).toMatchObject({ monitor_w: 30 }),
    );
  });

  it("offers the stock cooler only for a CPU whose maker says one is in the box", async () => {
    const user = userEvent.setup();
    const api = setup();

    await user.selectOptions(await screen.findByLabelText("CPU"), "cpu-a");
    expect(screen.queryByRole("button", { name: /stock cooler/ })).not.toBeInTheDocument();

    await user.selectOptions(screen.getByLabelText("CPU"), "cpu-boxed");
    await user.selectOptions(screen.getByLabelText("CPU cooler"), "air-a");
    await user.click(screen.getByRole("button", { name: "Use the included stock cooler (AMD Wraith Stealth)" }));

    expect(screen.getByTestId("stock-cooler")).toHaveTextContent("Stock cooler: AMD Wraith Stealth");
    expect(screen.queryByLabelText("CPU cooler")).not.toBeInTheDocument();
    await waitFor(() => {
      const last = api.calls.filter((c) => c.path === "/analyze").at(-1);
      expect(last?.body).toEqual({ part_slugs: ["cpu-boxed"], radiator_position: null, stock_cooler: true });
    });

    await user.click(screen.getByRole("button", { name: "Choose a cooler instead" }));
    expect(screen.getByLabelText("CPU cooler")).toHaveValue("");
  });

  it("saves a build and shows its share link", async () => {
    const user = userEvent.setup();
    const api = setup("/build", { "POST /builds": () => ({ slug: "Ab3_x9Qz" }) });

    await user.selectOptions(await screen.findByLabelText("CPU"), "cpu-a");
    await user.click(screen.getByRole("button", { name: "Save and get a share link" }));

    expect(await screen.findByTestId("share-link")).toHaveTextContent("/b/Ab3_x9Qz");
    expect(api.calls.find((c) => c.path === "/builds")?.body).toEqual({
      part_slugs: ["cpu-a"],
      radiator_position: null,
      stock_cooler: false,
      workload: null,
    });
  });

  it("opens a saved build from its link", async () => {
    setup("/b/abc123", {
      "GET /builds/abc123": () => ({
        slug: "abc123",
        workload: "gaming_1440p",
        radiator_position: null,
        stock_cooler: false,
        created_at: "2026-12-29T00:00:00Z",
        parts: [PARTS[0], PARTS[2]],
      }),
    });

    expect(await screen.findByLabelText("CPU")).toHaveValue("cpu-a");
    expect(screen.getByLabelText("Storage drive 1")).toHaveValue("ssd-a");
    expect(screen.getByLabelText("What is the PC mainly for?")).toHaveValue("gaming_1440p");
  });

  it("explains that presets wait for verified parts and that prices aren't available", async () => {
    setup();

    expect(await screen.findByText(/1 starter builds will appear here/)).toBeInTheDocument();
    expect(screen.getByText(/Prices: Not available yet/)).toBeInTheDocument();
  });

  it("shows a clear error when the backend is down", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => Promise.reject(new TypeError("Failed to fetch"))));
    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    );

    expect(await screen.findByRole("alert")).toHaveTextContent(/Is the backend running/);
  });
});

describe("help me choose", () => {
  const RECOMMENDATION = {
    found: true,
    message: "An entry-level build for everyday and office use, chosen from RigCraft's catalog. Every check passes.",
    part_slugs: ["cpu-boxed", "case-a", "ssd-a"],
    stock_cooler: true,
    radiator_position: null,
    workload: null,
    picks: [
      { category: "cpu", slug: "cpu-boxed", name: "Example cpu-boxed", spec_status: "unverified", reason: "Tier 1 CPU." },
      {
        category: "cooler",
        slug: "cpu-boxed--stock-cooler",
        name: "Example AMD Wraith Stealth",
        spec_status: "unverified",
        reason: "The cooler that comes in the CPU box.",
      },
    ],
    unmet: ["You asked for a small (Mini-ITX) case, but none in the catalog works with your other answers."],
    notes: ["2 of these parts have specs no one has checked against the maker's page yet."],
    report: null,
  };

  it("sends the answers, explains each pick and opens the result in the builder", async () => {
    const user = userEvent.setup();
    const api = setup("/choose", { "POST /recommend": () => RECOMMENDATION });

    await user.click(await screen.findByLabelText("Everyday and office"));
    await user.click(screen.getByLabelText("Entry: does the job"));
    await user.click(screen.getByLabelText("Small (Mini-ITX)"));
    await user.click(screen.getByLabelText("The cooler in the CPU box"));
    await user.click(screen.getByRole("button", { name: "Recommend a build" }));

    expect(api.calls.find((c) => c.path === "/recommend")?.body).toEqual({
      use_case: "everyday",
      level: "entry",
      cpu_brand: "any",
      gpu_brand: "any",
      case_size: "small",
      cooling: "stock",
      storage_gb: 1000,
    });
    expect(await screen.findByTestId("recommend-message")).toHaveTextContent("Every check passes.");
    expect(screen.getByText("The cooler that comes in the CPU box.")).toBeInTheDocument();
    expect(screen.getByRole("list", { name: "Answers that couldn't be met" })).toHaveTextContent("small (Mini-ITX)");
    expect(screen.getAllByText("Unverified specs")).toHaveLength(2);
    expect(document.body.textContent).not.toMatch(/₹|%|fps/i);

    await user.click(screen.getByRole("button", { name: "Open in the builder" }));

    expect(await screen.findByLabelText("CPU")).toHaveValue("cpu-boxed");
    expect(screen.getByLabelText("Case")).toHaveValue("case-a");
    expect(screen.getByTestId("stock-cooler")).toHaveTextContent("AMD Wraith Stealth");
    await waitFor(() => {
      const last = api.calls.filter((c) => c.path === "/analyze").at(-1);
      expect(last?.body).toEqual({
        part_slugs: ["cpu-boxed", "case-a", "ssd-a"],
        radiator_position: null,
        stock_cooler: true,
      });
    });
  });

  it("says so plainly when no build can be found", async () => {
    const user = userEvent.setup();
    setup("/choose", {
      "POST /recommend": () => ({ ...RECOMMENDATION, found: false, message: "RigCraft's catalog has no combination.", picks: [], unmet: [], notes: [] }),
    });

    await user.click(await screen.findByRole("button", { name: "Recommend a build" }));

    expect(await screen.findByTestId("recommend-message")).toHaveTextContent("no combination");
    expect(screen.queryByRole("button", { name: "Open in the builder" })).not.toBeInTheDocument();
  });
});

describe("landing page", () => {
  const PRESET = {
    slug: "starter",
    name: "Starter A",
    workload: "gaming_1080p",
    description: "A starter.",
    part_slugs: ["cpu-a", "board-a"],
  };

  it("leads to the builder and the recommender, and shows a real check from a starter build", async () => {
    const user = userEvent.setup();
    const api = setup("/", {
      "GET /presets": () => ({ presets: [PRESET], hidden: [], pricing: null }),
      "POST /analyze": () =>
        report({
          results: [
            { check_id: "cpu-socket", title: "CPU socket", verdict: "pass", message: "Both AM5." },
            { check_id: "psu-wattage", title: "PSU wattage", verdict: "pass", message: "Enough.", math: "300 W x 1.2 = 360 W" },
          ],
          not_applicable: [{ check_id: "radiator-size", title: "Radiator size", reason: "No AIO." }],
          counts: { error: 0, warning: 0, unknown: 0, pass: 2 },
          compatible: true,
        }),
    });

    expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent("Check every part before you buy it.");
    expect(await screen.findByText(/run just now on the starter build Starter A/)).toBeInTheDocument();
    expect(screen.getByRole("group", { name: "How this was worked out" })).toHaveTextContent("300 W × 1.2= 360 W");
    expect(screen.getByText("compatibility checks on every build").nextElementSibling).toHaveTextContent("3");
    expect(screen.getByText("parts in the catalog").nextElementSibling).toHaveTextContent(String(PARTS.length));
    expect(api.calls.find((c) => c.path === "/analyze")?.body).toEqual({
      part_slugs: ["cpu-a", "board-a"],
      radiator_position: null,
      stock_cooler: false,
    });
    expect(screen.getByText("Planned for after launch")).toBeInTheDocument();

    await user.click(screen.getByRole("link", { name: "Start a build" }));
    expect(await screen.findByLabelText("CPU")).toBeInTheDocument();
  });

  it("still works with no starter builds to show a check from", async () => {
    setup("/");

    expect(await screen.findByRole("link", { name: "Recommend a build for me" })).toHaveAttribute("href", "/choose");
    expect(screen.queryByRole("heading", { name: "A real check" })).not.toBeInTheDocument();
  });
});
