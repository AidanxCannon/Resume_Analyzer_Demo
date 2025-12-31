import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import api from "../api";
import ReactMarkdown from "react-markdown";

export default function PreviewPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [item, setItem] = useState(null);
  const [pdfUrl, setPdfUrl] = useState("");
  const [pdfB64, setPdfB64] = useState("");
  const [docxB64, setDocxB64] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    let objectUrl;
    (async () => {
      try {
        const { data } = await api.get(`/previews/${id}`);
        if (mounted) {
          setItem(data);
          if (data?.generatedPdfBase64) {
            const blob = new Blob(
              [Uint8Array.from(window.atob(data.generatedPdfBase64), (c) => c.charCodeAt(0))],
              { type: "application/pdf" }
            );
            objectUrl = window.URL.createObjectURL(blob);
            setPdfUrl(objectUrl);
            setPdfB64(data.generatedPdfBase64);
          }
          if (data?.generatedDocxBase64) setDocxB64(data.generatedDocxBase64);
        }
      } catch (e) {
        console.error("Failed to load preview", e);
        setError("Failed to load preview");
      } finally {
        setLoading(false);
      }
    })();
    return () => {
      mounted = false;
      if (objectUrl) window.URL.revokeObjectURL(objectUrl);
    };
  }, [id]);

  if (loading) return <div className="text-center py-20 text-white">Loading...</div>;
  if (error) return <div className="text-center py-20 text-red-400">{error}</div>;
  if (!item) return null;

  const markdown = item.generatedResumeText || item.analysisResult?.summary || "";

  return (
    <div className="max-w-6xl mx-auto py-10 px-4 text-white">
      <button
        onClick={() => navigate(-1)}
        className="mb-6 text-sm text-blue-400 hover:underline"
      >
        ← Back
      </button>
      <h1 className="text-2xl font-semibold mb-4">Preview: {item.jobTitle || "Resume"}</h1>
      {pdfUrl ? (
        <div className="mx-auto bg-white text-gray-900 rounded-xl shadow-2xl w-full max-w-[8.5in] min-h-[11in] overflow-hidden">
          <iframe title="Resume PDF" src={pdfUrl} className="w-full h-[1100px] bg-white" />
        </div>
      ) : (
        <div className="mx-auto bg-white text-gray-900 rounded-xl shadow-2xl p-8 w-full max-w-[8.5in] min-h-[11in]">
          <ReactMarkdown className="prose max-w-none" children={markdown} />
        </div>
      )}
      <div className="mt-6 flex items-center gap-3">
        <button
          onClick={() => {
            if (!pdfB64) return;
            const bytes = Uint8Array.from(window.atob(pdfB64), (c) => c.charCodeAt(0));
            const blob = new Blob([bytes], { type: "application/pdf" });
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = url;
            a.download = "Enhanced_Resume.pdf";
            document.body.appendChild(a);
            a.click();
            a.remove();
            window.URL.revokeObjectURL(url);
          }}
          disabled={!pdfB64}
          className="bg-green-600 hover:bg-green-700 disabled:opacity-60 text-white px-6 py-3 rounded-xl"
        >
          PDF
        </button>
        <button
          onClick={() => {
            if (!docxB64) return;
            const bytes = Uint8Array.from(window.atob(docxB64), (c) => c.charCodeAt(0));
            const blob = new Blob([bytes], {
              type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            });
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = url;
            a.download = "Enhanced_Resume.docx";
            document.body.appendChild(a);
            a.click();
            a.remove();
            window.URL.revokeObjectURL(url);
          }}
          disabled={!docxB64}
          className="bg-emerald-600 hover:bg-emerald-700 disabled:opacity-60 text-white px-6 py-3 rounded-xl"
        >
          DOCX
        </button>
      </div>
    </div>
  );
}
