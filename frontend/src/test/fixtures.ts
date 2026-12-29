import type { BuildReport, Part, SetupAdvice } from "../api/types";

export function part(category: Part["category"], slug: string, specs: Record<string, unknown> = {}): Part {
  return {
    slug,
    category,
    brand: "Example",
    model: slug,
    spec_source_url: `https://example.com/${slug}`,
    manual_url: null,
    spec_status: "unverified",
    verified_at: null,
    specs,
  };
}

export const PARTS: Part[] = [
  part("cpu", "cpu-a"),
  part("motherboard", "board-a"),
  part("storage", "ssd-a"),
  part("storage", "ssd-b"),
  part("cooler", "air-a", { cooler_type: "air" }),
  part("cooler", "aio-a", { cooler_type: "aio" }),
  part("case", "case-a"),
  part("cpu", "cpu-boxed", { cooler_included: true, included_cooler: "AMD Wraith Stealth" }),
];

export function report(overrides: Partial<BuildReport> = {}): BuildReport {
  return {
    results: [],
    not_applicable: [],
    counts: { error: 0, warning: 0, unknown: 0, pass: 0 },
    compatible: false,
    ...overrides,
  };
}

export const ADVICE: SetupAdvice = {
  power: { verdict: "pass", message: "An ATX 3.x PSU of 550 W or more.", method: "305-348 W steady", notes: [] },
  ups: {
    verdict: "unknown",
    message: "Enter your monitor's power in watts; it's on its label or spec sheet.",
    missing_inputs: ["monitor_w"],
    power_factor: 0.6,
    runtime_margin: 1.25,
    waveform: "Choose a pure sine wave UPS.",
  },
  airflow: [{ topic: "Cooler height", verdict: "pass", message: "10 mm to spare." }],
  workload: { workload: null, message: "Choose what the PC is mainly for." },
};

/** Stub fetch with a handler per "METHOD /path"; records every call. */
export function stubApi(handlers: Record<string, (body: unknown) => unknown>) {
  const calls: { method: string; path: string; body: unknown }[] = [];
  const fetchMock = async (input: string, init?: RequestInit) => {
    const url = new URL(input);
    const method = init?.method ?? "GET";
    const body = init?.body ? JSON.parse(String(init.body)) : undefined;
    calls.push({ method, path: url.pathname + url.search, body });
    const handler = handlers[`${method} ${url.pathname}`];
    if (!handler) return new Response(JSON.stringify({ detail: "Not Found" }), { status: 404 });
    return new Response(JSON.stringify(handler(body)), { status: 200 });
  };
  return { calls, fetchMock };
}
