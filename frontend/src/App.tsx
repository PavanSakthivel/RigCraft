import { Link, Route, Routes, useParams } from "react-router-dom";

import { api } from "./api/client";
import type { Part } from "./api/types";
import { useApi } from "./api/useApi";
import { Builder } from "./features/builder/Builder";
import { EMPTY_SELECTION, selectionFrom } from "./features/builder/selection";

const fetchParts = () => api.listParts();
const fetchBuild = (slug: string) => api.getBuild(slug);

export default function App() {
  const parts = useApi("parts", fetchParts);
  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
      <header className="mb-6 flex flex-wrap items-end justify-between gap-2">
        <div>
          <Link to="/" className="text-2xl font-bold tracking-tight">
            Rig<span className="text-indigo-600">Craft</span>
          </Link>
          <p className="text-sm text-stone-600">
            Check a PC build part by part. Every verdict shows its maths and where the numbers came from.
          </p>
        </div>
      </header>
      {parts.error ? (
        <p role="alert" className="rounded-lg bg-red-50 p-4 text-sm text-red-800 ring-1 ring-red-200">
          {parts.error}
        </p>
      ) : !parts.data ? (
        <p className="text-sm text-stone-600">Loading parts…</p>
      ) : (
        <Routes>
          <Route path="/" element={<Builder parts={parts.data} initial={EMPTY_SELECTION} />} />
          <Route path="/b/:slug" element={<SavedBuild parts={parts.data} />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      )}
      <footer className="mt-10 text-xs text-stone-500">
        Specs marked unverified were typed in from the maker's page and haven't been hand-checked yet. No
        prices are shown until real price snapshots exist.
      </footer>
    </div>
  );
}

function SavedBuild({ parts }: { parts: Part[] }) {
  const { slug = "" } = useParams();
  const build = useApi(slug, fetchBuild);
  if (build.error) {
    return (
      <p role="alert" className="text-sm text-red-700">
        {build.error} <Link to="/" className="underline">Start a new build</Link>
      </p>
    );
  }
  if (!build.data) return <p className="text-sm text-stone-600">Opening build {slug}…</p>;
  const bySlug = new Map(parts.map((p) => [p.slug, p]));
  const initial = selectionFrom(
    build.data.parts.map((p) => p.slug),
    bySlug,
    {
      radiatorPosition: build.data.radiator_position,
      workload: build.data.workload,
      stockCooler: build.data.stock_cooler,
    },
  );
  return (
    <>
      <p className="mb-4 text-sm text-stone-600">
        Saved build <span className="font-mono">{slug}</span>. Changes here don't alter it; save again for a new link.
      </p>
      <Builder key={slug} parts={parts} initial={initial} />
    </>
  );
}

function NotFound() {
  return (
    <p className="text-sm">
      Nothing here. <Link to="/" className="underline">Start a build</Link>
    </p>
  );
}
