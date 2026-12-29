import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { api } from "../../api/client";
import type { BuildIn } from "../../api/types";
import { shareUrl } from "./selection";

export function SharePanel({ build }: { build: BuildIn }) {
  const navigate = useNavigate();
  const [saved, setSaved] = useState<{ slug: string; for: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [code, setCode] = useState("");
  const [copied, setCopied] = useState(false);

  const current = JSON.stringify(build);
  const link = saved && saved.for === current ? shareUrl(saved.slug) : null;

  async function save() {
    setSaving(true);
    setError(null);
    try {
      const result = await api.saveBuild(build);
      setSaved({ slug: result.slug, for: current });
      setCopied(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setSaving(false);
    }
  }

  function open(event: React.FormEvent) {
    event.preventDefault();
    const slug = code.trim().replace(/^.*\/b\//, "");
    if (slug) navigate(`/b/${encodeURIComponent(slug)}`);
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={save}
          disabled={saving || build.part_slugs.length === 0}
          className="rounded-lg bg-indigo-600 px-3 py-2 text-sm font-semibold text-white shadow-sm hover:bg-indigo-500 disabled:cursor-not-allowed disabled:bg-stone-300"
        >
          {saving ? "Saving…" : "Save and get a share link"}
        </button>
        {link && (
          <>
            <a href={link} className="font-mono text-sm text-indigo-700 underline" data-testid="share-link">
              {link}
            </a>
            <button
              type="button"
              onClick={() => navigator.clipboard?.writeText(link).then(() => setCopied(true))}
              className="text-xs font-medium text-stone-600 hover:text-stone-900"
            >
              {copied ? "Copied" : "Copy"}
            </button>
          </>
        )}
      </div>
      {saved && !link && <p className="text-xs text-stone-500">The build changed since you saved it; save again for a new link.</p>}
      {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
      <form onSubmit={open} className="flex gap-2">
        <label htmlFor="build-code" className="sr-only">
          Build code or link
        </label>
        <input
          id="build-code"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          placeholder="Open a build by code or link"
          className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
        />
        <button type="submit" className="rounded-lg border border-stone-300 px-3 py-2 text-sm font-medium hover:bg-stone-100">
          Open
        </button>
      </form>
    </div>
  );
}
