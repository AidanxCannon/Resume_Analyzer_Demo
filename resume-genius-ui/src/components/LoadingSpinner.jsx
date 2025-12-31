export default function LoadingSpinner({ label = "Loading..." }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 text-primary-light">
      <span className="relative inline-flex h-10 w-10">
        <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-primary/50 opacity-75" />
        <span className="relative inline-flex h-10 w-10 items-center justify-center rounded-full border-2 border-primary-light border-t-transparent animate-spin" />
      </span>
      <p className="text-sm font-medium uppercase tracking-[0.2em]">{label}</p>
    </div>
  );
}
