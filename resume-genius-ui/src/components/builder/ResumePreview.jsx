import { useMemo, useState } from "react";
import { requestBuilderExport, requestBuilderPreview } from "../../api";
import { useResumeStore } from "../../state/useResumeStore";

const STORAGE_KEY = "resume-builder-drafts";

function downloadFile(base64, fileName, mimeType) {
  if (!base64) return;
  const binary = window.atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < binary.length; index += 1) {
    bytes[index] = binary.charCodeAt(index);
  }
  const blob = new Blob([bytes], { type: mimeType });
  const url = window.URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = fileName;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.URL.revokeObjectURL(url);
}

export default function ResumePreview() {
  const resumeMarkdown = useResumeStore((state) => state.resumeMarkdown);
  const liveHtml = useResumeStore((state) => state.liveHtml);
  const builder = useResumeStore((state) => state.builder);
  const userInfo = useResumeStore((state) => state.userInfo);
  const addVersion = useResumeStore((state) => state.addVersion);
  const previewStatus = useResumeStore((state) => state.previewStatus);
  const previewStatusMessage = useResumeStore((state) => state.previewStatusMessage);
  const setLiveHtml = useResumeStore((state) => state.setLiveHtml);
  const qualityReport = useResumeStore((state) => state.qualityReport);
  const rateIndicator = useResumeStore((state) => state.rateIndicator);
  const beforeAfter = useResumeStore((state) => state.beforeAfter);
  const exportable = useResumeStore((state) => state.exportable);
  const setQualityMetadata = useResumeStore((state) => state.setQualityMetadata);

  const [isDownloading, setIsDownloading] = useState(false);
  const [isSavingDraft, setIsSavingDraft] = useState(false);
  const [alert, setAlert] = useState(null);
  const [showFullPreview, setShowFullPreview] = useState(false);
  const [modalView, setModalView] = useState("after");

  const previewHtml = useMemo(() => {
    if (!liveHtml) return "";
    if (builder.includeHeadshot) return liveHtml;
    return liveHtml.replace(
      "</head>",
      "<style>.resume__headshot{display:none!important;}</style></head>"
    );
  }, [liveHtml, builder.includeHeadshot]);

  const canOpenFullPreview = useMemo(
    () => Boolean(previewHtml || resumeMarkdown),
    [previewHtml, resumeMarkdown]
  );

  const qualityScore = Math.round(qualityReport?.overall_score ?? 0);

  const saveDraft = async () => {
    setIsSavingDraft(true);
    setAlert(null);
    try {
      const payload = {
        savedAt: new Date().toISOString(),
        resumeMarkdown,
        userInfo,
        builder,
      };
      const existing = JSON.parse(window.localStorage.getItem(STORAGE_KEY) || "[]");
      const nextDrafts = [payload, ...existing].slice(0, 10);
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(nextDrafts));
      addVersion(builder.jobTitle || "Draft Snapshot");
      setAlert({
        type: "success",
        message: "Draft saved locally. Restore from Versions when needed.",
      });
    } catch (error) {
      setAlert({ type: "error", message: error.message || "Unable to save draft." });
    } finally {
      setIsSavingDraft(false);
    }
  };

  const refreshPreviewHtml = async () => {
      const result = await requestBuilderPreview({
        markdown: resumeMarkdown,
        userInfo,
        jobTitle: builder.jobTitle,
        accentColor: builder.accentColor,
        layout: builder.layout,
        templateKey: builder.templateKey,
        toneMode: builder.toneMode,
      });
    if (result.qualityReport) {
      setQualityMetadata({
        qualityReport: result.qualityReport,
        exportable: result.exportable,
      });
    }
    return result.html;
  };

  const handlePreview = async () => {
    try {
      const html = await refreshPreviewHtml();
      if (html) {
        setLiveHtml(html);
      }
    } catch (error) {
      console.error(error);
      setAlert({ type: "error", message: error.message || "Unable to refresh preview." });
    }
  };

  const handleDownload = async () => {
    if (!exportable || (qualityReport && qualityReport.overall_score < 80)) {
      setAlert({
        type: "error",
        message: "Resume quality must reach 80% or higher before exporting.",
      });
      return;
    }

    setIsDownloading(true);
    setAlert(null);
    try {
      const response = await requestBuilderExport({
        markdown: resumeMarkdown,
        userInfo,
        jobTitle: builder.jobTitle,
        accentColor: builder.accentColor,
        layout: builder.layout,
        templateKey: builder.templateKey,
        toneMode: builder.toneMode,
      });

      if (response.qualityReport) {
        setQualityMetadata({
          qualityReport: response.qualityReport,
          exportable: response.exportable,
        });
      }

      const baseName = (builder.jobTitle || "resume").toLowerCase().replace(/\s+/g, "-");
      if (response.zip_base64) {
        downloadFile(response.zip_base64, `${baseName}-bundle.zip`, "application/zip");
      } else if (response.docx_base64) {
        downloadFile(response.docx_base64, `${baseName}.docx`, "application/vnd.openxmlformats-officedocument.wordprocessingml.document");
      }
      if (response.pdf_base64) {
        downloadFile(response.pdf_base64, `${baseName}.pdf`, "application/pdf");
      }

      setAlert({
        type: "success",
        message: "Export bundle downloaded. Share or submit with confidence.",
      });
    } catch (error) {
      if (error.details?.qualityReport) {
        setQualityMetadata({
          qualityReport: error.details.qualityReport,
          exportable: error.details.exportable ?? false,
        });
      }
      setAlert({
        type: "error",
        message: error.message || "Unable to export resume. Address the feedback and try again.",
      });
    } finally {
      setIsDownloading(false);
    }
  };

  return (
    <div className="flex h-full flex-col rounded-xl border border-slate-800 bg-slate-900 px-6 py-5 shadow-lg shadow-slate-950/40">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-100">Live Preview</h2>
          <p className="text-xs text-slate-400">
            Edits sync automatically. Export once the polish score passes quality checks.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={saveDraft}
            disabled={isSavingDraft}
            className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-indigo-500 disabled:cursor-not-allowed disabled:bg-indigo-600/60"
          >
            {isSavingDraft ? "Saving…" : "Save Draft"}
          </button>
          <button
            type="button"
            onClick={handleDownload}
            disabled={isDownloading || !exportable}
            className="rounded-md bg-emerald-500/90 px-4 py-2 text-sm font-semibold text-slate-950 transition hover:bg-emerald-500 disabled:cursor-not-allowed disabled:bg-slate-800/80 disabled:text-slate-500"
          >
            {isDownloading ? "Exporting…" : "Export Bundle"}
          </button>
        </div>
      </div>

      {alert && (
        <p
          className={`mt-3 rounded-xl border px-4 py-2 text-xs ${
            alert.type === "error"
              ? "border-red-500/40 bg-red-500/10 text-red-200"
              : "border-emerald-500/30 bg-emerald-500/10 text-emerald-200"
          }`}
        >
          {alert.message}
        </p>
      )}

      {qualityReport && (
        <div className="mt-4 flex flex-wrap items-center gap-4 rounded-xl border border-slate-800 bg-slate-900/70 px-4 py-3 shadow-inner shadow-slate-950/30">
          <div>
            <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Resume polish</p>
            <p className="text-3xl font-semibold text-slate-50">{qualityScore}%</p>
          </div>
          <div className="flex flex-col gap-1 text-xs text-slate-400">
            <span>Completeness: {Math.round(qualityReport.completeness || 0)}%</span>
            <span>Formatting: {qualityReport.formatting}</span>
            <span>Balance: {qualityReport.section_balance}</span>
          </div>
          {rateIndicator && (
            <div className="flex flex-col gap-1 text-xs text-slate-300">
              <span className="font-semibold text-slate-100">Improvement</span>
              <span>{rateIndicator.percentage}% • {rateIndicator.label}</span>
            </div>
          )}
          {!exportable && (
            <div className="rounded-full border border-amber-400/60 bg-amber-500/10 px-3 py-1 text-xs font-semibold uppercase tracking-[0.2em] text-amber-200">
              Improve to 80%+ to unlock exports
            </div>
          )}
        </div>
      )}

      <div className="mt-4 rounded-xl border border-slate-800 bg-slate-900/70 p-3 text-xs text-slate-300">
        {previewStatus === "idle" && <span>Start editing to generate a formatted preview.</span>}
        {previewStatus === "loading" && <span>Rendering live preview…</span>}
        {previewStatus === "ready" && <span>Preview updated. Use the builder to keep refining.</span>}
        {previewStatus === "error" && <span>{previewStatusMessage}</span>}
      </div>

      <div className="mt-4 flex flex-1 flex-col gap-4">
        <div className="flex flex-col gap-4 rounded-xl border border-slate-800/70 bg-slate-900/70 p-6 shadow-inner shadow-slate-950/30">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-col gap-1">
              <h3 className="text-xs font-semibold uppercase tracking-[0.3em] text-slate-400">
                Preview Snapshot
              </h3>
              <p className="text-sm text-slate-300">
                View the AI-polished resume and switch to the original for quick comparisons.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={handlePreview}
                className="rounded-full border border-slate-700 px-4 py-2 text-xs font-semibold uppercase tracking-[0.25em] text-slate-300 transition hover:border-blue-400 hover:text-blue-200"
              >
                Refresh Preview
              </button>
              <button
                type="button"
                onClick={() => {
                  setShowFullPreview(true);
                  setModalView("after");
                }}
                disabled={!canOpenFullPreview}
                className="rounded-full border border-blue-500/70 px-4 py-2 text-xs font-semibold uppercase tracking-[0.25em] text-blue-200 transition hover:bg-blue-600/10 disabled:cursor-not-allowed disabled:border-slate-700 disabled:text-slate-500"
              >
                View Full Resume
              </button>
            </div>
          </div>

          <div className="flex flex-col gap-3 rounded-2xl border border-slate-800/70 bg-slate-950/70 p-4">
            <div className="text-sm font-semibold text-slate-100">{builder.jobTitle}</div>
            <div className="text-xs text-slate-400">
              Last refreshed preview reflects the current template and tone.
          </div>
        </div>
      </div>
    </div>

      {structuredResume && (
        <div className="mt-4 rounded-2xl border border-slate-800/70 bg-slate-900/70 p-4 shadow-inner shadow-slate-950/30">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-semibold uppercase tracking-[0.3em] text-slate-400">
              Structured Outline
            </h3>
            <span className="text-xs text-slate-500">
              Mirrors the parsed sections for consistency
            </span>
          </div>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {(structuredResume.sections || []).map((section) => (
              <div key={section.title} className="rounded-xl border border-slate-800/60 bg-slate-950/60 p-3">
                <p className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">
                  {section.title}
                </p>
                <ul className="mt-2 space-y-1 text-xs text-slate-300">
                  {section.items.slice(0, 4).map((item, index) => (
                    <li key={`${section.title}-${index}`}>{item}</li>
                  ))}
                  {section.items.length > 4 && (
                    <li className="text-slate-500">...and {section.items.length - 4} more</li>
                  )}
                </ul>
              </div>
            ))}
          </div>
        </div>
      )}

      {showFullPreview ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 backdrop-blur-lg">
          <div className="relative flex h-[80vh] w-full max-w-[80vw] flex-col gap-4 rounded-3xl border border-slate-700/80 bg-slate-900/95 p-6 shadow-2xl shadow-slate-950/70">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="space-y-1">
                <h3 className="text-2xl font-semibold text-slate-50">Resume Preview</h3>
                <p className="text-xs uppercase tracking-[0.3em] text-slate-400">{builder.jobTitle}</p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => setModalView("after")}
                  className={`rounded-full border px-3 py-1 text-xs uppercase tracking-[0.2em] transition ${
                    modalView === "after"
                      ? "border-blue-400 bg-blue-500/10 text-blue-200"
                      : "border-slate-700 text-slate-300 hover:border-blue-400 hover:text-blue-200"
                  }`}
                >
                  Improved
                </button>
                <button
                  type="button"
                  onClick={() => setModalView("before")}
                  className={`rounded-full border px-3 py-1 text-xs uppercase tracking-[0.2em] transition ${
                    modalView === "before"
                      ? "border-blue-400 bg-blue-500/10 text-blue-200"
                      : "border-slate-700 text-slate-300 hover:border-blue-400 hover:text-blue-200"
                  }`}
                >
                  Original
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowFullPreview(false);
                    setModalView("after");
                  }}
                  className="rounded-full border border-slate-700 px-4 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-slate-200 transition hover:border-blue-400 hover:text-blue-200"
                >
                  Close
                </button>
              </div>
            </div>

            <div className="flex gap-3 text-xs text-slate-300">
              <span>Quality: {qualityScore}%</span>
              {qualityReport && <span>Formatting: {qualityReport.formatting}</span>}
            </div>

            <div className="flex-1 overflow-hidden rounded-2xl border border-slate-800/80 bg-slate-950/80">
              {modalView === "before" ? (
                <div className="h-full overflow-y-auto p-6">
                  <pre className="whitespace-pre-wrap text-sm leading-relaxed text-slate-200 font-['Source_Code_Pro',monospace]">
                    {beforeAfter?.before?.trim() || "Original resume not available."}
                  </pre>
                </div>
              ) : previewHtml ? (
                <iframe title="Resume Preview" srcDoc={previewHtml} className="h-full w-full bg-white" />
              ) : (
                <div className="flex h-full items-center justify-center p-6">
                  <p className="text-base text-slate-200">Preview not available yet.</p>
                </div>
              )}
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
