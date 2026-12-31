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
          className="btn"
        >
          {saving ? "Saving…" : "Save and get a share link"}
        </button>
        {link && (
          <>
            <a href={link} className="min-w-0 break-all text-sm font-semibold underline" data-testid="share-link">
              {link}
            </a>
            <button
              type="button"
              onClick={() => navigator.clipboard?.writeText(link).then(() => setCopied(true))}
              className="link-quiet"
            >
              {copied ? "Copied" : "Copy"}
            </button>
          </>
        )}
      </div>
      {saved && !link && <p className="text-xs text-ink-soft">The build changed since you saved it; save again for a new link.</p>}
      {error && <p role="alert" className="text-sm text-err">{error}</p>}
      <form onSubmit={open} className="flex gap-1">
        <label htmlFor="build-code" className="sr-only">
          Build code or link
        </label>
        <input
          id="build-code"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          placeholder="Open a build by code or link"
          className="field"
        />
        <button type="submit" className="btn-plain">
          Open
        </button>
      </form>
    </div>
  );
}
