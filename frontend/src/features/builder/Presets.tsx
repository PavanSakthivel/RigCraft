import { api } from "../../api/client";
import { WORKLOADS, type Preset } from "../../api/types";
import { useApi } from "../../api/useApi";

const fetchPresets = () => api.presets();

export function Presets({ onLoad }: { onLoad: (preset: Preset) => void }) {
  const { data, error } = useApi("presets", fetchPresets);
  if (error) return null;
  if (!data) return null;
  return (
    <div className="space-y-2 text-sm">
      {data.presets.map((preset) => (
        <div key={preset.slug} className="flex items-start justify-between gap-3 rounded-lg border border-stone-200 p-3">
          <div>
            <p className="font-medium">{preset.name}</p>
            <p className="text-xs text-stone-500">
              {WORKLOADS[preset.workload]} · {preset.description}
            </p>
          </div>
          <button
            type="button"
            onClick={() => onLoad(preset)}
            className="shrink-0 rounded-lg border border-stone-300 px-2.5 py-1 text-xs font-medium hover:bg-stone-100"
          >
            Load
          </button>
        </div>
      ))}
      {data.presets.length === 0 && (
        <p className="text-stone-600">
          {data.hidden.length
            ? `${data.hidden.length} starter builds will appear here once all their parts' specs have been hand-checked.`
            : "No starter builds yet."}
        </p>
      )}
      {data.pricing && <p className="text-xs text-stone-500">Prices: {data.pricing}</p>}
    </div>
  );
}
