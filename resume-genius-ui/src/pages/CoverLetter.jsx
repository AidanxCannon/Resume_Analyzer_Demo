export default function CoverLetter() {
  return (
    <section className="mx-auto flex max-w-3xl flex-col gap-6 px-6 py-16 text-slate-100">
      <header className="space-y-3 text-center">
        <p className="text-xs uppercase tracking-[0.3em] text-blue-400">Coming Soon</p>
        <h1 className="text-3xl font-semibold">Cover Letter Generator</h1>
        <p className="text-sm text-slate-400">
          We&apos;re crafting an AI cover letter assistant that pairs perfectly with your optimized resume.
          Stay tuned for personalized templates, tone controls, and recruiter-ready exports.
        </p>
      </header>
      <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 text-sm text-slate-300 shadow-lg shadow-slate-950/30">
        <p className="mb-3 font-semibold text-slate-200">On the roadmap:</p>
        <ul className="space-y-2 list-disc pl-5">
          <li>Instant cover letter drafts aligned with your resume tone.</li>
          <li>Role-specific tailoring using the same job description.</li>
          <li>Reusable templates and export to PDF, DOCX, and HTML.</li>
        </ul>
      </div>
    </section>
  );
}
