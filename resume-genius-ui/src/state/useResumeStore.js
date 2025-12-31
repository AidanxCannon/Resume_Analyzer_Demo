import { create } from "zustand";
import { persist } from "zustand/middleware";

const defaultUserInfo = {
  name: "Resume Genius User",
  email: "user@example.com",
  phone: "N/A",
  location: "Remote",
};

const defaultResume = `# Aidan Cannon
aidan.cannon@example.com | (555) 123-4567 | linkedin.com/in/aidancannon | College Station, TX

## Professional Summary
Full-stack developer building data-forward academic platforms. Aligns backend systems with polished front-end flows to keep stakeholders informed and teachers engaged. Partners across research, product, and ops teams to push measurable efficiency improvements.

## Core Skills
- **Frontend:** React, HTML, CSS
- **Backend:** Node.js, Flask, Django
- **Tools:** Git, REST APIs, AWS
- **Methodologies:** Agile, Scrum

## Experience
**Undergraduate Programmer — Texas A&M University**
_Jan 2024 – Present_
- Developed and maintained Moodle data reporting tools for the EdTech department.
- Automated SCORM analytics extraction, reducing report generation time by 40%.
- Collaborated with faculty to design dashboards for student performance tracking.

**Student Developer — Academic Research Lab**
_Aug 2023 – Dec 2023_
- Built Flask APIs for real-time data visualization.
- Enhanced database schema for scalability and query optimization.

## Education
**B.S. in Computer Engineering** — Texas A&M University, 2025`;

const defaultBuilderState = {
  activeMode: "guided",
  layout: "two_column",
  accentColor: "#3b82f6",
  fontFamily: "Inter, sans-serif",
  toneMode: "Corporate Professional",
  styleKey: "modern",
  includeHeadshot: true,
  jobTitle: "Product-Focused Software Engineer",
  marginPreset: "comfortable",
  progress: 0,
  templateKey: "modern-clean",
  layoutMetadata: {},
};

export const useResumeStore = create(
  persist(
    (set, get) => ({
      userInfo: defaultUserInfo,
      resumeMarkdown: defaultResume,
      aiAnalysis: {},
      builder: defaultBuilderState,
      versions: [],
      templates: {},
      fonts: [],
      tones: [],
      stylePresets: [],
      structuredResume: null,
      liveHtml: "",
      resumeFileName: "",
      resumeFileData: "",
      previewStatus: "idle",
      previewStatusMessage: "",
      qualityReport: null,
      rateIndicator: null,
      beforeAfter: { before: "", after: "" },
      exportable: false,
      setUserInfo: (updates) =>
        set((state) => ({
          userInfo: {
            ...state.userInfo,
            ...updates,
          },
        })),
      setBuilderState: (updates) =>
        set((state) => ({
          builder: {
            ...state.builder,
            ...updates,
          },
        })),
      setResumeMarkdown: (markdown) => set({ resumeMarkdown: markdown }),
      setLiveHtml: (html) => set({ liveHtml: html }),
      setAnalysis: (analysis) => set({ aiAnalysis: analysis }),
      setMetadata: ({ templates, fonts, tones }) =>
        set({
          templates: templates || get().templates,
          fonts: fonts || get().fonts,
          tones: tones || get().tones,
        }),
      setResumeFile: (name, base64) =>
        set({
          resumeFileName: name || "",
          resumeFileData: base64 || "",
        }),
      setPreviewStatus: (status, message = "") =>
        set({
          previewStatus: status,
          previewStatusMessage: message,
        }),
      setQualityMetadata: (metadata = {}) =>
        set((state) => ({
          qualityReport:
            metadata.qualityReport === undefined
              ? state.qualityReport
              : metadata.qualityReport,
          rateIndicator:
            metadata.rateIndicator === undefined
              ? state.rateIndicator
              : metadata.rateIndicator,
          beforeAfter:
            metadata.beforeAfter === undefined
              ? state.beforeAfter
              : metadata.beforeAfter,
        exportable:
          typeof metadata.exportable === "boolean"
            ? metadata.exportable
            : state.exportable,
        })),
      setStylePresets: (presets) =>
        set({
          stylePresets: presets || [],
        }),
      setStructuredResume: (structured) =>
        set({
          structuredResume: structured || null,
        }),
      addVersion: (label) =>
        set((state) => ({
          versions: [
            {
              id: Date.now().toString(),
              label,
              createdAt: new Date().toISOString(),
              resumeMarkdown: state.resumeMarkdown,
              builder: state.builder,
              userInfo: state.userInfo,
            },
            ...state.versions,
          ].slice(0, 12),
        })),
      loadVersion: (versionId) =>
        set((state) => {
          const version = state.versions.find((v) => v.id === versionId);
          if (!version) return {};
          return {
            resumeMarkdown: version.resumeMarkdown,
            builder: version.builder,
            userInfo: version.userInfo,
          };
        }),
      reset: () =>
        set({
          userInfo: defaultUserInfo,
          resumeMarkdown: defaultResume,
          builder: defaultBuilderState,
          aiAnalysis: {},
          versions: [],
          liveHtml: "",
          resumeFileName: "",
          resumeFileData: "",
          previewStatus: "idle",
          previewStatusMessage: "",
          qualityReport: null,
          rateIndicator: null,
          beforeAfter: { before: "", after: "" },
          exportable: false,
          stylePresets: [],
          structuredResume: null,
        }),
    }),
    {
      name: "resume-builder-store",
      partialize: (state) => ({
        userInfo: state.userInfo,
        resumeMarkdown: state.resumeMarkdown,
        builder: state.builder,
        versions: state.versions,
        resumeFileName: state.resumeFileName,
        resumeFileData: state.resumeFileData,
      }),
    }
  )
);
