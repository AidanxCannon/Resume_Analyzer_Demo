import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api from "../api.js";
import { useAuth } from "../context/AuthContext.jsx";

export default function Login() {
  const navigate = useNavigate();
  const { login } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setErrorMessage("");
    setIsLoading(true);

    try {
      console.log("[Login] POST /login", { email });
      const { data } = await api.post(
        "/login",
        {
          email: email.trim().toLowerCase(),
          password,
        }
      );

      if (data?.access_token) {
        const normalizedEmail = email.trim().toLowerCase();
        localStorage.setItem("token", data.access_token);
        localStorage.setItem("access_token", data.access_token);
        if (data.refresh_token) {
          localStorage.setItem("refresh_token", data.refresh_token);
        }
        localStorage.setItem("user", JSON.stringify({ email: normalizedEmail }));
        // Clean up any legacy, non-namespaced results to avoid cross-account bleed
        try {
          localStorage.removeItem("analysisResults");
          localStorage.removeItem("analysis");
          // Also clear guest-scoped results
          localStorage.removeItem("analysisResults:guest");
        } catch (storageError) {
          console.warn("[Login] unable to clear legacy analysis cache", storageError);
        }

        login(
          {
            accessToken: data.access_token,
            refreshToken: data.refresh_token,
          },
          normalizedEmail
        );
        console.log("[Login] success; tokens stored");
        window.dispatchEvent(new window.Event("auth:tokens-updated"));
        navigate("/analyzer");
      } else {
        setErrorMessage(data?.message || "Invalid login response from server.");
      }
    } catch (error) {
      console.error("[Login] failed", error);
      if (error?.response?.status === 401) {
        setErrorMessage("Login failed. Check credentials.");
      } else {
        setErrorMessage("Login failed. Please try again.");
      }
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <section className="mx-auto flex max-w-md flex-col gap-6 px-6 py-16">
      <header className="space-y-3 text-center">
        <p className="text-sm uppercase tracking-[0.3em] text-primary-light">
          Welcome Back
        </p>
        <h1 className="text-3xl font-semibold text-slate-50">Log in to Resume Genius</h1>
        <p className="text-sm text-slate-300">
          Access your personalized resume analyses and continue optimizing.
        </p>
      </header>

      <form
        onSubmit={handleSubmit}
        className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/60 p-6 shadow-lg shadow-slate-900/40"
      >
        <div className="flex flex-col gap-2">
          <label htmlFor="email" className="text-sm font-medium text-slate-200">
            Email
          </label>
          <input
            id="email"
            type="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            className="rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-2 text-sm text-slate-100 outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/40"
            placeholder="you@example.com"
          />
        </div>
        <div className="flex flex-col gap-2">
          <label htmlFor="password" className="text-sm font-medium text-slate-200">
            Password
          </label>
          <input
            id="password"
            type="password"
            required
            minLength={8}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className="rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-2 text-sm text-slate-100 outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/40"
            placeholder="********"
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
          {isLoading ? "Signing In..." : "Log In"}
        </button>
      </form>

      <p className="text-center text-sm text-slate-400">
        Forgot your password?{" "}
        <Link
          to="/reset-password"
          className="font-semibold text-primary-light underline decoration-dotted underline-offset-4"
        >
          Reset it now.
        </Link>
      </p>

      <p className="text-center text-sm text-slate-400">
        Don&apos;t have an account?{" "}
        <Link
          to="/register"
          className="font-semibold text-primary-light underline decoration-dotted underline-offset-4"
        >
          Create one in seconds.
        </Link>
      </p>
    </section>
  );
}
