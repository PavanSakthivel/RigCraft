import type { Verdict } from "../api/types";

export const VERDICT_ORDER: Verdict[] = ["error", "warning", "unknown", "pass"];

export const VERDICT_META: Record<
  Verdict,
  { label: string; plural: string; text: string; rule: string; icon: string }
> = {
  error: { label: "Error", plural: "Errors", text: "text-err", rule: "border-err", icon: "✕" },
  warning: { label: "Warning", plural: "Warnings", text: "text-warn", rule: "border-warn", icon: "!" },
  unknown: { label: "Unknown", plural: "Unknowns", text: "text-unk", rule: "border-unk", icon: "?" },
  pass: { label: "Pass", plural: "Passes", text: "text-pass", rule: "border-pass", icon: "✓" },
};
