import { useState } from "react";
import { Link } from "react-router-dom";
import LoadingSpinner from "../components/LoadingSpinner.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { createCheckoutSession } from "../api.js";

export default function Home() {
  const [isPurchasing, setIsPurchasing] = useState(false);
  const [purchaseError, setPurchaseError] = useState("");
  const { isAuthenticated, userEmail } = useAuth();

  const handleCheckout = async () => {
    if (!isAuthenticated) {
      setPurchaseError("Please log in to start checkout.");
      return;
    }

    if (!userEmail) {
      setPurchaseError("Account email is missing. Please log in again.");
      return;
    }

    setIsPurchasing(true);
    setPurchaseError("");
    try {
      const data = await createCheckoutSession(userEmail, "one_time");
      if (data?.checkout_url) {
        window.location.href = data.checkout_url;
        return;
      }
      throw new Error("Checkout URL missing from server response.");
    } catch (error) {
      setPurchaseError(error.message || "Unable to start checkout.");
    } finally {
      setIsPurchasing(false);
    }
  };

  return (
    <section className="mx-auto flex max-w-6xl flex-col gap-16 px-6 py-20 md:flex-row md:items-center">
      <div className="flex-1 space-y-8">
        <p className="inline-flex items-center gap-2 rounded-full border border-primary-light/40 px-3 py-1 text-xs uppercase tracking-[0.3em] text-primary-light/90">
          AI-Powered Resume Intelligence
        </p>
        <h1 className="text-4xl font-bold leading-tight tracking-tight text-slate-50 md:text-5xl">
          Turn your resume into a recruiter magnet in minutes.
        </h1>
        <p className="text-base text-slate-300 md:text-lg">
          Resume Genius analyzes your resume against any job description, pinpoints
          missing keywords, and rewrites it with a professional tone. Give hiring
          teams exactly what they&apos;re searching for.
        </p>
        <div className="flex flex-col gap-3 sm:flex-row">
          <Link
            to="/analyzer"
            className="inline-flex items-center justify-center rounded-full bg-primary px-6 py-3 text-sm font-semibold text-white shadow-lg shadow-primary/40 transition hover:bg-primary-dark focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary-light"
          >
            Analyze My Resume
          </Link>
          <button
            type="button"
            onClick={handleCheckout}
            disabled={isPurchasing}
            className="inline-flex items-center justify-center rounded-full border border-primary-light px-6 py-3 text-sm font-semibold text-primary-light transition hover:bg-primary-light hover:text-slate-950 disabled:cursor-not-allowed disabled:border-slate-700 disabled:text-slate-500"
          >
            {isPurchasing ? "Redirecting..." : "Try Now - $9.99"}
          </button>
        </div>
        {purchaseError && (
          <p className="text-sm text-red-400">{purchaseError}</p>
        )}
      </div>
      <div className="flex flex-1 items-center justify-center">
        <div className="relative h-72 w-full max-w-sm overflow-hidden rounded-3xl border border-slate-800 bg-slate-900/60 p-8 shadow-2xl shadow-primary/20">
          <div className="absolute -left-16 -top-16 h-40 w-40 rounded-full bg-primary/30 blur-3xl" />
          <div className="absolute -bottom-12 -right-12 h-36 w-36 rounded-full bg-primary-light/20 blur-2xl" />
          <div className="relative space-y-5">
            <p className="text-xs uppercase tracking-[0.4em] text-slate-400">
              Instant Insights
            </p>
            <h2 className="text-2xl font-semibold text-slate-50">
              87% Match Score
            </h2>
            <p className="text-sm leading-relaxed text-slate-300">
              &quot;Experience aligns with desired tech stack. Mention leadership in prior
              role and highlight cloud migration metrics for a perfect score.&quot;
            </p>
            {isPurchasing && (
              <div className="pt-4">
                <LoadingSpinner label="Contacting Stripe" />
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
