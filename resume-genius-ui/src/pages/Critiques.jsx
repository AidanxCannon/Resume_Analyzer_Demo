import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  deleteCritique,
  listCritiques,
  renameCritique,
  reanalyzeCritique,
} from "../api";
import { toast } from "react-hot-toast";

const IconTrash = (props) => (
  <svg viewBox="0 0 24 24" aria-hidden="true" {...props}>
    <path
      d="M4 7h16M9 7V4h6v3m-8 4v7a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2v-7"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);

const IconEdit = (props) => (
  <svg viewBox="0 0 24 24" aria-hidden="true" {...props}>
    <path
      d="M4 20h4.5L20 8.5a2.12 2.12 0 0 0 0-3L18.5 4a2.12 2.12 0 0 0-3 0L4 15.5V20Z"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <path d="M13.5 6.5 17.5 10.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
  </svg>
);

const IconRefresh = (props) => (
  <svg viewBox="0 0 24 24" aria-hidden="true" {...props}>
    <path
      d="M21 12a9 9 0 1 1-3.41-6.99"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <path
      d="M21 5v5h-5"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);

const scoreGradient = (value) => {
  if (value == null) return "from-slate-700 via-slate-800 to-slate-900 text-slate-300";
  if (value >= 80) return "from-emerald-500 via-emerald-400 to-teal-500 text-emerald-950";
  if (value >= 60) return "from-amber-400 via-amber-300 to-yellow-400 text-amber-900";
  return "from-rose-500 via-rose-400 to-orange-400 text-rose-950";
};

const formatDate = (value) => {
  if (!value) return "Unknown";
  try {
    return new Intl.DateTimeFormat(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "numeric",
      minute: "2-digit",
    }).format(new Date(value));
  } catch {
    return value;
  }
};

function CritiqueCard({
  critique,
  onRename,
  onRequestDelete,
  onReanalyze,
  editingId,
  editingValue,
  setEditingValue,
  setEditingId,
  workingAction,
  onOpen,
}) {
  const keywords = critique.missingKeywords || [];
  const score = critique.matchScore;
  const updatedLabel = formatDate(critique.updatedAt || critique.createdAt);
  const recommendations = critique.recommendations || [];
  const summary = critique.summary || critique.analysis?.summary || "No summary recorded.";
  const isEditing = editingId === critique.id;
  const isWorking = workingAction?.id === critique.id;

  return (
    <article className="group rounded-3xl border border-slate-800/70 bg-slate-900/70 p-6 shadow-xl shadow-slate-950/40 transition duration-200 hover:-translate-y-1 hover:border-blue-500/60 hover:shadow-2xl hover:shadow-blue-950/40">
      <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
        <div className="flex-1 space-y-2">
          <div className="flex flex-wrap items-center gap-3">
            {isEditing ? (
              <input
                value={editingValue}
                onChange={(event) => setEditingValue(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter") onRename(critique.id, editingValue);
                  if (event.key === "Escape") {
                    setEditingId(null);
                    setEditingValue("");
                  }
                }}
                className="w-full max-w-sm rounded-xl border border-slate-700 bg-slate-950/70 px-3 py-2 text-sm text-slate-100 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/30"
                placeholder="Rename critique"
                aria-label="Rename critique title"
                disabled={isWorking && workingAction?.type === "rename"}
                autoFocus
              />
            ) : (
              <button
                type="button"
                onClick={() => onOpen(critique.id)}
                className="text-left text-xl font-semibold text-slate-100 transition hover:text-blue-300"
              >
                {critique.jobTitle || "Untitled Role"}
              </button>
            )}
            <span
              className={`inline-flex items-center rounded-full bg-gradient-to-r px-3 py-1 text-xs font-semibold uppercase tracking-[0.25em] ${scoreGradient(score)}`}
              aria-label={score != null ? `Match score ${score} percent` : "Match score unavailable"}
            >
              {score != null ? `${Math.round(score)}% Match` : "Score Pending"}
            </span>
          </div>
          <p className="text-xs text-slate-500">Last analyzed {updatedLabel}</p>
        </div>
        <div className="flex items-center gap-2">
          {isEditing ? (
            <button
              type="button"
              onClick={() => onRename(critique.id, editingValue)}
              className="rounded-full border border-emerald-500/70 px-3 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-emerald-300 transition hover:bg-emerald-500/10 disabled:opacity-50"
              disabled={isWorking && workingAction?.type === "rename"}
              aria-label="Save new critique title"
            >
              {isWorking && workingAction?.type === "rename" ? "Saving." : "Save"}
            </button>
          ) : (
            <button
              type="button"
              onClick={() => {
                setEditingId(critique.id);
                setEditingValue(critique.jobTitle || "");
              }}
              className="inline-flex items-center gap-1 rounded-full border border-slate-700 px-3 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-slate-300 transition hover:border-indigo-400 hover:text-indigo-200"
              aria-label="Rename critique"
            >
              <IconEdit className="h-4 w-4" />
              Rename
            </button>
          )}
          <button
            type="button"
            onClick={() => onReanalyze(critique.id)}
            className="inline-flex items-center gap-1 rounded-full border border-slate-700 px-3 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-slate-300 transition hover:border-blue-400 hover:text-blue-200 disabled:cursor-not-allowed disabled:opacity-60"
            aria-label="Reanalyze critique"
            disabled={isWorking && workingAction?.type === "reanalyze"}
          >
            <IconRefresh
              className={`h-4 w-4 ${isWorking && workingAction?.type === "reanalyze" ? "animate-spin" : ""}`}
            />
            {isWorking && workingAction?.type === "reanalyze" ? "Updating." : "Reanalyze"}
          </button>
          <button
            type="button"
            onClick={() => onRequestDelete(critique.id)}
            className="inline-flex items-center gap-1 rounded-full border border-rose-600/70 px-3 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-rose-300 transition hover:bg-rose-600/10"
            aria-label="Delete critique"
          >
            <IconTrash className="h-4 w-4" />
            Delete
          </button>
        </div>
      </div>

      <p className="mt-4 text-sm leading-relaxed text-slate-300">{summary}</p>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <div className="space-y-3">
          <p className="text-xs font-semibold uppercase tracking-[0.3em] text-slate-500">Missing Keywords</p>
          <div className="flex flex-wrap gap-2">
            {keywords.length ? (
              keywords.map((keyword) => (
                <span
                  key={keyword}
                  className="rounded-full border border-slate-800/80 bg-slate-950/70 px-3 py-1 text-xs text-slate-200 transition hover:border-blue-500/60"
                  title={`Missing keyword: ${keyword}`}
                >
                  {keyword}
                </span>
              ))
            ) : (
              <span className="text-xs text-slate-500">No missing keywords detected.</span>
            )}
          </div>
        </div>
        <div className="space-y-3">
          <p className="text-xs font-semibold uppercase tracking-[0.3em] text-slate-500">Recommendations</p>
          <ul className="space-y-2 text-sm text-slate-300">
            {recommendations.length ? (
              recommendations.map((item, index) => (
                <li key={index} className="flex gap-2">
                  <span className="mt-1 h-1.5 w-1.5 rounded-full bg-blue-400" />
                  <span>{item}</span>
                </li>
              ))
            ) : (
              <li className="text-xs text-slate-500">No recommendations recorded.</li>
            )}
          </ul>
        </div>
      </div>
    </article>
  );
}

export default function CritiquesPage() {
  const navigate = useNavigate();
  const [critiques, setCritiques] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [sortBy, setSortBy] = useState("updatedAt");
  const [sortOrder, setSortOrder] = useState("desc");
  const [filterTerm, setFilterTerm] = useState("");
  const [keywordFilter, setKeywordFilter] = useState("");
  const [editingId, setEditingId] = useState(null);
  const [editingValue, setEditingValue] = useState("");
  const [workingAction, setWorkingAction] = useState(null);
  const [confirmingDeleteId, setConfirmingDeleteId] = useState(null);

  useEffect(() => {
    let isMounted = true;
    (async () => {
      try {
        const data = await listCritiques();
        if (isMounted) {
          setCritiques(data);
        }
      } catch (err) {
        const message = err.message || "Unable to load critiques.";
        setError(message);
        toast.error(message);
      } finally {
        if (isMounted) setLoading(false);
      }
    })();
    return () => {
      isMounted = false;
    };
  }, []);

  const sortedCritiques = useMemo(() => {
    const term = filterTerm.trim().toLowerCase();
    const keywordTerm = keywordFilter.trim().toLowerCase();
    const filtered = critiques.filter((critique) => {
      const title = (critique.jobTitle || "").toLowerCase();
      const matchesTitle = !term || title.includes(term);
      const matchesKeyword =
        !keywordTerm ||
        (critique.missingKeywords || []).some((keyword) => keyword.toLowerCase().includes(keywordTerm));
      return matchesTitle && matchesKeyword;
    });

    const sorted = [...filtered].sort((a, b) => {
      const direction = sortOrder === "desc" ? -1 : 1;
      const getValue = (critique) => {
        if (sortBy === "score") return critique.matchScore ?? -Infinity;
        if (sortBy === "title") return (critique.jobTitle || "").toLowerCase();
        const date = critique.updatedAt || critique.createdAt;
        return date ? new Date(date).getTime() : 0;
      };
      const valueA = getValue(a);
      const valueB = getValue(b);
      if (valueA < valueB) return -1 * direction;
      if (valueA > valueB) return 1 * direction;
      return 0;
    });

    return sorted;
  }, [critiques, filterTerm, keywordFilter, sortBy, sortOrder]);

  const handleRename = async (id, value) => {
    if (!value.trim()) {
      toast.error("Please provide a title.");
      return;
    }
    setWorkingAction({ type: "rename", id });
    try {
      const updated = await renameCritique(id, value.trim());
      setCritiques((previous) =>
        previous.map((critique) => (critique.id === id ? { ...critique, ...updated } : critique))
      );
      setEditingId(null);
      setEditingValue("");
      toast.success("Critique renamed.");
    } catch (err) {
      toast.error(err.message || "Unable to rename critique.");
    } finally {
      setWorkingAction(null);
    }
  };

  const handleDelete = async (id) => {
    setWorkingAction({ type: "delete", id });
    try {
      await deleteCritique(id);
      setCritiques((previous) => previous.filter((critique) => critique.id !== id));
      toast.success("Critique deleted.");
    } catch (err) {
      toast.error(err.message || "Unable to delete critique.");
    } finally {
      setWorkingAction(null);
      setConfirmingDeleteId(null);
    }
  };

  const handleReanalyze = async (id) => {
    setWorkingAction({ type: "reanalyze", id });
    try {
      const updated = await reanalyzeCritique(id);
      setCritiques((previous) =>
        previous.map((critique) => (critique.id === id ? { ...critique, ...updated } : critique))
      );
      toast.success("Critique refreshed.");
    } catch (err) {
      toast.error(err.message || "Unable to reanalyze critique.");
    } finally {
      setWorkingAction(null);
    }
  };

  const handleOpen = (id) => {
    navigate(`/critiques/${id}`);
  };

  const skeletons = Array.from({ length: 3 }, (_, index) => (
    <div
      key={index}
      className="animate-pulse rounded-3xl border border-slate-800/70 bg-slate-900/50 p-6 shadow-lg shadow-slate-950/30"
    >
      <div className="h-4 w-40 rounded-full bg-slate-800/80" />
      <div className="mt-4 h-3 rounded-full bg-slate-800/60" />
      <div className="mt-3 h-3 rounded-full bg-slate-800/60" />
      <div className="mt-6 grid gap-3 md:grid-cols-2">
        <div className="h-20 rounded-lg bg-slate-800/50" />
        <div className="h-20 rounded-lg bg-slate-800/50" />
      </div>
    </div>
  ));

  return (
    <section className="mx-auto flex max-w-6xl flex-col gap-8 px-6 py-12 text-slate-100">
      <header className="space-y-3 text-center md:text-left">
        <p className="text-xs uppercase tracking-[0.4em] text-blue-400">Insights</p>
        <h1 className="text-3xl font-semibold text-slate-50">Stored Resume Critiques</h1>
        <p className="text-sm text-slate-400 md:max-w-2xl">
          Revisit every analysis, track improvements over time, and quickly re-run critiques as job descriptions evolve.
        </p>
      </header>

      <section className="grid gap-4 rounded-3xl border border-slate-800/70 bg-slate-900/70 p-6 shadow-xl shadow-slate-950/40 md:grid-cols-2 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <div className="flex flex-col gap-4 md:flex-row md:items-end md:gap-6">
          <div className="flex-1">
            <label className="text-xs font-semibold uppercase tracking-[0.3em] text-slate-500">Filter by title</label>
            <input
              value={filterTerm}
              onChange={(event) => setFilterTerm(event.target.value)}
              placeholder="Search critiques."
              className="mt-2 w-full rounded-xl border border-slate-800 bg-slate-950/70 px-3 py-2 text-sm text-slate-100 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/40"
              aria-label="Filter critiques by job title"
            />
          </div>
          <div className="flex-1">
            <label className="text-xs font-semibold uppercase tracking-[0.3em] text-slate-500">Filter by keyword</label>
            <input
              value={keywordFilter}
              onChange={(event) => setKeywordFilter(event.target.value)}
              placeholder="Search missing keywords."
              className="mt-2 w-full rounded-xl border border-slate-800 bg-slate-950/70 px-3 py-2 text-sm text-slate-100 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/40"
              aria-label="Filter critiques by missing keyword"
            />
          </div>
        </div>
        <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-end md:gap-6">
          <div>
            <label className="text-xs font-semibold uppercase tracking-[0.3em] text-slate-500">Sort by</label>
            <select
              value={sortBy}
              onChange={(event) => setSortBy(event.target.value)}
              className="mt-2 w-full rounded-xl border border-slate-800 bg-slate-950/70 px-3 py-2 text-sm text-slate-100 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/40"
              aria-label="Select critique sort option"
            >
              <option value="updatedAt">Last updated</option>
              <option value="score">Match score</option>
              <option value="title">Job title</option>
            </select>
          </div>
          <button
            type="button"
            onClick={() => setSortOrder((prev) => (prev === "desc" ? "asc" : "desc"))}
            className="mt-auto inline-flex items-center gap-2 rounded-full border border-slate-700 px-4 py-2 text-xs font-semibold uppercase tracking-[0.25em] text-slate-300 transition hover:border-blue-400 hover:text-blue-200"
            aria-label={`Toggle sort order to ${sortOrder === "desc" ? "ascending" : "descending"}`}
          >
            {sortOrder === "desc" ? "Newest first" : "Oldest first"}
          </button>
        </div>
      </section>

      {error && (
        <p className="text-center text-sm text-rose-400" role="alert">
          {error}
        </p>
      )}

      {loading ? (
        <div className="grid gap-6">{skeletons}</div>
      ) : sortedCritiques.length ? (
        <div className="grid gap-6">
          {sortedCritiques.map((critique) => (
            <CritiqueCard
              key={critique.id}
              critique={critique}
              onRename={handleRename}
              onRequestDelete={setConfirmingDeleteId}
              onReanalyze={handleReanalyze}
              editingId={editingId}
              editingValue={editingValue}
              setEditingValue={setEditingValue}
              setEditingId={setEditingId}
              workingAction={workingAction}
              onOpen={handleOpen}
            />
          ))}
        </div>
      ) : (
        <div className="rounded-3xl border border-slate-800/70 bg-slate-900/70 p-8 text-center text-sm text-slate-400">
          No critiques yet. Run an analysis to build your insights library.
        </div>
      )}

      {confirmingDeleteId && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-3xl border border-slate-800/70 bg-slate-900/80 p-6 text-center shadow-2xl shadow-slate-950/50">
            <h2 className="text-lg font-semibold text-slate-100">Delete critique?</h2>
            <p className="mt-3 text-sm text-slate-400">
              This will permanently remove the saved analysis. You can always re-run a new critique later.
            </p>
            <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:justify-center">
              <button
                type="button"
                onClick={() => setConfirmingDeleteId(null)}
                className="inline-flex items-center justify-center rounded-full border border-slate-700 px-5 py-2 text-sm font-semibold uppercase tracking-[0.2em] text-slate-200 transition hover:border-slate-500"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => handleDelete(confirmingDeleteId)}
                className="inline-flex items-center justify-center rounded-full border border-rose-600/70 px-5 py-2 text-sm font-semibold uppercase tracking-[0.2em] text-rose-300 transition hover:bg-rose-600/10 disabled:cursor-not-allowed"
                disabled={workingAction?.type === "delete" && workingAction?.id === confirmingDeleteId}
              >
                {workingAction?.type === "delete" && workingAction?.id === confirmingDeleteId ? "Deleting." : "Delete"}
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
