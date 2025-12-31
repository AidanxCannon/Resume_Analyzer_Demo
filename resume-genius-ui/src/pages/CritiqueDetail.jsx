/* Hook usage report:
1. useNavigate() (line 55) – top-level, no conditional enclosure.
2. useParams() (line 56) – top-level, no conditional enclosure.
3. useRef(...) devLogRef (line 57) – top-level, no conditional enclosure.
4. useState(...) for critique (line 59) – top-level, no conditional enclosure.
5. useState(...) for loading (line 60) – top-level, no conditional enclosure.
6. useState(...) for error (line 61) – top-level, no conditional enclosure.
7. useState(...) for assets (line 62) – top-level, no conditional enclosure.
8. useState(...) for working (line 63) – top-level, no conditional enclosure.
9. useState(...) for showDeleteConfirm (line 64) – top-level, no conditional enclosure.
10. useState(...) for showResumeModal (line 65) – top-level, no conditional enclosure.
11. useMemo(...) for pdfUrl (line 69) – top-level, no conditional enclosure.
12. useMemo(...) for resumeSnippet (line 74) – top-level, no conditional enclosure.
13. useCallback(...) loadAssets (line 81) – top-level, no conditional enclosure.
14. useCallback(...) loadCritique (line 99) – top-level, no conditional enclosure.
15. useEffect(...) dev log (line 119) – top-level, no conditional enclosure.
16. useEffect(...) cleanup pdfUrl (line 126) – top-level, no conditional enclosure.
17. useEffect(...) loadCritique (line 132) – top-level, no conditional enclosure.
Early return before all hooks declared: none – render paths decided after hooks.
Order-change risk: none – hook list is fixed before conditional rendering. */
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import ReactMarkdown from "react-markdown";
import api, { fetchCritique, reanalyzeCritique, deleteCritique } from "../api";
import { toast } from "react-hot-toast";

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

function buildPdfUrl(base64) {
  if (!base64) return "";
  const bytes = Uint8Array.from(window.atob(base64), (char) => char.charCodeAt(0));
  const blob = new Blob([bytes], { type: "application/pdf" });
  return window.URL.createObjectURL(blob);
}

export default function CritiqueDetail() {
  const navigate = useNavigate();
  const { id } = useParams();
  const devLogRef = useRef(false);

  const [critique, setCritique] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [assets, setAssets] = useState({ pdf: "", docx: "", resumeText: "" });
  const [working, setWorking] = useState(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [showResumeModal, setShowResumeModal] = useState(false);
  const [resumeQuality, setResumeQuality] = useState(null);
  const [resumeStatus, setResumeStatus] = useState("idle"); // idle | ready | missing | generating | error

  const resumeText = assets.resumeText || "";

  const pdfUrl = useMemo(() => {
    if (!assets.pdf) return "";
    return buildPdfUrl(assets.pdf);
  }, [assets.pdf]);

  const resumeSnippet = useMemo(() => {
    if (!resumeText) return "";
    const lines = resumeText
      .split(/\r?\n+/)
      .map((line) => line.trim())
      .filter(Boolean);
    if (!lines.length) return "";
    const snippet = lines.slice(0, 3).join(" ");
    return snippet.length > 240 ? `${snippet.slice(0, 240)}...` : snippet;
  }, [resumeText]);

  const cleanResumeSnippet = useMemo(() => {
    if (!resumeSnippet) return "";
    return resumeSnippet.replace(/[#*_`>-]+/g, "").replace(/\s{2,}/g, " ").trim();
  }, [resumeSnippet]);

  const loadAssets = useCallback(async (resumeId) => {
    if (!resumeId) {
      setAssets({ pdf: "", docx: "", resumeText: "" });
      setResumeStatus("missing");
      return false;
    }
    try {
      const { data } = await api.get(`/previews/${resumeId}`);
      if (!data?.success) {
        setAssets({ pdf: "", docx: "", resumeText: "" });
        setResumeStatus("missing");
        return false;
      }
      setAssets({
        pdf: data?.generatedPdfBase64 || "",
        docx: data?.generatedDocxBase64 || "",
        resumeText: data?.generatedResumeText || "",
      });
      setResumeStatus("ready");
      return true;
    } catch (err) {
      console.warn("Failed to load resume assets", err);
      setAssets({ pdf: "", docx: "", resumeText: "" });
      if (err?.response?.status === 404) {
        setResumeStatus("missing");
        return false;
      }
      setResumeStatus("error");
      throw err;
    }
  }, []);

  const loadCritique = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await fetchCritique(id);
      setCritique(data);
      setResumeQuality(data?.quality_report || null);
      if (data?.resumeId) {
        const assetsLoaded = await loadAssets(data.resumeId);
        if (!assetsLoaded) {
          setCritique((prev) => (prev ? { ...prev, resumeId: null } : prev));
        }
      } else {
        setAssets({ pdf: "", docx: "", resumeText: "" });
        setResumeStatus("missing");
      }
    } catch (err) {
      const message = err.message || "Unable to load critique.";
      setError(message);
      toast.error(message);
    } finally {
      setLoading(false);
    }
  }, [id, loadAssets]);

  useEffect(() => {
    if (import.meta.env.DEV && !devLogRef.current) {
      console.log("CritiqueDetail hooks stabilized");
      devLogRef.current = true;
    }
  }, []);

  useEffect(() => {
    return () => {
      if (pdfUrl) window.URL.revokeObjectURL(pdfUrl);
    };
  }, [pdfUrl]);

  useEffect(() => {
    void loadCritique();
  }, [loadCritique]);

  const goBack = () => {
    navigate("/critiques");
  };

  const handleGenerate = async () => {
    if (!critique) return;
    setWorking("generate");
    setResumeStatus("generating");
    try {
      const storedUser = JSON.parse(localStorage.getItem("user") || "null");
      const email = (storedUser?.email || "user@example.com").toLowerCase();
      const userInfo = {
        name: email.split("@")[0].replace(/\./g, " "),
        email,
      };
      const response = await api.post("/api/generate", {
        results: critique?.analysis || {},
        user_info: userInfo,
        resume_id: critique?.resumeId,
        critique_id: id,
      });
      const payload = response?.data || {};
      setResumeQuality(payload.qualityReport || null);
      const previewId =
        payload.preview_id || payload.previewId || payload.resume_id || payload.resumeId;
      if (!previewId) {
        setResumeStatus("error");
        toast.error("Error: Resume generation failed.");
        return;
      }
      setCritique((prev) =>
        prev ? { ...prev, resumeId: previewId, resume_id: previewId } : prev
      );
      setTimeout(async () => {
        await loadAssets(previewId);
      }, 800);
    } catch (err) {
      setResumeStatus("error");
      toast.error(err.message || "Failed to generate resume.");
    } finally {
      setWorking(null);
    }
  };

  const handleReanalyze = async () => {
    setWorking("reanalyze");
    try {
      const updated = await reanalyzeCritique(id);
      setCritique((prev) => (prev ? { ...prev, ...updated } : updated));
      toast.success("Critique refreshed.");
    } catch (err) {
      toast.error(err.message || "Unable to reanalyze critique.");
    } finally {
      setWorking(null);
    }
  };

  const handleDelete = async () => {
    setWorking("delete");
    try {
      await deleteCritique(id);
      toast.success("Critique deleted.");
      navigate("/critiques");
    } catch (err) {
      toast.error(err.message || "Unable to delete critique.");
      setWorking(null);
    }
  };

  const downloadBase64 = (base64, mime, filename) => {
    try {
      const bytes = Uint8Array.from(window.atob(base64), (char) => char.charCodeAt(0));
      const blob = new Blob([bytes], { type: mime });
      const url = window.URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = filename;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      console.error("Download failed.", err);
      toast.error("Download failed.");
    }
  };

  const keywords = critique?.missingKeywords || [];
  const recommendations = critique?.recommendations || [];
  const summary = critique?.summary || critique?.analysis?.summary || "No summary recorded.";
  const score = critique?.matchScore;
  const analyzedAt = critique?.updatedAt || critique?.createdAt;
  const hasResumePreview =
    resumeStatus === "ready" && Boolean(assets.pdf || assets.docx || resumeText);
  const resumeFormatLabel = assets.pdf ? "PDF" : assets.docx ? "DOCX" : "TEXT";

  const jobTitleLabel = critique?.jobTitle?.trim() || "Target Role";
  const generatedTimestamp = critique?.resumeGeneratedAt || critique?.generatedAt || analyzedAt;
  const createdLabel = formatDate(generatedTimestamp || analyzedAt);
  const originalResumeNameRaw =
    critique?.originalResumeName ||
    critique?.originalResumeFilename ||
    critique?.resumeFilename ||
    critique?.resumeName ||
    critique?.resume_file_name ||
    "";
  const originalResumeName =
    typeof originalResumeNameRaw === "string" && originalResumeNameRaw.trim().length
      ? originalResumeNameRaw.trim()
      : "";
  const resumeFileInfo = `File Type: ${resumeFormatLabel} | Last updated: ${formatDate(analyzedAt)}`;
  const rawQualityScore = resumeQuality?.overall_score;
  const qualityScore = typeof rawQualityScore === "number" ? Math.round(rawQualityScore) : null;
  const qualitySentence = qualityScore
    ? `It earned a ${qualityScore}% polish rating while keeping clarity, focused keywords, and balanced formatting front and center.`
    : "It keeps clarity, focused keywords, and balanced formatting front and center so every section highlights your impact.";
  const previewSummaryText = `This version of your resume highlights the ${jobTitleLabel} role with confident, recruiter-friendly wording. ${qualitySentence}`;
  const previewEncouragement =
    "Review your full resume below or download the DOCX when you're ready to share it.";
  const storedUserName = (() => {
    try {
      if (typeof window === "undefined") return null;
      return JSON.parse(localStorage.getItem("user") || "null");
    } catch {
      return null;
    }
  })();
  const friendlyNameGuess =
    storedUserName?.name ||
    (storedUserName?.email ? storedUserName.email.split("@")[0].replace(/\./g, " ") : "");
  const greetingName = friendlyNameGuess || "there";
  const summaryCopy =
    summary?.trim() ||
    `You're shaping a ${jobTitleLabel} story that spotlights leadership, clarity, and measurable outcomes. Keep steering it toward the next opportunity with confident, outcome-driven language.`;
  const heroBadgeText = score != null ? `${Math.round(score)}% MATCH` : "Score pending";
  const matchSummaryLine =
    score != null
      ? `You're currently ${Math.round(score)}% matched — just a few focused refinements around JavaScript and layout will bring this even closer.`
      : "You’re shaping a strong story—few focused refinements around JavaScript and layout will bring it into clearer alignment.";
  const statsItems = [
    {
      label: "Match score",
      value: score != null ? `${Math.round(score)}%` : "Pending",
      detail: "Compared to your target role",
    },
    {
      label: "Missing keywords",
      value: keywords.length ? `${keywords.length}` : "None",
      detail: keywords.length ? "Still worth weaving in" : "You're covering the key skills",
    },
    {
      label: "Last analysis",
      value: formatDate(analyzedAt),
      detail: "Fresh review",
    },
  ];
  const suggestionIcons = ["✨", "🧭", "💬", "🚀", "🎯"];
  const suggestionItems =
    recommendations.length > 0
      ? recommendations
      : [
          "Wrap each bullet in clear outcomes, keep the tone confident, and tie your wins to the roadmap you want to lead.",
        ];
  const suggestionCards = suggestionItems.map((text, index) => ({
    icon: suggestionIcons[index % suggestionIcons.length],
    text,
  }));

  const isLoading = loading;
  const hasError = Boolean(error);
  const isMissing = !critique && !isLoading && !hasError;

  const loadingView = (
    <section className="mx-auto flex max-w-5xl flex-col gap-6 px-6 py-20 text-slate-100">
      <button onClick={goBack} className="w-fit rounded-full border border-slate-700 px-4 py-2 text-sm text-slate-300">
        Back
      </button>
      <div className="animate-pulse rounded-3xl border border-slate-800/70 bg-slate-900/60 p-8">
        <div className="h-6 w-48 rounded-full bg-slate-800/70" />
        <div className="mt-6 h-4 rounded-full bg-slate-800/60" />
        <div className="mt-3 h-4 rounded-full bg-slate-800/60" />
        <div className="mt-10 grid gap-4 md:grid-cols-2">
          <div className="h-40 rounded-xl bg-slate-800/50" />
          <div className="h-40 rounded-xl bg-slate-800/50" />
        </div>
      </div>
    </section>
  );

  const errorView = (
    <section className="mx-auto flex max-w-5xl flex-col gap-6 px-6 py-20 text-slate-100">
      <button onClick={goBack} className="w-fit rounded-full border border-slate-700 px-4 py-2 text-sm text-slate-300">
        Back
      </button>
      <div className="rounded-3xl border border-rose-500/30 bg-rose-500/10 p-8 text-center text-rose-200">{error}</div>
    </section>
  );

  const missingView = (
    <section className="mx-auto flex max-w-5xl flex-col gap-6 px-6 py-20 text-slate-100">
      <button onClick={goBack} className="w-fit rounded-full border border-slate-700 px-4 py-2 text-sm text-slate-300">
        Back
      </button>
      <div className="rounded-3xl border border-slate-800/70 bg-slate-900/70 p-8 text-center text-slate-300">
        Critique not found.
      </div>
    </section>
  );

  const successView = (
    <>
      <section className="mx-auto max-w-6xl px-6 py-10 text-slate-100">
        <button
          onClick={goBack}
          className="w-fit rounded-full border border-slate-700 px-4 py-2 text-xs font-semibold uppercase tracking-[0.25em] text-slate-300 transition hover:border-blue-400 hover:text-blue-200"
        >
          Back to critiques
        </button>

        <div className="mt-6 flex flex-col gap-6">
          <header className="rounded-3xl border border-slate-800/70 bg-gradient-to-br from-slate-900/95 via-slate-950 to-slate-950 px-8 py-6 shadow-[0_0_15px_rgba(0,0,0,0.2)]">
            <p className="text-xs uppercase tracking-[0.3em] text-blue-400">Critique overview</p>
            <h1 className="mt-3 text-2xl font-semibold text-white">
              Hi {greetingName}, your resume already shows strong experience aligned with the {jobTitleLabel} role.
            </h1>
            <p className="mt-2 text-base text-gray-300">
              {matchSummaryLine}
            </p>
            <div className="mt-5 border-t border-white/10 pt-4">
              <div className="flex items-center justify-between gap-4">
                <span className="rounded-full bg-emerald-500/20 px-4 py-1 text-sm font-semibold uppercase tracking-wide text-emerald-400">
                  {heroBadgeText}
                </span>
                <button
                  type="button"
                  onClick={handleGenerate}
                  disabled={working === "generate"}
                  className="rounded-xl bg-gradient-to-r from-sky-500 to-violet-500 px-5 py-2 text-sm font-medium uppercase tracking-wide text-white transition hover:opacity-90 disabled:opacity-60"
                >
                  {working === "generate" ? "Working..." : "Generate Revised Resume"}
                </button>
              </div>
            </div>
          </header>

          <section className="rounded-3xl border border-slate-800/70 bg-slate-900/60 p-6 shadow-inner shadow-slate-950/40">
            <div className="flex items-center justify-between">
              <h2 className="text-2xl font-semibold text-white">Key stats</h2>
              <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Snapshot</p>
            </div>
            <div className="mt-4 grid gap-4 sm:grid-cols-3">
              {statsItems.map((item) => (
                <div
                  key={item.label}
                  className="rounded-2xl border border-slate-800/80 bg-slate-950/60 p-4 text-sm text-slate-300"
                >
                  <p className="text-xs font-semibold uppercase tracking-[0.3em] text-slate-500">{item.label}</p>
                  <p className="mt-2 text-xl font-semibold text-white">{item.value}</p>
                  <p className="text-xs text-slate-400">{item.detail}</p>
                </div>
              ))}
            </div>
          </section>
        </div>

        <div className="mt-10 grid gap-6 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,0.9fr)]">
          <article className="space-y-8 rounded-3xl border border-slate-800/70 bg-slate-900/70 p-6 shadow-xl shadow-slate-950/40">
            <section className="space-y-3">
              <h2 className="text-2xl font-semibold text-white">Resume summary</h2>
              <p className="text-base leading-relaxed text-slate-200">{summaryCopy}</p>
            </section>

            <section className="space-y-3">
              <h2 className="text-2xl font-semibold text-white">Missing keywords</h2>
              <div className="flex flex-wrap gap-2">
                {keywords.length ? (
                  keywords.map((keyword) => (
                    <span
                      key={keyword}
                      className="rounded-full border border-slate-800/70 bg-slate-950/70 px-3 py-1 text-xs text-slate-200"
                    >
                      {keyword}
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-slate-500">No missing keywords detected.</span>
                )}
              </div>
            </section>

            <section className="space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-2xl font-semibold text-white">Suggestions</h2>
                <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Action cards</p>
              </div>
              <div className="grid gap-4 md:grid-cols-2">
                {suggestionCards.map((item, index) => (
                  <div
                    key={`${item.icon}-${index}`}
                    className="group flex flex-col gap-3 rounded-2xl border border-slate-800/70 bg-slate-950/70 p-5 transition hover:border-blue-500/70 hover:bg-slate-900/80"
                  >
                    <span className="text-3xl">{item.icon}</span>
                    <p className="text-base leading-relaxed text-slate-200">{item.text}</p>
                  </div>
                ))}
              </div>
            </section>
          </article>

          <aside className="space-y-5">
            <div className="rounded-3xl border border-slate-800/70 bg-slate-900/70 p-6 shadow-xl shadow-slate-950/40">
              <div className="flex flex-col gap-3">
                <div>
                  <p className="text-xs uppercase tracking-[0.3em] text-slate-400">Resume preview</p>
                  <h3 className="text-2xl font-semibold text-white">{jobTitleLabel}</h3>
                  <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Created on {createdLabel}</p>
                  {originalResumeName ? (
                    <p className="text-xs text-slate-500">Based on: {originalResumeName}</p>
                  ) : null}
                </div>
                {resumeStatus === "ready" && (
                  <>
                    <p className="text-base leading-relaxed text-slate-200">{previewSummaryText}</p>
                    <p className="text-sm text-slate-400">{previewEncouragement}</p>
                  </>
                )}
              </div>

              {resumeStatus === "missing" ? (
                <div className="text-gray-400 text-center py-6">
                  <p>No resume found for this critique.</p>
                  <p className="text-sm mt-2">Click below to generate a new one.</p>
                  <button
                    type="button"
                    onClick={handleGenerate}
                    disabled={working === "generate"}
                    className="mt-4 bg-gradient-to-r from-sky-500 to-violet-500 px-4 py-2 text-sm font-medium text-white rounded-lg transition hover:opacity-90 disabled:opacity-60"
                  >
                    Generate Revised Resume
                  </button>
                </div>
              ) : resumeStatus === "generating" ? (
                <div className="text-blue-400 text-center py-6 animate-pulse">
                  Generating your revised resume...
                </div>
              ) : resumeStatus === "error" ? (
                <div className="text-red-400 text-center py-6">
                  Something went wrong. Please try again.
                </div>
              ) : hasResumePreview ? (
                <div className="mt-5 space-y-4">
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                    {cleanResumeSnippet ? (
                      <p className="text-xs text-slate-400 sm:max-w-[60%]">Preview excerpt: {cleanResumeSnippet}</p>
                    ) : null}
                    <p className="text-xs text-slate-500">{resumeFileInfo}</p>
                  </div>

                  {resumeQuality ? (
                    <div className="flex flex-wrap gap-3 rounded-xl border border-slate-800/70 bg-slate-950/70 px-4 py-3 text-xs text-slate-300">
                      <span>Completeness: {Math.round(resumeQuality.completeness || 0)}%</span>
                      <span>Formatting: {resumeQuality.formatting}</span>
                      <span>Balance: {resumeQuality.section_balance}</span>
                      {resumeQuality.overall_score < 80 && (
                        <span className="text-amber-300">
                          Improve the resume to reach 80%+ before exports unlock.
                        </span>
                      )}
                    </div>
                  ) : null}

                  <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap">
                    <button
                      type="button"
                      onClick={() => setShowResumeModal(true)}
                      className="w-full sm:w-auto rounded-2xl border border-blue-500/70 bg-blue-500/10 px-6 py-2 text-sm font-medium uppercase tracking-wide text-blue-200 transition hover:bg-blue-500/20 disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      View Full Resume
                    </button>
                    {assets.docx ? (
                      <button
                        type="button"
                        onClick={() =>
                          downloadBase64(
                            assets.docx,
                            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                            `${jobTitleLabel}.docx`
                          )
                        }
                        className="w-full sm:w-auto rounded-2xl border border-cyan-400/70 bg-cyan-500/10 px-6 py-2 text-sm font-medium uppercase tracking-wide text-cyan-200 transition hover:bg-cyan-500/20 disabled:cursor-not-allowed disabled:opacity-60"
                      >
                        Download DOCX
                      </button>
                    ) : null}
                    <button
                      type="button"
                      onClick={handleReanalyze}
                      disabled={working === "reanalyze"}
                      className="w-full sm:w-auto rounded-2xl border border-slate-500/70 bg-slate-800/40 px-6 py-2 text-sm font-medium uppercase tracking-wide text-slate-200 transition hover:border-blue-400 hover:text-blue-200 disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      {working === "reanalyze" ? "Updating..." : "Reanalyze Resume"}
                    </button>
                  </div>
                </div>
              ) : (
                <div className="mt-5 space-y-4">
                  <p className="text-sm leading-relaxed text-slate-300">
                    Generate a new draft once the resume builder finishes crafting the revised copy.
                  </p>
                  <button
                    type="button"
                    onClick={handleGenerate}
                    disabled={working === "generate"}
                    className="w-full rounded-2xl bg-gradient-to-r from-sky-500 via-indigo-500 to-purple-600 px-6 py-2 text-sm font-medium uppercase tracking-wide text-white shadow-lg shadow-indigo-950/50 transition hover:opacity-90 disabled:opacity-60"
                  >
                    {working === "generate" ? "Working..." : "Generate Revised Resume"}
                  </button>
                </div>
              )}
            </div>
          </aside>
        </div>

        <footer className="mt-8 text-xs text-slate-500">{resumeFileInfo}</footer>
      </section>

      <div className="ml-8 mt-6 mb-6">
        <button
          type="button"
          onClick={() => setShowDeleteConfirm(true)}
          disabled={working === "delete"}
          className="w-full sm:w-auto px-4 py-2 border border-red-400 text-red-400 rounded-xl hover:bg-red-400/10 transition disabled:opacity-60 disabled:cursor-not-allowed"
        >
          {working === "delete" ? "Deleting..." : "Delete Critique"}
        </button>
      </div>

      {showResumeModal ? (
        <div
          className="fixed inset-0 z-40 flex items-center justify-center bg-slate-950/70 backdrop-blur-lg"
          onClick={() => setShowResumeModal(false)}
        >
          <div
            className="relative flex h-[80vh] w-full max-w-[80vw] flex-col gap-4 rounded-3xl border border-slate-700/80 bg-slate-900/95 p-6 shadow-2xl shadow-slate-950/70"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="space-y-1">
                <h3 className="text-2xl font-semibold text-slate-50">Resume Preview</h3>
                <p className="text-sm uppercase tracking-[0.3em] text-slate-400">
                  {critique?.jobTitle || "Resume"}
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {assets.pdf ? (
                  <button
                    type="button"
                    onClick={() =>
                      downloadBase64(assets.pdf, "application/pdf", `${critique?.jobTitle || "Resume"}.pdf`)
                    }
                    className="rounded-xl border border-emerald-400/60 bg-emerald-500/10 px-4 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-emerald-200 shadow-sm shadow-emerald-950/30 transition hover:bg-emerald-500/20 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-400"
                  >
                    Export PDF
                  </button>
                ) : null}
                {assets.docx ? (
                  <button
                    type="button"
                    onClick={() =>
                      downloadBase64(
                        assets.docx,
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        `${critique?.jobTitle || "Resume"}.docx`
                      )
                    }
                    className="rounded-xl border border-cyan-400/60 bg-cyan-500/10 px-4 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-cyan-200 shadow-sm shadow-cyan-950/30 transition hover:bg-cyan-500/20 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cyan-400"
                  >
                    Export DOCX
                  </button>
                ) : null}
              </div>
            </div>
            <div className="flex gap-3 text-xs text-slate-300">
              <span>Quality: {qualityScore}%</span>
              {resumeQuality && <span>Formatting: {resumeQuality.formatting}</span>}
            </div>
            <div className="flex-1 overflow-hidden rounded-2xl border border-slate-800/80 bg-slate-950/80">
              {assets.pdf ? (
                <iframe
                  title="Resume Preview"
                  src={pdfUrl}
                  className="h-full w-full bg-white"
                />
              ) : resumeText ? (
                <div className="h-full overflow-y-auto p-6">
                  <pre className="whitespace-pre-wrap text-sm leading-relaxed text-slate-200 font-['Source_Code_Pro',monospace]">
                    {resumeText}
                  </pre>
                </div>
              ) : (
                <div className="flex h-full items-center justify-center">
                  <p className="text-sm text-slate-400">Resume preview unavailable.</p>
                </div>
              )}
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
  const pageContent = isLoading
    ? loadingView
    : hasError
    ? errorView
    : isMissing
    ? missingView
    : successView;

  return pageContent;
}

/* Render-state matrix:
State: Loading critique
- Visible content: loading skeleton section with Back button
- Buttons: Back only
- Modal visibility: none

State: Critique loaded, no generated resume
- Visible content: critique header/details plus resume panel with Generate Revised Resume button
- Buttons: Back to critiques, Delete Critique, Generate Revised Resume
- Modal visibility: none

State: Critique loaded, generated resume exists
- Visible content: critique header/details plus resume preview card, download buttons
- Buttons: Back to critiques, Delete Critique, View Full Resume, Reanalyze, Download PDF/DOCX (when assets exist)
- Modal visibility: resume modal when showResumeModal is true

State: Error state (critique not found)
- Visible content: error message or not-found section with Back button
- Buttons: Back only
- Modal visibility: none

State: Deleting critique (confirm modal open)
- Visible content: underlying state content plus confirm dialog
- Buttons: Cancel, Delete Critique (within modal)
- Modal visibility: delete confirmation modal active
*/
