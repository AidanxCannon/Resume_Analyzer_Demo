import { useState } from "react";
import { useResumeStore } from "../../state/useResumeStore";

export default function VersionHistory() {
  const versions = useResumeStore((state) => state.versions);
  const addVersion = useResumeStore((state) => state.addVersion);
  const loadVersion = useResumeStore((state) => state.loadVersion);
  const [label, setLabel] = useState("");

  const handleSave = () => {
    const trimmed = label.trim() || 'Snapshot ' + new Date().toLocaleTimeString();
    addVersion(trimmed);
    setLabel("");
  };

  return (
    <div className="grid gap-3 rounded-2xl border border-slate-800 bg-slate-950/60 p-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-200">Versions</h3>
        <button
          type="button"
          onClick={handleSave}
          className="rounded-full bg-slate-800 px-3 py-1 text-xs font-semibold text-slate-200 hover:bg-slate-700"
        >
          Save Snapshot
        </button>
      </div>
      <input
        type="text"
        value={label}
        onChange={(event) => setLabel(event.target.value)}
        placeholder="Label (optional)"
        className="rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-xs text-slate-200 focus:border-blue-500 focus:outline-none"
      />
      <div className="grid gap-2 max-h-64 overflow-y-auto">
        {versions.length === 0 && <p className="text-xs text-slate-500">No snapshots yet.</p>}
        {versions.map((version) => (
          <button
            key={version.id}
            type="button"
            onClick={() => loadVersion(version.id)}
            className="rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-left text-xs text-slate-200 hover:border-blue-500"
          >
            <span className="font-semibold text-slate-100">{version.label}</span>
            <br />
            <span className="text-[10px] text-slate-500">{new Date(version.createdAt).toLocaleString()}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
