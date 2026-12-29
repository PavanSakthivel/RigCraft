// Typed client for the RigCraft API. Every call goes through request(), which turns
// FastAPI's error bodies into one readable ApiError message.

import type {
  AdviceIn,
  BuildIn,
  BuildReport,
  Category,
  Part,
  PartChoice,
  PresetList,
  Recommendation,
  RecommendIn,
  SavedBuild,
  SetupAdvice,
} from "./types";

export const API_URL = (import.meta.env.VITE_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(path: string, body?: unknown): Promise<T> {
  const init: RequestInit =
    body === undefined
      ? {}
      : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };

  let response: Response;
  try {
    response = await fetch(API_URL + path, init);
  } catch {
    throw new ApiError(0, `Can't reach the RigCraft API at ${API_URL}. Is the backend running?`);
  }
  if (!response.ok) {
    throw new ApiError(response.status, await errorMessage(response));
  }
  return (await response.json()) as T;
}

async function errorMessage(response: Response): Promise<string> {
  try {
    const { detail } = (await response.json()) as { detail?: unknown };
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail.map((item: { msg?: string }) => item.msg ?? "Invalid value").join("; ");
    }
  } catch {
    // Not a JSON body: fall through to the status line.
  }
  return `The API answered ${response.status} ${response.statusText}`.trim();
}

const q = encodeURIComponent;

function query(params: Record<string, string | number | null | undefined>): string {
  const entries = Object.entries(params).filter(([, v]) => v !== null && v !== undefined);
  return entries.length ? "?" + new URLSearchParams(entries.map(([k, v]) => [k, String(v)])) : "";
}

export const api = {
  listParts: (category?: Category) => request<Part[]>("/parts" + query({ category })),
  getPart: (slug: string) => request<Part>(`/parts/${q(slug)}`),
  analyze: (choice: PartChoice) => request<BuildReport>("/analyze", choice),
  saveBuild: (build: BuildIn) => request<SavedBuild>("/builds", build),
  getBuild: (slug: string) => request<SavedBuild>(`/builds/${q(slug)}`),
  analyzeBuild: (slug: string) => request<BuildReport>(`/builds/${q(slug)}/analyze`),
  advise: (input: AdviceIn) => request<SetupAdvice>("/advise", input),
  adviseBuild: (
    slug: string,
    settings: { monitor_w?: number | null; ups_power_factor?: number; ups_runtime_margin?: number } = {},
  ) => request<SetupAdvice>(`/builds/${q(slug)}/advise` + query(settings)),
  presets: () => request<PresetList>("/presets"),
  recommend: (answers: RecommendIn) => request<Recommendation>("/recommend", answers),
};
