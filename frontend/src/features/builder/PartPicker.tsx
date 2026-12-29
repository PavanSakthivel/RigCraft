import type { Part } from "../../api/types";
import { UnverifiedBadge } from "../../components/verdict";
import { partName } from "./selection";

interface Props {
  id: string;
  label: string;
  parts: Part[];
  value: string | undefined;
  onChange: (slug: string | undefined) => void;
  onRemove?: () => void;
}

export function PartPicker({ id, label, parts, value, onChange, onRemove }: Props) {
  const chosen = parts.find((p) => p.slug === value);
  return (
    <div className="py-3">
      <div className="flex items-center justify-between gap-2">
        <label htmlFor={id} className="text-sm font-medium text-stone-700">
          {label}
        </label>
        {onRemove && (
          <button
            type="button"
            onClick={onRemove}
            className="text-xs font-medium text-stone-500 hover:text-red-700"
          >
            Remove
          </button>
        )}
      </div>
      <select
        id={id}
        value={value ?? ""}
        onChange={(e) => onChange(e.target.value || undefined)}
        className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
      >
        <option value="">Choose…</option>
        {parts.map((part) => (
          <option key={part.slug} value={part.slug}>
            {partName(part)}
            {part.spec_status === "unverified" ? " (unverified)" : ""}
          </option>
        ))}
      </select>
      {chosen && <PartSources part={chosen} />}
    </div>
  );
}

export function PartSources({ part }: { part: Part }) {
  return (
    <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-stone-500">
      {part.spec_status === "unverified" ? (
        <UnverifiedBadge />
      ) : (
        <span className="font-medium text-emerald-700">Verified {part.verified_at ?? ""}</span>
      )}
      <a href={part.spec_source_url} target="_blank" rel="noreferrer" className="underline hover:text-stone-800">
        Spec source
      </a>
      {part.manual_url && (
        <a href={part.manual_url} target="_blank" rel="noreferrer" className="underline hover:text-stone-800">
          Manual
        </a>
      )}
    </div>
  );
}
