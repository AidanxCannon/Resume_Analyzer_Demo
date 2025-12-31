import clsx from "clsx";
import { useResumeStore } from "../../state/useResumeStore";

const MODES = [
  { key: "guided", label: "Guided Builder" },
  { key: "manual", label: "Manual Editor" },
  { key: "ai", label: "AI Resume Generator" },
];

export default function ModeTabs() {
  const activeMode = useResumeStore((state) => state.builder.activeMode);
  const setBuilderState = useResumeStore((state) => state.setBuilderState);

  return (
    <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-slate-800 bg-slate-900/50 p-3 shadow-inner shadow-slate-950/40">
      {MODES.map((mode) => (
        <button
          key={mode.key}
          type="button"
          onClick={() => setBuilderState({ activeMode: mode.key })}
          className={clsx(
            "rounded-full px-4 py-2 text-sm font-semibold transition",
            activeMode === mode.key
              ? "bg-blue-500 text-white shadow-lg shadow-blue-500/30"
              : "bg-slate-800 text-slate-300 hover:bg-slate-700"
          )}
        >
          {mode.label}
        </button>
      ))}
    </div>
  );
}