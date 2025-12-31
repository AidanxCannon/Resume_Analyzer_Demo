import { useEffect } from "react";
import GuidedBuilder from "../components/builder/GuidedBuilder";
import ManualEditor from "../components/builder/ManualEditor";
import AiGenerator from "../components/builder/AiGenerator";
import ResumePreview from "../components/builder/ResumePreview";
import VersionHistory from "../components/builder/VersionHistory";
import { useResumeStore } from "../state/useResumeStore";
import { fetchBuilderMetadata, fetchStylePresets, requestBuilderPreview } from "../api";

function ActiveModePanel({ mode }) {
  if (mode === "manual") return <ManualEditor />;
  if (mode === "ai") return <AiGenerator />;
  return <GuidedBuilder />;
}

export default function GeneratePage() {
  const activeMode = useResumeStore((state) => state.builder.activeMode);
  const setBuilderState = useResumeStore((state) => state.setBuilderState);
  const setMetadata = useResumeStore((state) => state.setMetadata);
  const resumeMarkdown = useResumeStore((state) => state.resumeMarkdown);
  const userInfo = useResumeStore((state) => state.userInfo);
  const builder = useResumeStore((state) => state.builder);
  const setLiveHtml = useResumeStore((state) => state.setLiveHtml);
  const setPreviewStatus = useResumeStore((state) => state.setPreviewStatus);
  const setQualityMetadata = useResumeStore((state) => state.setQualityMetadata);
  const setStylePresets = useResumeStore((state) => state.setStylePresets);
  const builderProgress = useResumeStore((state) => state.builder.progress || 0);

  useEffect(() => {
    (async () => {
      try {
        const metadata = await fetchBuilderMetadata();
        setMetadata(metadata);
        const styleData = await fetchStylePresets();
        if (styleData?.stylePresets) {
          setStylePresets(styleData.stylePresets);
        }
      } catch (error) {
        console.warn("Failed to fetch builder metadata", error);
      }
    })();
  }, [setMetadata]);

  useEffect(() => {
    let cancelled = false;
    setPreviewStatus("loading");
    const debounce = window.setTimeout(async () => {
      try {
        const { html, qualityReport, exportable } = await requestBuilderPreview({
          markdown: resumeMarkdown,
          userInfo,
          jobTitle: builder.jobTitle,
          accentColor: builder.accentColor,
          layout: builder.layout,
          templateKey: builder.templateKey,
          toneMode: builder.toneMode,
          styleKey: builder.styleKey,
        });
        if (!cancelled) {
          setLiveHtml(html);
          setPreviewStatus("ready");
          if (qualityReport) {
            setQualityMetadata({ qualityReport, exportable });
          }
        }
      } catch (error) {
        console.warn("Preview bootstrap failed", error);
        if (!cancelled) {
          setPreviewStatus("error", "Live preview is unavailable. Try again in a moment.");
        }
      }
    }, 450);

    return () => {
      cancelled = true;
      window.clearTimeout(debounce);
    };
  }, [
    resumeMarkdown,
    userInfo,
    builder,
    setLiveHtml,
    setPreviewStatus,
    setQualityMetadata,
  ]);

  const modes = [
    { key: "guided", label: "Guided Builder", description: "Step-by-step prompts for every section." },
    { key: "manual", label: "Manual Editor", description: "Edit Markdown directly with layout controls." },
    { key: "ai", label: "AI Generator", description: "Let AI draft or refine your resume instantly." },
  ];

  const renderModeButton = (mode, variant = "sidebar") => {
    const isActive = activeMode === mode.key;
    const baseClasses =
      "rounded-xl px-4 py-2 text-left transition focus:outline-none focus:ring-2 focus:ring-blue-400";
    const activeClasses =
      variant === "tabs"
        ? "bg-blue-600 text-white shadow-md shadow-blue-500/30"
        : "bg-blue-600 text-white shadow-lg shadow-blue-500/30";
    const inactiveClasses =
      variant === "tabs"
        ? "bg-slate-800 text-slate-200 hover:bg-slate-700"
        : "bg-slate-900 text-slate-300 hover:bg-slate-800";

    return (
      <button
        key={mode.key}
        type="button"
        onClick={() => setBuilderState({ activeMode: mode.key })}
        role="tab"
        aria-selected={isActive}
        tabIndex={isActive ? 0 : -1}
        className={`${baseClasses} ${isActive ? activeClasses : inactiveClasses}`}
      >
        <div className="text-sm font-semibold">{mode.label}</div>
        <div className="mt-1 text-xs text-slate-300">
          {mode.description}
        </div>
      </button>
    );
  };

  return (
    <section className="mx-auto flex max-w-7xl flex-col gap-6 px-4 pb-16 pt-8 text-slate-100 sm:px-6">
      <header className="space-y-6 rounded-2xl border border-slate-800 bg-slate-900 px-6 py-5 shadow-lg shadow-slate-950/30">
        <div className="flex flex-col gap-3 md:gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <p className="text-xs uppercase tracking-[0.3em] text-blue-400">Create</p>
            <h1 className="text-3xl font-semibold text-slate-50">Build Your Resume</h1>
            <p className="text-sm text-slate-400">
              Choose how you want to build--guided prompts, manual edits, or AI. We keep your preview and exports in sync.
            </p>
          </div>
          <div className="w-full max-w-sm">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Guided completion</span>
              <span>{builderProgress}%</span>
            </div>
            <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-slate-800">
              <div
                className="h-full rounded-full bg-blue-500 transition-all"
                style={{ width: `${builderProgress}%` }}
              />
            </div>
          </div>
        </div>
        <div className="grid gap-4 text-sm text-slate-300 md:grid-cols-3">
          <div className="rounded-xl bg-slate-900/70 px-4 py-3 shadow-inner shadow-slate-950/40">
            <p className="font-semibold text-slate-200">Lead with impact</p>
            <p className="mt-1 text-xs text-slate-400">
              Use metrics and action verbs--"Increased adoption 32% by simplifying onboarding".
            </p>
          </div>
          <div className="rounded-xl bg-slate-900/70 px-4 py-3 shadow-inner shadow-slate-950/40">
            <p className="font-semibold text-slate-200">Match the job</p>
            <p className="mt-1 text-xs text-slate-400">
              Mirror keywords from the posting so applicant tracking systems highlight your fit.
            </p>
          </div>
          <div className="rounded-xl bg-slate-900/70 px-4 py-3 shadow-inner shadow-slate-950/40">
            <p className="font-semibold text-slate-200">Keep it readable</p>
            <p className="mt-1 text-xs text-slate-400">
              Aim for concise bullets (2-4 per role) and remove first person pronouns.
            </p>
          </div>
        </div>
      </header>

      <div className="flex flex-wrap gap-3 lg:hidden" role="tablist" aria-label="Resume builder modes" aria-orientation="vertical">
        {modes.map((mode) => renderModeButton(mode, "tabs"))}
      </div>

      <div className="flex flex-col gap-6 lg:flex-row">
        <aside className="hidden w-full max-w-[220px] shrink-0 space-y-4 rounded-2xl border border-slate-800 bg-slate-900 p-4 shadow-lg shadow-slate-950/30 lg:block">
          <p className="text-xs font-semibold uppercase tracking-[0.3em] text-slate-500">Modes</p>
          <div className="flex flex-col gap-3" role="tablist" aria-label="Resume builder modes">
            {modes.map((mode) => renderModeButton(mode))}
          </div>
        </aside>

        <div className="flex-1">
          <div className="grid gap-6 md:grid-cols-2">
            <div className="space-y-6">
              <ActiveModePanel mode={activeMode} />
              <VersionHistory />
            </div>
            <div>
              <ResumePreview />
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
