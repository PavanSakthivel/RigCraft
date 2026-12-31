import { Link, NavLink, Route, Routes, useLocation, useParams } from "react-router-dom";

import { api } from "./api/client";
import type { Part } from "./api/types";
import { useApi } from "./api/useApi";
import { Builder } from "./features/builder/Builder";
import { EMPTY_SELECTION, selectionFrom, type Selection } from "./features/builder/selection";
import { HelpMeChoose } from "./features/choose/HelpMeChoose";
import { Landing } from "./features/landing/Landing";

const fetchParts = () => api.listParts();
const fetchBuild = (slug: string) => api.getBuild(slug);

export default function App() {
  const parts = useApi("parts", fetchParts);
  return (
    <div className="mx-auto max-w-7xl px-4 pb-10 pt-5 sm:px-6 lg:px-8">
      <header className="mb-8 flex flex-wrap items-center justify-between gap-x-6 gap-y-3 border-b border-rule pb-5">
        <Link to="/" className="wide flex items-center gap-2.5 text-2xl font-extrabold leading-none tracking-tight">
          <span aria-hidden="true" className="size-2.5 bg-signal" />
          RigCraft
        </Link>
        <nav className="flex gap-1 text-sm font-semibold" aria-label="Main">
          <NavLink to="/build" className={navClass}>
            Builder
          </NavLink>
          <NavLink to="/choose" className={navClass}>
            Help me choose
          </NavLink>
        </nav>
      </header>
      {parts.error ? (
        <p role="alert" className="sheet border-err text-sm">
          {parts.error}
        </p>
      ) : !parts.data ? (
        <p className="text-sm text-ink-soft">Loading parts…</p>
      ) : (
        <Routes>
          <Route path="/" element={<Landing parts={parts.data} />} />
          <Route path="/build" element={<Home parts={parts.data} />} />
          <Route path="/choose" element={<HelpMeChoose parts={parts.data} />} />
          <Route path="/b/:slug" element={<SavedBuild parts={parts.data} />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      )}
      <footer className="mt-12 max-w-2xl border-t border-rule pt-5 text-xs leading-relaxed text-ink-soft">
        Specs marked unverified were typed in from the maker's page and haven't been hand-checked yet. No
        prices are shown until real price snapshots exist.
      </footer>
    </div>
  );
}

function navClass({ isActive }: { isActive: boolean }) {
  return `semiwide rounded-[3px] px-3 py-1.5 ${
    isActive ? "bg-signal text-black" : "text-ink-soft hover:bg-raise hover:text-ink"
  }`;
}

/** The builder, starting from a recommended build when "Help me choose" sent one. */
function Home({ parts }: { parts: Part[] }) {
  const location = useLocation();
  const recommended = (location.state as { selection?: Selection } | null)?.selection;
  return (
    <>
      {recommended && (
        <p className="mb-4 text-sm text-ink-soft">
          Your recommended build. Change any part and the checks run again.
        </p>
      )}
      <Builder key={location.key} parts={parts} initial={recommended ?? EMPTY_SELECTION} />
    </>
  );
}

function SavedBuild({ parts }: { parts: Part[] }) {
  const { slug = "" } = useParams();
  const build = useApi(slug, fetchBuild);
  if (build.error) {
    return (
      <p role="alert" className="sheet border-err text-sm">
        {build.error} <Link to="/build" className="font-semibold underline">Start a new build</Link>
      </p>
    );
  }
  if (!build.data) return <p className="text-sm text-ink-soft">Opening build {slug}…</p>;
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
      <p className="mb-4 text-sm text-ink-soft">
        Saved build <span className="font-semibold text-ink">{slug}</span>. Changes here don't alter it; save again for a new link.
      </p>
      <Builder key={slug} parts={parts} initial={initial} />
    </>
  );
}

function NotFound() {
  return (
    <p className="sheet text-sm">
      Nothing here. <Link to="/build" className="font-semibold underline">Start a build</Link>
    </p>
  );
}
