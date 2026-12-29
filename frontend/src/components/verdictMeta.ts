import type { Verdict } from "../api/types";

export const VERDICT_ORDER: Verdict[] = ["error", "warning", "unknown", "pass"];

export const VERDICT_META: Record<
  Verdict,
  { label: string; plural: string; badge: string; border: string; icon: string }
> = {
  error: {
    label: "Error",
    plural: "Errors",
    badge: "bg-red-100 text-red-800 ring-red-200",
    border: "border-l-red-500",
    icon: "✕",
  },
  warning: {
    label: "Warning",
    plural: "Warnings",
    badge: "bg-amber-100 text-amber-900 ring-amber-200",
    border: "border-l-amber-500",
    icon: "!",
  },
  unknown: {
    label: "Unknown",
    plural: "Unknowns",
    badge: "bg-slate-100 text-slate-700 ring-slate-200",
    border: "border-l-slate-400",
    icon: "?",
  },
  pass: {
    label: "Pass",
    plural: "Passes",
    badge: "bg-emerald-100 text-emerald-800 ring-emerald-200",
    border: "border-l-emerald-500",
    icon: "✓",
  },
};
