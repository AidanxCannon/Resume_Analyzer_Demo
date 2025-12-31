export default function Footer() {
  return (
    <footer className="border-t border-slate-800 bg-slate-950/80">
      <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-6 py-6 text-sm text-slate-400 md:flex-row">
        <span>&copy; {new Date().getFullYear()} Resume Genius. All rights reserved.</span>
        <div className="flex items-center gap-6">
          <a
            href="https://stripe.com"
            target="_blank"
            rel="noreferrer"
            className="transition hover:text-primary-light"
          >
            Secure Payments
          </a>
          <a
            href="mailto:support@resumegenius.ai"
            className="transition hover:text-primary-light"
          >
            support@resumegenius.ai
          </a>
        </div>
      </div>
    </footer>
  );
}
