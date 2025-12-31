import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { fetchPreviews, clearPreviews, deletePreview, renamePreview } from "../api";

function formatWhen(iso) {
  try { return iso ? new Date(iso).toLocaleString() : ""; } catch { return iso || ""; }
}

function downloadBase64(data, mime, filename) {
  const bytes = Uint8Array.from(window.atob(data), (c) => c.charCodeAt(0));
  const blob = new Blob([bytes], { type: mime });
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

export default function PreviewsList() {
  const navigate = useNavigate();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showConfirm, setShowConfirm] = useState(false);
  const [clearing, setClearing] = useState(false);
  const [renameId, setRenameId] = useState("");
  const [renameValue, setRenameValue] = useState("");
  const [renameError, setRenameError] = useState("");
  const [deleteId, setDeleteId] = useState("");

  useEffect(() => { (async () => {
    try { setItems(await fetchPreviews()); } catch (e) { setError(e?.message || "Failed to load saved previews"); } finally { setLoading(false); }
  })(); }, []);

  const empty = useMemo(() => !loading && (!items || items.length === 0), [loading, items]);

  return (
    <div className="max-w-6xl mx-auto py-10 px-4 text-white">
      <div className="flex items-end justify-between mb-6">
        <div>
          <h1 className="text-3xl font-bold">My Resumes</h1>
          <p className="text-sm text-gray-400">Saved analyses and generated resume bundles</p>
        </div>
        {items?.length > 0 && (
          <button onClick={() => setShowConfirm(true)} className="bg-red-600 hover:bg-red-700 px-4 py-2 rounded-lg">Clear All</button>
        )}
      </div>

      {loading && <p className="text-center">Loading…</p>}
      {error && <p className="text-center text-red-400">{error}</p>}
      {empty && (
        <div className="text-center">
          <p className="mb-4">No saved previews yet.</p>
          <button onClick={() => navigate("/analyzer")} className="bg-blue-600 hover:bg-blue-700 px-6 py-3 rounded-xl">Analyze a Resume</button>
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {items?.map((it) => {
          const id = it.id || it._id;
          const title = it.jobTitle || "Untitled";
          const when = formatWhen(it.createdAt);
          const hasPdf = Boolean(it.generatedPdfBase64);
          const hasDocx = Boolean(it.generatedDocxBase64);
          return (
            <div key={id} className="rounded-2xl bg-gray-800 p-5 shadow-xl border border-gray-700 flex flex-col gap-3">
              <div className="flex items-baseline justify-between">
                <h3 className="text-xl font-semibold">{title}</h3>
                <span className="text-xs text-gray-400">{when}</span>
              </div>
              <div className="text-sm text-gray-300 line-clamp-3">{it.analysisResult?.summary || "No summary available."}</div>
              <div className="flex gap-2 flex-wrap mt-2">
                <button onClick={() => navigate(`/preview/${id}`)} className="bg-blue-600 hover:bg-blue-700 px-4 py-2 rounded-lg text-sm">View Resume</button>
                {hasPdf && (<button onClick={() => downloadBase64(it.generatedPdfBase64, "application/pdf", `${title}.pdf`)} className="bg-green-600 hover:bg-green-700 px-4 py-2 rounded-lg text-sm">Download PDF</button>)}
                {hasDocx && (<button onClick={() => downloadBase64(it.generatedDocxBase64, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", `${title}.docx`)} className="bg-emerald-600 hover:bg-emerald-700 px-4 py-2 rounded-lg text-sm">Download DOCX</button>)}
                <button onClick={() => { setRenameId(id); setRenameValue(title); }} className="bg-slate-700 hover:bg-slate-600 px-4 py-2 rounded-lg text-sm">Rename</button>
                <button onClick={() => setDeleteId(id)} className="bg-red-600 hover:bg-red-700 px-4 py-2 rounded-lg text-sm">Delete</button>
              </div>
            </div>
          );
        })}
      </div>

      {showConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-slate-900 rounded-2xl shadow-2xl p-6 w-full max-w-md border border-slate-700">
            <h3 className="text-lg font-semibold mb-2">Delete all saved previews?</h3>
            <p className="text-sm text-slate-300 mb-6">This action cannot be undone.</p>
            <div className="flex justify-end gap-3">
              <button onClick={() => setShowConfirm(false)} className="px-4 py-2 rounded-lg bg-slate-700 hover:bg-slate-600">Cancel</button>
              <button disabled={clearing} onClick={async () => { setClearing(true); try { await clearPreviews(); setItems([]); setShowConfirm(false);} catch(e){ console.warn(e);} finally { setClearing(false);} }} className="px-4 py-2 rounded-lg bg-red-600 hover:bg-red-700 disabled:opacity-60">{clearing ? "Clearing…" : "Delete"}</button>
            </div>
          </div>
        </div>
      )}

      {renameId && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-slate-900 rounded-2xl shadow-2xl p-6 w-full max-w-md border border-slate-700">
                <h3 className="text-lg font-semibold mb-2">Rename</h3>
                <input value={renameValue} onChange={(e) => setRenameValue(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-slate-800 border border-slate-700 mb-2" />
                {renameError && (<p className="text-sm text-red-300 mb-2">{renameError}</p>)}
                <div className="flex justify-end gap-3">
              <button onClick={() => { setRenameId(""); setRenameValue(""); setRenameError(""); }} className="px-4 py-2 rounded-lg bg-slate-700 hover:bg-slate-600">Cancel</button>
              <button onClick={async () => { try { if (!renameValue.trim()) { setRenameError("Title cannot be empty."); return;} await renamePreview(renameId, renameValue.trim()); setItems(items.map(i => ((i.id === renameId || i._id === renameId) ? { ...i, jobTitle: renameValue.trim() } : i))); setRenameId(""); setRenameValue(""); setRenameError(""); } catch(e){ console.warn(e); setRenameError(e?.message || "Rename failed. Try again."); } }} className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700">Save</button>
            </div>
          </div>
        </div>
      )}

      {deleteId && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-slate-900 rounded-2xl shadow-2xl p-6 w-full max-w-md border border-slate-700">
            <h3 className="text-lg font-semibold mb-3">Delete this preview?</h3>
            <div className="flex justify-end gap-3">
              <button onClick={() => setDeleteId("")} className="px-4 py-2 rounded-lg bg-slate-700 hover:bg-slate-600">Cancel</button>
              <button onClick={async () => { try { await deletePreview(deleteId); setItems(items.filter(i => (i.id || i._id) !== deleteId)); setDeleteId(""); } catch(e){ console.warn(e);} }} className="px-4 py-2 rounded-lg bg-red-600 hover:bg-red-700">Delete</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
