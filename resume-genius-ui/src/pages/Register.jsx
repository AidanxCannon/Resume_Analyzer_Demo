import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { registerUser } from "../api.js";

export default function Register() {
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setErrorMessage("");

    if (password !== confirmPassword) {
      setErrorMessage("Passwords do not match.");
      return;
    }

    setIsLoading(true);

    try {
      await registerUser(email, password);
      navigate("/login");
    } catch (error) {
      setErrorMessage(error.message || "Unable to register. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <section className="mx-auto flex max-w-md flex-col gap-6 px-6 py-16">
      <header className="space-y-3 text-center">
        <p className="text-sm uppercase tracking-[0.3em] text-primary-light">
          Start Free
        </p>
        <h1 className="text-3xl font-semibold text-slate-50">
          Create your Resume Genius account
        </h1>
        <p className="text-sm text-slate-300">
          Unlock personalized resume insights and unlimited optimization tips.
        </p>
      </header>

      <form
        onSubmit={handleSubmit}
        className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/60 p-6 shadow-lg shadow-slate-900/40"
      >
        <div className="flex flex-col gap-2">
          <label htmlFor="register-email" className="text-sm font-medium text-slate-200">
            Email
          </label>
          <input
            id="register-email"
            type="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            className="rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-2 text-sm text-slate-100 outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/40"
            placeholder="you@example.com"
          />
        </div>
        <div className="flex flex-col gap-2">
          <label
            htmlFor="register-password"
            className="text-sm font-medium text-slate-200"
          >
            Password
          </label>
          <input
            id="register-password"
            type="password"
            required
            minLength={8}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className="rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-2 text-sm text-slate-100 outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/40"
            placeholder="At least 8 characters"
          />
        </div>
        <div className="flex flex-col gap-2">
          <label
            htmlFor="register-confirm"
            className="text-sm font-medium text-slate-200"
          >
            Confirm Password
          </label>
          <input
            id="register-confirm"
            type="password"
            required
            minLength={8}
            value={confirmPassword}
            onChange={(event) => setConfirmPassword(event.target.value)}
            className="rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-2 text-sm text-slate-100 outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/40"
            placeholder="Repeat your password"
          />
        </div>

        {errorMessage && (
          <p className="rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-200">
            {errorMessage}
          </p>
        )}

        <button
          type="submit"
          disabled={isLoading}
          className="inline-flex w-full items-center justify-center rounded-full bg-primary px-4 py-3 text-sm font-semibold text-white transition hover:bg-primary-dark disabled:cursor-not-allowed disabled:bg-slate-700"
        >
          {isLoading ? "Creating Account..." : "Sign Up"}
        </button>
      </form>

      <p className="text-center text-sm text-slate-400">
        Already have an account?{" "}
        <Link
          to="/login"
          className="font-semibold text-primary-light underline decoration-dotted underline-offset-4"
        >
          Log in instead.
        </Link>
      </p>
    </section>
  );
}
