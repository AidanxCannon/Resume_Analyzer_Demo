const glanceMetrics = [
  {
    label: "Focus areas",
    detail: "Leadership, analytical storytelling, stakeholder alignment",
  },
  {
    label: "Missing skills",
    detail: "Product analytics, SQL modeling, technical mentorship",
  },
];

const improvementCards = [
  {
    icon: "💡",
    title: "Clarify impact",
    description: "Frame each bullet around a measurable result to reinforce the value you delivered.",
  },
  {
    icon: "🔍",
    title: "Tune keywords",
    description: "Drop in the language from the target role—prioritize products, strategy, and cross-team leadership.",
  },
  {
    icon: "🛠️",
    title: "Add proof",
    description: "Link achievements to outcomes (metrics, wins, stakeholder feedback) to build credibility.",
  },
  {
    icon: "🤝",
    title: "Show momentum",
    description: "Close each section with what you’re ready to do next so hiring teams feel the trajectory.",
  },
];

export default function ResultsPage() {
  const today = new Date().toLocaleDateString(undefined, {
    month: "long",
    day: "numeric",
    year: "numeric",
  });

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <div className="mx-auto flex max-w-6xl flex-col gap-10 px-4 py-10 lg:px-0">
        <section className="space-y-6 rounded-3xl border border-blue-600/30 bg-gradient-to-br from-blue-500/10 via-slate-900 to-slate-950 p-8 shadow-2xl shadow-blue-950/60">
          <div className="space-y-1">
            <p className="text-xs font-semibold uppercase tracking-[0.4em] text-blue-300">Success Snapshot</p>
            <h1 className="text-3xl font-semibold text-white lg:text-4xl">
              You are closing in on your strongest version yet.
            </h1>
          </div>

          <div className="flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-6 rounded-2xl border border-white/10 bg-white/5 px-6 py-5 text-white shadow-inner shadow-blue-950/40">
              <span className="text-4xl font-semibold text-blue-200">86%</span>
              <div className="space-y-0.5 text-sm text-slate-200">
                <p className="text-xs uppercase tracking-[0.4em] text-blue-300">Match score</p>
                <p className="text-sm text-slate-100">Compared to your dream role</p>
              </div>
            </div>
            <p className="text-base leading-relaxed text-slate-200 sm:max-w-xl">
              Great progress—your experience is resonating with the target role, and this draft amplifies leadership, clarity,
              and the strategic insights hiring teams value most.
            </p>
          </div>
        </section>

        <section className="space-y-4 rounded-3xl border border-slate-800 bg-slate-900/60 p-6 shadow-inner shadow-slate-950/30">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.3em] text-slate-400">At a Glance</p>
              <h2 className="text-xl font-semibold text-white">Key metrics</h2>
            </div>
            <p className="text-xs text-slate-500">{today}</p>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <div className="rounded-2xl border border-blue-500/30 bg-blue-500/10 p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.3em] text-blue-300">Match</p>
              <p className="mt-2 text-3xl font-semibold text-white">86%</p>
              <p className="text-sm text-slate-200">Close to the confidence zone for the next step.</p>
            </div>
            {glanceMetrics.map((metric) => (
              <div
                key={metric.label}
                className="rounded-2xl border border-slate-800/80 bg-slate-900/80 p-5 text-sm text-slate-200"
              >
                <p className="text-xs font-semibold uppercase tracking-[0.3em] text-slate-500">
                  {metric.label}
                </p>
                <p className="mt-3 text-sm leading-relaxed text-slate-300">{metric.detail}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="space-y-4 rounded-3xl border border-slate-800 bg-slate-900/60 p-6 shadow-inner shadow-slate-950/30">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.3em] text-slate-400">Resume Summary</p>
            <h2 className="text-2xl font-semibold text-white">Warm, focused storytelling</h2>
          </div>
          <p className="max-w-3xl text-lg leading-relaxed text-slate-200">
            This version leans into leadership, strategy, and measurable outcomes so every section reads like a confident
            conversation. It balances depth with clarity, keeping bullets concise while spotlighting the work that moved teams
            forward. The tone stays professional but approachable, inviting hiring managers to see you as the collaborator they
            want in the room.
          </p>
        </section>

        <section className="space-y-5 rounded-3xl border border-slate-800 bg-slate-900/60 p-6 shadow-inner shadow-slate-950/30">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.3em] text-slate-400">How to Improve</p>
            <h2 className="text-2xl font-semibold text-white">Next moves that keep momentum</h2>
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            {improvementCards.map((item) => (
              <div
                key={item.title}
                className="flex items-start gap-4 rounded-2xl border border-slate-800/70 bg-slate-950/60 p-4 transition hover:border-blue-500/70"
              >
                <span className="text-3xl">{item.icon}</span>
                <div>
                  <p className="text-lg font-semibold text-white">{item.title}</p>
                  <p className="text-sm text-slate-300">{item.description}</p>
                </div>
              </div>
            ))}
          </div>
        </section>

        <footer className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4 text-xs text-slate-500">
          Resume file: <strong className="text-slate-300">Senior Product Manager Draft.pdf</strong> • Last reviewed on {today}
        </footer>
      </div>
    </div>
  );
}
