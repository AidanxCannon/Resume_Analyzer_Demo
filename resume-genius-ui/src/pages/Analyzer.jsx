import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api";
import { useDropzone } from "react-dropzone";
import { useAuth } from "../context/AuthContext.jsx";
import { toast } from "react-hot-toast";

export default function AnalyzerPage() {
  const navigate = useNavigate();
  const { logout } = useAuth();

  const [resumeText, setResumeText] = useState("");
  const [jobTitle, setJobTitle] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const onDrop = async (acceptedFiles) => {
    const selected = acceptedFiles[0];
    if (!selected) return;
    setFile(selected);
    setError("");
    try {
      const formData = new FormData();
      formData.append("file", selected);
      const { data } = await api.post("/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setResumeText(data.text || "");
      toast.success("Resume uploaded successfully");
    } catch (err) {
      console.error("[Upload] Failed", err);
      setError("Failed to read resume file.");
      toast.error("Unable to process that file. Try another format.");
    }
  };

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
    },
  });

  const handleAnalyze = async () => {
    if (!resumeText || !jobTitle || !jobDescription) {
      setError("Please provide a resume, job title, and job description.");
      toast.error("Please add resume text, job title, and job description.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      const { data } = await api.post("/analyze", {
        resume_text: resumeText,
        job_description: jobDescription,
        job_title: jobTitle,
      });

      const payloadToStore = { ...data };
      if (data?.resume_id) payloadToStore.resumeId = data.resume_id;
      if (data?.resumeId) payloadToStore.resumeId = data.resumeId;
      // Store analysis results per-user
      let email = null;
      try {
        const u = JSON.parse(localStorage.getItem("user") || "null");
        email = (u?.email || "").trim().toLowerCase();
      } catch (storageError) {
        console.warn("[Analyze] unable to read stored user info", storageError);
      }
      const storageKey = `analysisResults:${email || "guest"}`;
      localStorage.setItem(storageKey, JSON.stringify(payloadToStore));
      toast.success("Analysis complete!");
      const openId = data?.critique_id || data?.critiqueId;
      if (openId) {
        navigate(`/critiques/${openId}`);
      } else {
        navigate("/critiques");
      }
    } catch (err) {
      console.error("[Analyze] error", err);
      if (err.response?.status === 401) {
        setError("Session expired. Please log in again.");
        logout();
        navigate("/login");
      } else {
        const message = "Analysis failed. Please try again.";
        setError(message);
        toast.error(message);
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-6xl px-4 py-12 text-slate-100">
      <section className="rounded-3xl border border-slate-800/70 bg-slate-900/70 p-8 shadow-2xl shadow-slate-950/40 backdrop-blur-sm">
        <div className="flex flex-col items-center gap-3 text-center">
          <p className="text-xs uppercase tracking-[0.4em] text-blue-400">AI Resume Analyzer</p>
          <h1 className="text-4xl font-semibold tracking-tight text-slate-50">Upload. Analyze. Improve.</h1>
          <p className="max-w-2xl text-sm text-slate-400">
            Upload your resume and pair it with a job description to receive an instant critique, keyword insights, and
            optimization tips tailored to your target role.
          </p>
        </div>

        <div className="mt-10 grid gap-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
          <div className="flex flex-col gap-6">
            <div
              {...getRootProps()}
              className={`relative flex min-h-[180px] cursor-pointer flex-col items-center justify-center rounded-2xl border border-dashed border-slate-700 bg-slate-900/60 p-6 text-center transition duration-300 hover:border-blue-500 hover:bg-slate-900/80 ${
                isDragActive ? "border-blue-400 bg-sky-500/10" : ""
              }`}
              aria-label="Upload resume file"
            >
              <input {...getInputProps()} />
              <div className="flex flex-col items-center gap-3">
                <span className="rounded-full border border-slate-800/70 bg-slate-950/70 px-3 py-1 text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">
                  PDF · DOCX
                </span>
                {file ? (
                  <p className="text-sm text-emerald-300">✓ {file.name} uploaded successfully</p>
                ) : (
                  <p className="text-sm text-slate-300">
                    Drag & drop your resume or <span className="text-blue-300 underline">browse files</span>
                  </p>
                )}
              </div>
            </div>

            <div className="rounded-2xl border border-slate-800/70 bg-slate-950/60 p-5 shadow-inner shadow-slate-950/30">
              <label className="text-xs font-semibold uppercase tracking-[0.28em] text-slate-500">Resume Text</label>
              <textarea
                placeholder="Paste or edit resume text here..."
                value={resumeText}
                onChange={(e) => setResumeText(e.target.value)}
                className="mt-3 h-64 w-full resize-none rounded-xl border border-slate-800 bg-slate-900/80 px-4 py-3 text-sm text-slate-100 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/30"
              />
            </div>
          </div>

          <div className="flex flex-col gap-6">
            <div className="rounded-2xl border border-slate-800/70 bg-slate-950/60 p-5 shadow-inner shadow-slate-950/30">
              <label className="text-xs font-semibold uppercase tracking-[0.28em] text-slate-500">
                Target Job Title
              </label>
              <input
                placeholder="e.g., Senior Backend Engineer"
                value={jobTitle}
                onChange={(e) => setJobTitle(e.target.value)}
                className="mt-3 w-full rounded-xl border border-slate-800 bg-slate-900/80 px-4 py-3 text-sm text-slate-100 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/30"
              />
            </div>
            <div className="rounded-2xl border border-slate-800/70 bg-slate-950/60 p-5 shadow-inner shadow-slate-950/30">
              <label className="text-xs font-semibold uppercase tracking-[0.28em] text-slate-500">
                Job Description
              </label>
              <textarea
                placeholder="Paste the job description here..."
                value={jobDescription}
                onChange={(e) => setJobDescription(e.target.value)}
                className="mt-3 h-64 w-full resize-none rounded-xl border border-slate-800 bg-slate-900/80 px-4 py-3 text-sm text-slate-100 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/30"
              />
            </div>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-center gap-4 text-center">
          <button
            onClick={handleAnalyze}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-sky-500 via-indigo-500 to-blue-600 px-8 py-3 text-sm font-semibold uppercase tracking-[0.28em] text-white shadow-lg shadow-slate-950/40 transition duration-200 hover:from-sky-400 hover:via-indigo-500 hover:to-blue-500 disabled:cursor-not-allowed disabled:from-slate-700 disabled:via-slate-800 disabled:to-slate-900"
            aria-label="Analyze resume"
          >
            {loading ? (
              <>
                <span className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-white/70 border-t-transparent" />
                Processing…
              </>
            ) : (
              "Analyze Resume"
            )}
          </button>
          {error ? (
            <p className="text-sm text-rose-400" role="alert" aria-live="polite">
              {error}
            </p>
          ) : (
            <p className="text-xs text-slate-500">We never store your resume content without your permission.</p>
          )}
        </div>
      </section>
    </div>
  );
}
