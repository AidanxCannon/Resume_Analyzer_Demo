import { useState } from "react";
import { Link, NavLink } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";

const navItems = [
  { label: "Home", to: "/" },
  { label: "Analyze Resume", to: "/analyzer" },
  { label: "Generate Resume", to: "/generate-resume" },
  { label: "My Resumes", to: "/previews" },
  { label: "Critiques", to: "/critiques" },
  { label: "Cover Letter (Coming Soon)", to: "/cover-letter" },
  { label: "Account / Reset Password", to: "/reset-password" },
];

export default function Navbar() {
  const [isOpen, setIsOpen] = useState(false);
  const { isAuthenticated, userEmail, logout } = useAuth();

  const handleLogout = () => {
    logout();
    setIsOpen(false);
  };

  return (
    <header className="border-b border-slate-800 bg-slate-950/70 backdrop-blur">
      <nav className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
        <Link to="/" className="text-xl font-semibold tracking-tight">
          Resume Genius
        </Link>
        <button
          type="button"
          className="inline-flex items-center justify-center rounded-md border border-slate-700 p-2 text-slate-200 transition hover:border-primary-light hover:text-primary-light md:hidden"
          onClick={() => setIsOpen((prev) => !prev)}
          aria-label="Toggle navigation"
        >
          <svg
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
            strokeWidth={1.5}
            stroke="currentColor"
            className="h-5 w-5"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M3.75 6.75h16.5M3.75 12h16.5m-16.5 5.25h16.5"
            />
          </svg>
        </button>
        <div
          className={`${
            isOpen ? "flex" : "hidden"
          } absolute left-0 top-full z-50 w-full flex-col gap-4 border-b border-slate-800 bg-slate-950 px-6 py-4 md:static md:flex md:w-auto md:flex-row md:items-center md:gap-6 md:border-none md:bg-transparent md:p-0`}
        >
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                [
                  "text-sm font-medium transition",
                  isActive
                    ? "text-primary-light"
                    : "text-slate-300 hover:text-primary-light",
                ].join(" ")
              }
              onClick={() => setIsOpen(false)}
            >
              {item.label}
            </NavLink>
          ))}
          {!isAuthenticated ? (
            <>
              <NavLink
                to="/login"
                className={({ isActive }) =>
                  [
                    "text-sm font-medium transition",
                    isActive
                      ? "text-primary-light"
                      : "text-slate-300 hover:text-primary-light",
                  ].join(" ")
                }
                onClick={() => setIsOpen(false)}
              >
                Log In
              </NavLink>
              <NavLink
                to="/register"
                className={({ isActive }) =>
                  [
                    "text-sm font-medium transition",
                    isActive
                      ? "text-primary-light"
                      : "text-slate-300 hover:text-primary-light",
                  ].join(" ")
                }
                onClick={() => setIsOpen(false)}
              >
                Sign Up
              </NavLink>
            </>
          ) : (
            <div className="flex flex-col gap-2 rounded-xl border border-slate-800 bg-slate-900/60 px-4 py-2 text-xs text-slate-300 md:flex-row md:items-center md:border-none md:bg-transparent md:px-0 md:text-sm">
              <span className="font-medium text-primary-light md:mr-3">
                {userEmail}
              </span>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center justify-center rounded-full border border-primary-light px-4 py-2 text-xs font-semibold text-primary-light transition hover:bg-primary-light hover:text-slate-950 md:text-sm"
              >
                Log Out
              </button>
            </div>
          )}
          <Link
            to="/analyzer"
            className="inline-flex items-center justify-center rounded-full border border-primary-light px-4 py-2 text-sm font-semibold text-primary-light transition hover:bg-primary-light hover:text-slate-950"
            onClick={() => setIsOpen(false)}
          >
            Try Now
          </Link>
        </div>
      </nav>
    </header>
  );
}
