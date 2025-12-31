import { useEffect, useMemo, useRef, useState } from "react";
import { useResumeStore } from "../../state/useResumeStore";

const SECTION_CONFIG = [
  {
    key: "summary",
    markdownLabel: "Professional Summary",
    label: "Summary",
    placeholder: "2-3 sentences that define your value proposition.",
    goal: "Aim for 2-3 sentences that feel coach-written, mention domain expertise, and highlight blunt impact.",
    suggestions: [
      "Results-driven [ROLE] with [X] years creating [impact] for [industries].",
      "Hands-on leader skilled in [skill 1], [skill 2], and [skill 3] with a track record of [metric].",
      "Story-driven communicator who transforms complex ideas into user-centric products that ship on time.",
    ],
  },
  {
    key: "skills",
    markdownLabel: "Core Skills",
    label: "Core Skills",
    placeholder: "Group your strongest technologies, tools, and methods by theme.",
    goal: "Build 3-6 bullets with bold labels (Frontend, Backend, Tools, Methodologies, etc.).",
    suggestions: [
      "Frontend: React, TypeScript, Tailwind CSS",
      "Backend: Node.js, Flask, PostgreSQL",
      "Tools: GitHub Actions, Docker, AWS",
    ],
  },
  {
    key: "experience",
    markdownLabel: "Experience",
    label: "Experience",
    placeholder: "Use bullet points. Quantify outcomes whenever possible.",
    goal: "Include 2-4 bullets per role. Focus on action + impact + metric.",
    suggestions: [
      "Increased [metric] by [X]% by [action].",
      "Partnered with [stakeholders] to launch [project], resulting in [outcome].",
      "Reduced [cost/time] by [metric] through [tool/process].",
    ],
  },
  {
    key: "education",
    markdownLabel: "Education",
    label: "Education",
    placeholder: "School - Degree (Year), notable achievements.",
    goal: "List most recent education first; include honors or notable coursework.",
    suggestions: [
      "[Degree], [School] - Graduated [Year].",
      "Coursework: [Course 1], [Course 2], [Course 3].",
    ],
  },
  {
    key: "projects",
    markdownLabel: "Projects",
    label: "Projects (Optional)",
    placeholder: "Highlight a personal or notable project. Focus on the problem and outcome.",
    goal: "Optional: Use for standout work, open-source, or volunteer impact.",
    suggestions: [
      "Built [project] for [community], reaching [metric] in [timeframe].",
      "Open-source contributor to [repository]; shipped feature used by [user base].",
    ],
  },
];

const INITIAL_INPUTS = SECTION_CONFIG.reduce(
  (acc, section) => ({
    ...acc,
    [section.key]: "",
  }),
  {}
);

function extractSection(markdown, heading) {
  const pattern = new RegExp(`##\\s+${heading}\\s*\\n([\\s\\S]*?)(?=\\n##\\s|$)`, "i");
  const match = pattern.exec(markdown);
  if (!match) return "";
  return match[1].trim();
}

function normaliseBullets(text) {
  return text
    .split(/\r?\n+/)
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      if (!line.startsWith("-")) {
        return "- " + line;
      }
      return line;
    })
    .join("\n");
}

function buildSkillsBlock(raw) {
  if (!raw) {
    return "- Skill 1\n- Skill 2\n- Skill 3";
  }
  return raw
    .split(/[,\n]/)
    .map((skill) => skill.trim())
    .filter(Boolean)
    .map((skill) => `- ${skill}`)
    .join("\n");
}

function buildMarkdown(inputs, userInfo, builder) {
  const linkedin =
    userInfo.linkedin || userInfo.linkedIn || userInfo.linkedinUrl || userInfo.linkedin_url;
  const contactPieces = [userInfo.email, userInfo.phone, linkedin, userInfo.location].filter(Boolean);
  const header = `# ${userInfo.name || "Resume Genius User"}${
    contactPieces.length ? `\n${contactPieces.join(" | ")}` : ""
  }`;

  const summaryBody =
    inputs.summary?.trim() ||
    "Results-driven professional combining product intuition with rigorous experimentation.";

  const experienceBody = inputs.experience?.trim()
    ? normaliseBullets(inputs.experience)
    : "- Led cross-functional pods to deliver customer-facing outcomes.\n- Partnered with stakeholders to launch high-impact features.";

  const educationBody =
    inputs.education?.trim() ||
    "- B.S. in Computer Science, State University\n- Coursework: Data Structures, Human Computer Interaction";

  const skillsBody = buildSkillsBlock(inputs.skills);

  const sections = [
    `## Professional Summary\n${summaryBody}`,
    `## Core Skills\n${skillsBody}`,
    `## Experience\n${experienceBody}`,
    `## Education\n${educationBody}`,
  ];

  if (inputs.projects?.trim()) {
    sections.push(`## Projects\n${normaliseBullets(inputs.projects)}`);
  }

  return `${header}\n\n${sections.join("\n\n")}`.trim();
}

function hydrateInputsFromMarkdown(markdown) {
  if (!markdown) return { ...INITIAL_INPUTS };
  const hydrated = { ...INITIAL_INPUTS };
  SECTION_CONFIG.forEach((section) => {
    const raw = extractSection(markdown, section.markdownLabel);
    if (!raw) return;
    if (section.key === "skills") {
      hydrated.skills = raw
        .replace(/^-\s*/gm, "")
        .split(/\r?\n+/)
        .map((skill) => skill.trim())
        .filter(Boolean)
        .join(", ");
    } else {
      hydrated[section.key] = raw;
    }
  });
  return hydrated;
}

export default function GuidedBuilder() {
  const resumeMarkdown = useResumeStore((state) => state.resumeMarkdown);
  const setResumeMarkdown = useResumeStore((state) => state.setResumeMarkdown);
  const userInfo = useResumeStore((state) => state.userInfo);
  const builder = useResumeStore((state) => state.builder);
  const setBuilderState = useResumeStore((state) => state.setBuilderState);

  const [localInputs, setLocalInputs] = useState(() => hydrateInputsFromMarkdown(resumeMarkdown));
  const [focusedSection, setFocusedSection] = useState("summary");

  const progress = useMemo(() => {
    const completed = SECTION_CONFIG.filter((section) => {
      const value = localInputs[section.key];
      return value && value.trim().length > 40;
    }).length;
    return Math.round((completed / SECTION_CONFIG.length) * 100);
  }, [localInputs]);

  useEffect(() => {
    setBuilderState({ progress });
  }, [progress, setBuilderState]);

  const seededRef = useRef(false);

  useEffect(() => {
    if (seededRef.current) return;
    setLocalInputs(hydrateInputsFromMarkdown(resumeMarkdown));
    seededRef.current = true;
  }, [resumeMarkdown]);

  useEffect(() => {
    if (!seededRef.current) return;
    const debounce = window.setTimeout(() => {
      const next = buildMarkdown(localInputs, userInfo, builder);
      setResumeMarkdown(next);
    }, 400);
    return () => window.clearTimeout(debounce);
  }, [
    localInputs,
    setResumeMarkdown,
    userInfo,
    builder,
  ]);

  const handleChange = (key, value) => {
    setLocalInputs((prev) => ({ ...prev, [key]: value }));
  };

  const handleSuggestion = (key, suggestion) => {
    setLocalInputs((prev) => ({ ...prev, [key]: suggestion }));
  };

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 px-6 py-5 shadow-lg shadow-slate-950/40">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-slate-100">Guided Builder</h2>
          <p className="text-xs text-slate-400">Fill each section--your resume updates automatically and the live preview keeps pace.</p>
        </div>
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <div className="space-y-4">
          {SECTION_CONFIG.map((section) => {
            const value = localInputs[section.key] || "";
            const isActive = focusedSection === section.key;
            const characterCount = value.trim().length;
            const textareaId = `guided-${section.key}`;
            const hintId = `${textareaId}-hint`;
            return (
              <div
                key={section.key}
                className={`rounded-xl border ${isActive ? "border-blue-500/60 shadow-lg shadow-blue-500/20" : "border-slate-800"} bg-slate-900 transition`}
              >
                <button
                  type="button"
                  onClick={() => setFocusedSection(section.key)}
                  className="flex w-full items-start justify-between gap-3 rounded-t-xl bg-slate-900 px-5 py-3 text-left"
                >
                  <div>
                    <h3 className="text-sm font-semibold text-slate-200">{section.label}</h3>
                    <p className="text-xs text-slate-400">{section.goal}</p>
                  </div>
                  <span className="text-xs text-slate-500">{isActive ? "Editing" : "Edit"}</span>
                </button>
                {isActive && (
                  <div className="space-y-3 px-5 pb-5">
                    <label
                      htmlFor={textareaId}
                      className="text-xs font-semibold uppercase tracking-[0.25em] text-slate-400"
                    >
                      {section.label}
                    </label>
                    <textarea
                      id={textareaId}
                      aria-describedby={hintId}
                      value={value}
                      onChange={(event) => handleChange(section.key, event.target.value)}
                      rows={section.key === "experience" ? 7 : section.key === "summary" ? 4 : 5}
                      className="w-full rounded-xl border border-slate-800 bg-slate-900 px-4 py-3 text-sm text-slate-100 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/40"
                      placeholder={section.placeholder}
                    />
                    <div
                      id={hintId}
                      className="flex flex-wrap items-center justify-between gap-3 text-xs text-slate-400"
                    >
                      <span>{characterCount ? `${characterCount} characters captured` : "Not started yet."}</span>
                      <div className="flex flex-wrap gap-2">
                        {section.suggestions.map((suggestion) => (
                          <button
                            key={suggestion}
                            type="button"
                            onClick={() => handleSuggestion(section.key, suggestion)}
                            className="bg-indigo-600 hover:bg-indigo-500 text-white font-medium px-3 py-2 rounded-md transition disabled:cursor-not-allowed"
                            aria-label={`Use example for ${section.label}`}
                          >
                            Use Example
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>

        <aside className="space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-4 text-sm text-slate-300">
          <h3 className="text-xs font-semibold uppercase tracking-[0.3em] text-blue-300">Writing Assistant</h3>
          <ul className="space-y-3 text-xs leading-relaxed text-slate-400">
            <li>
              <strong className="text-slate-200">Use the CAR/STAR method.</strong> Describe the <em>challenge</em>, the <em>action</em> you took, and the measurable <em>result</em>.
            </li>
            <li>
              <strong className="text-slate-200">Mirror the job description.</strong> Reuse the company's language so ATS scanners recognise your fit.
            </li>
            <li>
              <strong className="text-slate-200">Keep it scannable.</strong> Short bullets and bolded keywords help busy recruiters find the signal quickly.
            </li>
          </ul>
          <div className="rounded-xl border border-blue-500/30 bg-blue-500/10 p-3 text-xs text-blue-100">
            Need inspiration? Highlight a sentence and ask the AI tab to refine tone or length without losing your voice.
          </div>
        </aside>
      </div>
    </div>
  );
}

