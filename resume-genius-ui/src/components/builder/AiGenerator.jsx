import { useMemo, useState } from "react";
import {
  analyzeResume,
  requestBuilderGeneration,
  requestBuilderPreview,
} from "../../api";
import { useResumeStore } from "../../state/useResumeStore";

const toneModes = ["Corporate Professional", "Creative", "Casual Service-Oriented"];
const fallbackStylePresets = [
  {
    key: "modern",
    name: "Modern Professional",
    description: "Clean sans-serif layout with vibrant color accents.",
    layout: "two_column",
    accent: "#2563eb",
    bulletSymbol: "-",
  },
  {
    key: "classic",
    name: "Classic Executive",
    description: "Serif headings and refined dividers for leadership roles.",
    layout: "single_column",
    accent: "#0f172a",
    bulletSymbol: "-",
  },
  {
    key: "minimalist",
    name: "Minimalist Clean",
    description: "Balanced whitespace and soft palette for strategic thinkers.",
    layout: "two_column",
    accent: "#111827",
    bulletSymbol: "•",
  },
  {
    key: "creative",
    name: "Creative Expression",
    description: "Bold single-column flow with accent bars for storytellers.",
    layout: "single_column",
    accent: "#c026d3",
    bulletSymbol: "◦",
  },
];
const accentPalettes = [
  { value: "#2563eb", label: "Azure" },
  { value: "#6366f1", label: "Indigo" },
  { value: "#10b981", label: "Emerald" },
  { value: "#f97316", label: "Auburn" },
];

export default function AiGenerator() {
  const setResumeMarkdown = useResumeStore((state) => state.setResumeMarkdown);
  const builder = useResumeStore((state) => state.builder);
  const setBuilderState = useResumeStore((state) => state.setBuilderState);
  const userInfo = useResumeStore((state) => state.userInfo);
  const resumeMarkdown = useResumeStore((state) => state.resumeMarkdown);
  const aiAnalysis = useResumeStore((state) => state.aiAnalysis);
  const setLiveHtml = useResumeStore((state) => state.setLiveHtml);
  const setAnalysis = useResumeStore((state) => state.setAnalysis);
  const resumeFileName = useResumeStore((state) => state.resumeFileName);
  const resumeFileData = useResumeStore((state) => state.resumeFileData);
  const setResumeFile = useResumeStore((state) => state.setResumeFile);
  const templatesRegistry = useResumeStore((state) => state.templates);
  const setQualityMetadata = useResumeStore((state) => state.setQualityMetadata);
  const stylePresets = useResumeStore((state) => state.stylePresets);
  const structuredResume = useResumeStore((state) => state.structuredResume);
  const setStructuredResume = useResumeStore((state) => state.setStructuredResume);
  const [jobDescription, setJobDescription] = useState("");
  const [resumeInput, setResumeInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [uploadError, setUploadError] = useState("");

  const templateOptions = useMemo(() => {
    const options = Object.values(templatesRegistry || {});
    if (options.length) return options;
    return [
      {
        key: "modern-clean",
        name: "Modern Clean",
        layout: "two_column",
        accent: "#2563eb",
        description: "Rounded sections with vibrant blue accents for tech-friendly roles.",
      },
      {
        key: "professional-minimal",
        name: "Professional Minimal",
        layout: "single_column",
        accent: "#1f2937",
        description: "Serif headings and neutral palette ideal for consulting and leadership.",
      },
      {
        key: "service-retail",
        name: "Service & Retail Friendly",
        layout: "single_column",
        accent: "#f97316",
        description: "Warm, legible styling tuned for hospitality, retail, and customer success.",
      },
    ];
  }, [templatesRegistry]);

  const handleGenerate = async () => {
    setIsLoading(true);
    try {
      setStructuredResume(null);
      let analysis = aiAnalysis;
      if ((!analysis || !analysis.summary) && jobDescription && (resumeInput || resumeFileData)) {
        try {
          const analyzeResult = await analyzeResume(resumeInput || resumeMarkdown, jobDescription);
          analysis = analyzeResult;
          setAnalysis(analyzeResult);
        } catch (error) {
          console.warn("Auto-analysis failed", error);
        }
      }

      const generationResponse = await requestBuilderGeneration({
        analysis,
        userInfo,
        jobDescription,
        resumeText: resumeInput,
        resume_file_base64: resumeFileData,
        resume_file_name: resumeFileName,
        toneMode: builder.toneMode,
        accentColor: builder.accentColor,
        layout: builder.layout,
        templateKey: builder.templateKey,
        styleKey: builder.styleKey,
      });
      const {
        markdown,
        html,
        templateKey: nextTemplateKey,
        layoutMetadata,
        qualityReport,
        rateIndicator,
        beforeAfter,
        exportable,
      } = generationResponse;
      if (markdown) {
        setResumeMarkdown(markdown);
      }
      if (html) {
        setLiveHtml(html);
      }
      const builderUpdates = {};
      if (nextTemplateKey) {
        builderUpdates.templateKey = nextTemplateKey;
      }
      if (layoutMetadata) {
        builderUpdates.layoutMetadata = layoutMetadata;
        if (layoutMetadata.column_layout) {
          builderUpdates.layout = layoutMetadata.column_layout;
        }
      }
      if (Object.keys(builderUpdates).length) {
        setBuilderState(builderUpdates);
      }
      setQualityMetadata({ qualityReport, rateIndicator, beforeAfter, exportable });
      if (generationResponse.structuredResume) {
        setStructuredResume(generationResponse.structuredResume);
      }
      if (qualityReport && qualityReport.overall_score < 80) {
        console.info("Resume quality below export threshold", qualityReport.overall_score);
      }
    } catch (error) {
      console.error(error);
    } finally {
      setIsLoading(false);
    }
  };

  const handlePreview = async () => {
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
      setLiveHtml(html);
      if (qualityReport) {
        setQualityMetadata({ qualityReport, exportable });
      }
    } catch (error) {
      console.error(error);
    }
  };

  const handleFileUpload = (event) => {
    const file = event.target.files?.[0];
    setUploadError("");
    if (!file) {
      setResumeFile(null, null);
      return;
    }
    const allowedTypes = [
      "application/pdf",
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
      "text/plain",
    ];
    if (!allowedTypes.includes(file.type)) {
      setUploadError("Unsupported file type. Upload PDF, DOCX, or TXT.");
      event.target.value = "";
      return;
    }
    const reader = new FileReader();
    reader.onloadend = () => {
      const base64 = window.btoa(
        new Uint8Array(reader.result)
          .reduce((data, byte) => data + String.fromCharCode(byte), "")
      );
      setResumeFile(file.name, base64);
    };
    reader.readAsArrayBuffer(file);
  };

  const stylePresetList = stylePresets && stylePresets.length ? stylePresets : fallbackStylePresets;

  return (
    <div className="grid gap-4 rounded-xl border border-slate-800 bg-slate-900 px-6 py-5 shadow-lg shadow-slate-950/40">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-slate-100">AI Resume Generator</h2>
        <button
          type="button"
          onClick={handlePreview}
          className="rounded-full bg-slate-800 px-4 py-2 text-sm font-semibold text-slate-200 hover:bg-slate-700"
        >
          Refresh Preview
        </button>
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        <div className="grid gap-2">
          <label htmlFor="ai-job-description" className="text-sm font-semibold text-slate-300">Paste job description</label>
          <textarea id="ai-job-description" aria-describedby="ai-job-description-hint"
            value={jobDescription}
            onChange={(event) => setJobDescription(event.target.value)}
            rows={8}
            className="rounded-xl border border-slate-800 bg-slate-900 px-4 py-3 text-sm text-slate-100 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/40"
          />
          <p id="ai-job-description-hint" className="text-xs text-slate-500">Paste the full job description or a summary of key responsibilities.</p>
        </div>
        <div className="grid gap-2">
          <label htmlFor="ai-resume-input" className="text-sm font-semibold text-slate-300">Paste existing resume (optional)</label>
          <textarea id="ai-resume-input" aria-describedby="ai-resume-input-hint"
            value={resumeInput}
            onChange={(event) => setResumeInput(event.target.value)}
            rows={8}
            className="rounded-xl border border-slate-800 bg-slate-900 px-4 py-3 text-sm text-slate-100 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/40"
          />
          <p id="ai-resume-input-hint" className="text-xs text-slate-500">Optional: provide an existing resume or highlights for AI context.</p>
          <label htmlFor="ai-resume-upload" className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-500">
            or upload PDF/DOCX
          </label>
          <input
            id="ai-resume-upload"
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={handleFileUpload}
            className="rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-xs text-slate-300"
          />
          {uploadError && <p className="text-xs text-red-400">{uploadError}</p>}
          {resumeFileName && !uploadError && (
            <p className="text-xs text-slate-400">Attached: {resumeFileName}</p>
          )}
        </div>
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        <div className="grid gap-2">
          <label className="text-sm font-semibold text-slate-300">Tone</label>
          <div className="grid gap-2 sm:grid-cols-2">
            {toneModes.map((tone) => {
              const isActive = builder.toneMode === tone;
              const base = "rounded-xl border px-3 py-2 text-sm transition";
              const state = isActive
                ? " border-blue-500 bg-blue-500/10 text-blue-200"
                : " border-slate-800 bg-slate-900 text-slate-300 hover:border-slate-700";
              return (
                <button
                  key={tone}
                  type="button"
                  onClick={() => setBuilderState({ toneMode: tone })}
                  className={base + state}
                >
                  {tone}
                </button>
              );
            })}
          </div>
        </div>
        <div className="grid gap-2">
          <label className="text-sm font-semibold text-slate-300">Design Template</label>
          <div className="grid gap-2">
            {templateOptions.map((templateOption) => {
              const isActive = builder.templateKey === templateOption.key;
              return (
                <button
                  key={templateOption.key}
                  type="button"
                  onClick={() =>
                    setBuilderState({
                      templateKey: templateOption.key,
                      layout: templateOption.layout || builder.layout,
                      accentColor: templateOption.accent || builder.accentColor,
                    })
                  }
                  className={
                    "rounded-xl border px-3 py-3 text-left text-sm transition " +
                    (isActive
                      ? "border-blue-500 bg-blue-500/10 text-blue-200 shadow-inner shadow-blue-900/30"
                      : "border-slate-800 bg-slate-900 text-slate-300 hover:border-slate-700")
                  }
                >
                  <div className="font-semibold text-slate-100">{templateOption.name}</div>
                  <div className="text-xs text-slate-400">{templateOption.description}</div>
                </button>
              );
            })}
     </div>
      <div className="mt-6 rounded-2xl border border-slate-800 bg-slate-900/70 p-4 shadow-lg shadow-slate-950/40">
        <div className="mb-3 flex items-center justify-between">
          <p className="text-sm font-semibold text-slate-300">Style Preset</p>
          <p className="text-xs text-slate-500">Customizes layout, accent, and tone cues</p>
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          {stylePresetList.map((preset) => {
            const isActive = builder.styleKey === preset.key;
            return (
              <button
                key={preset.key}
                type="button"
                onClick={() =>
                  setBuilderState({
                    styleKey: preset.key,
                    accentColor: preset.accent || builder.accentColor,
                    layout: preset.layout || builder.layout,
                  })
                }
                className={`rounded-2xl border px-3 py-3 text-left text-sm transition ${
                  isActive
                    ? "border-blue-500 bg-blue-500/10 text-blue-200 shadow-inner shadow-blue-900/30"
                    : "border-slate-800 bg-slate-900 text-slate-300 hover:border-slate-700"
                }`}
              >
                <div className="font-semibold text-slate-100">{preset.name}</div>
                <div className="text-xs text-slate-400">{preset.description}</div>
                <div className="mt-2 text-xs text-slate-500">
                  Layout: {preset.layout} • Bullet: {preset.bulletSymbol}
                </div>
              </button>
            );
          })}
        </div>
      </div>
        </div>
        <div className="grid gap-2">
          <label className="text-sm font-semibold text-slate-300">Accent Color</label>
          <div className="flex flex-wrap gap-2">
            {accentPalettes.map((palette) => (
              <button
                key={palette.value}
                type="button"
                onClick={() => setBuilderState({ accentColor: palette.value })}
                className={
                  "h-8 w-8 rounded-full border-2 transition " +
                  (builder.accentColor === palette.value
                    ? "border-white shadow-lg shadow-blue-500/30"
                    : "border-transparent")
                }
                style={{ backgroundColor: palette.value }}
              >
                <span className="sr-only">{palette.label}</span>
              </button>
            ))}
          </div>
        </div>
        <div className="grid gap-2">
          <label className="text-sm font-semibold text-slate-300">Latest Analysis</label>
          <div className="rounded-xl border border-slate-800 bg-slate-950/40 p-3 text-xs text-slate-300">
            <p>Match score: {aiAnalysis.match_score ?? "n/a"}</p>
            <p>Missing keywords: {(aiAnalysis.missing_keywords || []).join(", ") || "Tracked automatically"}</p>
          </div>
        </div>
      </div>
      <button
        type="button"
        onClick={handleGenerate}
        disabled={isLoading}
        className="rounded-full bg-blue-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-blue-500 disabled:opacity-60"
      >
        {isLoading ? "Generating…" : "Generate with AI"}
      </button>
    </div>
  );
}
