import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { resetPassword } from "../api.js";

export default function ResetPasswordPage() {
  const navigate = useNavigate();
  const { token } = useParams();
  const [email, setEmail] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [status, setStatus] = useState({ type: "", message: "" });
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setStatus({ type: "", message: "" });

    const normalizedEmail = email.trim().toLowerCase();
    if (!token && !normalizedEmail) {
      setStatus({ type: "error", message: "Email is required." });
      return;
    }
    if (newPassword.length < 8) {
      setStatus({ type: "error", message: "Password must be at least 8 characters long." });
      return;
    }
    if (newPassword !== confirmPassword) {
      setStatus({ type: "error", message: "Passwords do not match." });
      return;
    }

    setIsSubmitting(true);
    try {
      await resetPassword(normalizedEmail, newPassword, token);
      setStatus({
        type: "success",
        message: "Password updated. You can now log in with your new password.",
      });
      window.setTimeout(() => navigate("/login"), 1200);
    } catch (error) {
      setStatus({
        type: "error",
        message: error.message || "Unable to reset password. Please try again.",
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <section className="mx-auto flex max-w-md flex-col gap-6 px-6 py-16">
      <header className="space-y-3 text-center">
        <p className="text-sm uppercase tracking-[0.3em] text-primary-light">Account Help</p>
        <h1 className="text-3xl font-semibold text-slate-50">Reset your password</h1>
        <p className="text-sm text-slate-300">
          {token
            ? "Enter a new password twice to complete your reset."
            : "Enter the email you used to register and choose a new password."}
        </p>
      </header>

      <form
        onSubmit={handleSubmit}
        className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/60 p-6 shadow-lg shadow-slate-900/40"
      >
        {!token && (
          <div className="flex flex-col gap-2">
            <label htmlFor="reset-email" className="text-sm font-medium text-slate-200">
              Email
            </label>
            <input
              id="reset-email"
              type="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className="rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-2 text-sm text-slate-100 outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/40"
              placeholder="you@example.com"
            />
          </div>
        )}
        <div className="flex flex-col gap-2">
          <label htmlFor="reset-password" className="text-sm font-medium text-slate-200">
            New Password
          </label>
          <input
            id="reset-password"
            type="password"
            required
            minLength={8}
            value={newPassword}
            onChange={(event) => setNewPassword(event.target.value)}
            className="rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-2 text-sm text-slate-100 outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/40"
            placeholder="At least 8 characters"
          />
        </div>
        <div className="flex flex-col gap-2">
          <label htmlFor="reset-confirm" className="text-sm font-medium text-slate-200">
            Confirm Password
          </label>
          <input
            id="reset-confirm"
            type="password"
            required
            minLength={8}
            value={confirmPassword}
            onChange={(event) => setConfirmPassword(event.target.value)}
            className="rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-2 text-sm text-slate-100 outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/40"
            placeholder="Repeat your password"
          />
        </div>

        {status.message && (
          <p
            className={`rounded-xl border px-4 py-3 text-sm ${
              status.type === "success"
                ? "border-green-500/30 bg-green-500/10 text-green-200"
                : "border-red-500/30 bg-red-500/10 text-red-200"
            }`}
          >
            {status.message}
          </p>
        )}

        <button
          type="submit"
          disabled={isSubmitting}
          className="inline-flex w-full items-center justify-center rounded-full bg-primary px-4 py-3 text-sm font-semibold text-white transition hover:bg-primary-dark disabled:cursor-not-allowed disabled:bg-slate-700"
        >
          {isSubmitting ? "Updating..." : "Reset Password"}
        </button>
      </form>

      <p className="text-center text-sm text-slate-400">
        Remembered it?{" "}
        <Link
          to="/login"
          className="font-semibold text-primary-light underline decoration-dotted underline-offset-4"
        >
          Head back to login.
        </Link>
      </p>
    </section>
  );
}
