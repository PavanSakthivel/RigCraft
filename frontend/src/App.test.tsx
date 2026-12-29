import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import App from "./App";
import { ADVICE, PARTS, report, stubApi } from "./test/fixtures";

function setup(path = "/", extra: Record<string, (body: unknown) => unknown> = {}) {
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
    const api = setup("/", { "POST /builds": () => ({ slug: "Ab3_x9Qz" }) });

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
