import { useState } from "react";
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

// Lists longer than this get a search box and a brand filter.
const FILTER_FROM = 7;

export function PartPicker({ id, label, parts, value, onChange, onRemove }: Props) {
  const [query, setQuery] = useState("");
  const [brand, setBrand] = useState("");
  const chosen = parts.find((p) => p.slug === value);
  const brands = [...new Set(parts.map((p) => p.brand))].sort((a, b) => a.localeCompare(b));
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  const shown = parts.filter(
    (p) =>
      p.slug === value ||
      ((!brand || p.brand === brand) &&
        words.every((w) => partName(p).toLowerCase().includes(w))),
  );
  const groups = brands
    .map((b) => ({ brand: b, parts: shown.filter((p) => p.brand === b) }))
    .filter((g) => g.parts.length);
  const filtering = parts.length >= FILTER_FROM;
  const hidden = parts.length - shown.length;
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
      {filtering && (
        <div className="mt-1 flex gap-2">
          <input
            type="search"
            aria-label={`Search ${label.toLowerCase()}`}
            placeholder="Search by name or model"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="min-w-0 flex-1 rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
          />
          <select
            aria-label={`${label} brand`}
            value={brand}
            onChange={(e) => setBrand(e.target.value)}
            className="rounded-lg border border-stone-300 bg-white px-2 py-1.5 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
          >
            <option value="">All brands</option>
            {brands.map((b) => (
              <option key={b} value={b}>
                {b}
              </option>
            ))}
          </select>
        </div>
      )}
      <select
        id={id}
        value={value ?? ""}
        onChange={(e) => onChange(e.target.value || undefined)}
        className="mt-1 w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
      >
        <option value="">{hidden && !shown.length ? "Nothing matches" : "Choose…"}</option>
        {groups.map((group) => (
          <optgroup key={group.brand} label={group.brand}>
            {group.parts.map((part) => (
              <option key={part.slug} value={part.slug}>
                {partName(part)}
                {part.spec_status === "unverified" ? " (unverified)" : ""}
              </option>
            ))}
          </optgroup>
        ))}
      </select>
      {filtering && hidden > 0 && (
        <p className="mt-1 text-xs text-stone-500">
          Showing {shown.length} of {parts.length}.
        </p>
      )}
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
