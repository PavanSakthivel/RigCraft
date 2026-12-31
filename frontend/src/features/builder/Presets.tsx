import { api } from "../../api/client";
import { WORKLOADS, type Preset } from "../../api/types";
import { useApi } from "../../api/useApi";

const fetchPresets = () => api.presets();

export function Presets({ onLoad }: { onLoad: (preset: Preset) => void }) {
  const { data, error } = useApi("presets", fetchPresets);
  if (error) return null;
  if (!data) return null;
  return (
    <div className="text-sm">
      {data.presets.map((preset) => (
        <div key={preset.slug} className="flex items-start justify-between gap-3 border-t border-rule py-3 first:border-t-0 first:pt-0">
          <div>
            <p className="font-semibold">{preset.name}</p>
            <p className="text-xs text-ink-soft">{WORKLOADS[preset.workload]}</p>
            <p className="mt-1 text-ink-soft">{preset.description}</p>
          </div>
          <button type="button" onClick={() => onLoad(preset)} className="btn-plain shrink-0 px-2.5 py-1 text-xs">
            Load
          </button>
        </div>
      ))}
      {data.presets.length === 0 && (
        <p className="text-ink-soft">
          {data.hidden.length
            ? `${data.hidden.length} starter builds will appear here once all their parts' specs have been hand-checked.`
            : "No starter builds yet."}
        </p>
      )}
      {data.pricing && <p className="mt-2 text-xs text-ink-soft">Prices: {data.pricing}</p>}
    </div>
  );
}
