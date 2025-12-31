import { useMemo, useRef, useState } from "react";
import { useResumeStore } from "../../state/useResumeStore";

const LAYOUT_OPTIONS = [
  { value: "single_column", label: "Single Column", description: "Classic, recruiter-friendly layout." },
  { value: "two_column", label: "Dual Column", description: "Highlight skills alongside experience." },
  { value: "compact", label: "Compact ATS", description: "Condensed for applicant tracking systems." },
  { value: "executive", label: "Executive", description: "Wide margins and emphasis on leadership." },
];

const ACCENT_OPTIONS = [
  { value: "#3b82f6", label: "Azure" },
  { value: "#10b981", label: "Emerald" },
  { value: "#6366f1", label: "Indigo" },
  { value: "#ef4444", label: "Coral" },
  { value: "#0f172a", label: "Midnight" },
];

const MARGIN_OPTIONS = [
  { value: "comfortable", label: "Comfortable" },
  { value: "standard", label: "Standard" },
  { value: "compact", label: "Compact" },
];

const SNIPPET_LIBRARY = [
  {
    heading: "Achievement Bullets",
    description: "Use action verbs plus metrics to show impact.",
    items: [
      "- Drove a [metric]% increase in [metric] by launching [initiative].",
      "- Automated [process], saving [X] hours per week for the team.",
      "- Partnered with [stakeholders] to deliver [project] on an accelerated schedule.",
    ],
  },
  {
    heading: "Collaboration & Leadership",
    description: "Show the human side of teamwork.",
    items: [
      "- Mentored a cohort of [X] engineers, improving onboarding satisfaction to [metric]%.",
      "- Facilitated discovery workshops with design, product, and data teams to prioritise roadmap bets.",
      "- Championed inclusive practices that lifted employee engagement by [metric]%.",
    ],
  },
  {
    heading: "Customer & Outcomes",
    description: "Tie work back to customer or business value.",
    items: [
      "- Reduced support tickets by [metric]% through clearer in-app onboarding flows.",
      "- Converted [metric]% of beta users to paying customers within [timeframe].",
      "- Delivered accessibility upgrades that opened the product to [metric] new users.",
    ],
  },
];

const PRO_TIPS = [
  "Keep paragraphs short--recruiters skim in under 30 seconds.",
  'Use first-person implied voice (no "I") and present tense for current roles.',
  "Group technologies by theme (Frontend, Cloud, Data) to make scanning easier.",
  "Export in PDF for applications, but keep the DOCX handy for edits.",
];

export default function ManualEditor() {
  const resumeMarkdown = useResumeStore((state) => state.resumeMarkdown);
  const setResumeMarkdown = useResumeStore((state) => state.setResumeMarkdown);
  const builder = useResumeStore((state) => state.builder);
  const setBuilderState = useResumeStore((state) => state.setBuilderState);
  const fonts = useResumeStore((state) => state.fonts);
  const textareaRef = useRef(null);
  const [showLineNumbers, setShowLineNumbers] = useState(true);

  const lineNumbers = useMemo(() => {
    if (!showLineNumbers) return null;
    const lines = resumeMarkdown.split("\n").length;
    return Array.from({ length: lines }, (_, index) => index + 1).join("\n");
  }, [resumeMarkdown, showLineNumbers]);

  const insertSnippet = (snippet) => {
    const textarea = textareaRef.current;
    if (!textarea) return;
    const { selectionStart, selectionEnd } = textarea;
    const before = resumeMarkdown.slice(0, selectionStart);
    const after = resumeMarkdown.slice(selectionEnd);
    const nextValue = `${before}${snippet}\n${after}`;
    setResumeMarkdown(nextValue);
    window.requestAnimationFrame(() => {
      textarea.focus();
      const cursor = selectionStart + snippet.length + 1;
      textarea.selectionStart = cursor;
      textarea.selectionEnd = cursor;
    });
  };

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 px-6 py-5 shadow-lg shadow-slate-950/40">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-100">Manual Editor</h2>
          <p className="text-xs text-slate-400">
            Edit the Markdown directly--every change updates the live preview and downloads.
          </p>
        </div>
        <label className="inline-flex items-center gap-2 text-xs text-slate-400">
          <input
            type="checkbox"
            checked={showLineNumbers}
            onChange={(event) => setShowLineNumbers(event.target.checked)}
            className="h-4 w-4 rounded border-slate-600 bg-slate-900"
          />
          Show line numbers
        </label>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
        <div className="relative flex rounded-xl border border-slate-800 bg-slate-900">
          {showLineNumbers ? (
            <pre className="select-none rounded-l-xl bg-slate-900/90 px-4 py-4 text-right text-xs leading-6 text-slate-600">
              {lineNumbers}
            </pre>
          ) : null}
          <textarea
            ref={textareaRef}
            value={resumeMarkdown}
            onChange={(event) => setResumeMarkdown(event.target.value)}
            aria-label="Resume markdown editor"
            rows={28}
            className="w-full rounded-r-xl bg-transparent px-4 py-4 text-sm leading-6 text-slate-100 outline-none"
          />
        </div>

        <div className="space-y-4">
          <section className="rounded-xl border border-slate-800 bg-slate-900 p-4">
            <h3 className="text-xs font-semibold uppercase tracking-[0.3em] text-blue-300">Design Settings</h3>
            <div className="mt-4 grid gap-4">
              <div>
                <label className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">Layout</label>
                <div className="mt-2 grid gap-2">
                  {LAYOUT_OPTIONS.map((option) => {
                    const isActive = builder.layout === option.value;
                    return (
                      <button
                        key={option.value}
                        type="button"
                        onClick={() => setBuilderState({ layout: option.value })}
                        className={`rounded-xl border px-3 py-2 text-left text-sm transition ${
                          isActive ? "border-blue-500 bg-blue-500/10 text-blue-200" : "border-slate-800 bg-slate-900 text-slate-300 hover:border-slate-700"
                        }`}
                      >
                        <div className="font-medium">{option.label}</div>
                        <div className="text-xs text-slate-400">{option.description}</div>
                      </button>
                    );
                  })}
                </div>
              </div>
              <div>
                <label className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">Accent colour</label>
                <div className="mt-2 flex flex-wrap gap-2">
                  {ACCENT_OPTIONS.map((option) => {
                    const isActive = builder.accentColor === option.value;
                    return (
                      <button
                        key={option.value}
                        type="button"
                        onClick={() => setBuilderState({ accentColor: option.value })}
                        className={`h-9 w-9 rounded-full border-2 transition ${isActive ? "border-white shadow-lg shadow-blue-500/30" : "border-transparent"}`}
                        style={{ backgroundColor: option.value }}
                      >
                        <span className="sr-only">{option.label}</span>
                      </button>
                    );
                  })}
                </div>
              </div>
              <div className="grid gap-2">
                <label className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">Font family</label>
                <select
                  value={builder.fontFamily}
                  onChange={(event) => setBuilderState({ fontFamily: event.target.value })}
                  className="rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-sm text-slate-100 focus:border-blue-500 focus:outline-none"
                >
                  <option value="Inter, sans-serif">Inter</option>
                  {fonts.map((font) => (
                    <option key={font.value || font.label} value={font.value || font.label}>
                      {font.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid gap-2">
                <label className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">Margins</label>
                <div className="flex flex-wrap gap-2">
                  {MARGIN_OPTIONS.map((option) => (
                    <button
                      key={option.value}
                      type="button"
                      onClick={() => setBuilderState({ marginPreset: option.value })}
                      className={`rounded-full border px-3 py-1 text-xs transition ${
                        builder.marginPreset === option.value
                          ? "border-blue-500 bg-blue-500/10 text-blue-200"
                          : "border-slate-800 bg-slate-900 text-slate-300 hover:border-slate-700"
                      }`}
                    >
                      {option.label}
                    </button>
                  ))}
                </div>
              </div>
              <label className="inline-flex items-center gap-2 text-xs text-slate-200">
                <input
                  type="checkbox"
                  checked={builder.includeHeadshot}
                  onChange={(event) => setBuilderState({ includeHeadshot: event.target.checked })}
                  className="h-4 w-4 rounded border-slate-600 bg-slate-900"
                />
                Show headshot placeholder
              </label>
            </div>
          </section>

          <section className="rounded-xl border border-slate-800 bg-slate-900 p-4">
            <h3 className="text-xs font-semibold uppercase tracking-[0.3em] text-blue-300">Content Library</h3>
            <p className="mt-2 text-xs text-slate-400">Click to insert bullets or ideas--edit afterwards to suit your story.</p>
            <div className="mt-3 grid gap-4">
              {SNIPPET_LIBRARY.map((section) => (
                <div key={section.heading} className="rounded-xl border border-slate-800 bg-slate-900/70 p-3">
                  <div className="text-sm font-semibold text-slate-200">{section.heading}</div>
                  <div className="text-xs text-slate-500">{section.description}</div>
                  <div className="mt-2 space-y-2">
                    {section.items.map((item) => (
                      <button
                        key={item}
                        type="button"
                        onClick={() => insertSnippet(item)}
                        className="bg-indigo-600 hover:bg-indigo-500 text-white font-medium px-4 py-2 rounded-md text-left transition"
                        aria-label={`Insert example snippet: ${section.heading}`}
                      >
                        {item}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </section>

          <section className="rounded-xl border border-slate-800 bg-slate-900 p-4 text-xs text-slate-400">
            <h3 className="text-xs font-semibold uppercase tracking-[0.3em] text-blue-300">Pro Tips</h3>
            <ul className="mt-2 space-y-2">
              {PRO_TIPS.map((tip) => (
                <li key={tip} className="flex gap-2">
                  <span className="mt-1 h-1.5 w-1.5 rounded-full bg-blue-400" />
                  <span>{tip}</span>
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>
    </div>
  );
}

