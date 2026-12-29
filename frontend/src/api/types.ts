// Mirrors the FastAPI schemas in backend/app/schemas. Keep the two in step.

export const CATEGORIES = [
  "cpu",
  "motherboard",
  "ram",
  "gpu",
  "storage",
  "cooler",
  "psu",
  "case",
] as const;
export type Category = (typeof CATEGORIES)[number];

export const CATEGORY_LABELS: Record<Category, string> = {
  cpu: "CPU",
  motherboard: "Motherboard",
  ram: "Memory",
  gpu: "Graphics card",
  storage: "Storage",
  cooler: "CPU cooler",
  psu: "Power supply",
  case: "Case",
};

export type Verdict = "error" | "warning" | "unknown" | "pass";
export type SpecStatus = "verified" | "unverified";
export type RadiatorPosition = "front" | "top";

export const WORKLOADS = {
  gaming_1080p: "1080p gaming",
  gaming_1440p: "1440p gaming",
  gaming_4k: "4K gaming",
  creation: "3D and video creation",
  local_ai: "Local AI",
} as const;
export type Workload = keyof typeof WORKLOADS;

export interface Part {
  slug: string;
  category: Category;
  brand: string;
  model: string;
  spec_source_url: string;
  manual_url: string | null;
  spec_status: SpecStatus;
  verified_at: string | null;
  specs: Record<string, unknown>;
}

export interface PartLink {
  slug: string;
  category: Category;
  spec_source_url: string;
  manual_url: string | null;
  spec_status: SpecStatus;
}

export interface CheckResult {
  check_id: string;
  title: string;
  verdict: Verdict;
  message: string;
  math?: string | null;
  fields_used?: string[];
  missing_fields?: string[];
  missing_parts?: Category[];
  missing_choices?: string[];
  links?: PartLink[];
}

export interface SkippedCheck {
  check_id: string;
  title: string;
  reason: string;
}

export interface BuildReport {
  results: CheckResult[];
  not_applicable: SkippedCheck[];
  counts: Record<Verdict, number>;
  compatible: boolean;
}

export interface PartChoice {
  part_slugs: string[];
  radiator_position?: RadiatorPosition | null;
  /** Use the cooler in the CPU's box instead of a cooler part. */
  stock_cooler?: boolean;
}

export interface BuildIn extends PartChoice {
  workload?: Workload | null;
}

export interface SavedBuild {
  slug: string;
  workload: Workload | null;
  radiator_position: RadiatorPosition | null;
  stock_cooler: boolean;
  created_at: string;
  parts: Part[];
}

export interface AdviceIn extends BuildIn {
  monitor_w?: number | null;
  ups_power_factor?: number;
  ups_runtime_margin?: number;
}

export interface Advice {
  verdict: Verdict;
  message: string;
  method?: string | null;
  missing_parts?: Category[];
  missing_inputs?: string[];
}

export interface PowerAdvice extends Advice {
  steady_low_w?: number | null;
  steady_high_w?: number | null;
  suggested_psu_w_atx3?: number | null;
  suggested_psu_w_atx2?: number | null;
  gpu_recommended_psu_w?: number | null;
  notes?: string[];
}

export interface UpsAdvice extends Advice {
  load_w?: number | null;
  min_va?: number | null;
  min_w?: number | null;
  power_factor: number;
  runtime_margin: number;
  waveform?: string;
}

export interface ChecklistItem {
  topic: string;
  verdict: Verdict;
  message: string;
  fields_used?: string[];
  missing_fields?: string[];
}

export interface GuideLine {
  what: string;
  have: number | null;
  rough_minimum: number;
  verdict: Verdict;
  message: string;
}

export interface WorkloadGuide {
  workload: string | null;
  label?: string;
  lines?: GuideLine[];
  balance?: string | null;
  reviews?: string[];
  message?: string | null;
}

export interface SetupAdvice {
  power: PowerAdvice;
  ups: UpsAdvice;
  airflow: ChecklistItem[];
  workload: WorkloadGuide;
}

export interface Preset {
  slug: string;
  name: string;
  workload: Workload;
  description: string;
  radiator_position?: RadiatorPosition | null;
  stock_cooler?: boolean;
  part_slugs: string[];
}

export interface HiddenPreset {
  slug: string;
  name: string;
  unverified_parts: string[];
}

export interface PresetList {
  presets: Preset[];
  hidden: HiddenPreset[];
  pricing?: string;
}

// The "Help me choose" questionnaire (backend/app/schemas/recommend.py).
export const USE_CASES = { everyday: "Everyday and office", ...WORKLOADS } as const;
export type UseCase = keyof typeof USE_CASES;
export type Level = "entry" | "mid" | "high";
export type CpuBrand = "any" | "amd" | "intel";
export type GpuBrand = "any" | "nvidia" | "amd" | "intel";
export type CaseSize = "any" | "mid_tower" | "compact" | "small";
export type Cooling = "any" | "stock" | "air" | "liquid";

export interface RecommendIn {
  use_case: UseCase;
  level: Level;
  cpu_brand: CpuBrand;
  gpu_brand: GpuBrand;
  case_size: CaseSize;
  cooling: Cooling;
  storage_gb: number;
}

export interface Pick {
  category: Category;
  slug: string;
  name: string;
  spec_status: SpecStatus;
  reason: string;
}

export interface Recommendation {
  found: boolean;
  message: string;
  part_slugs: string[];
  stock_cooler: boolean;
  radiator_position: RadiatorPosition | null;
  workload: Workload | null;
  picks: Pick[];
  unmet: string[];
  notes: string[];
  report: BuildReport | null;
}
