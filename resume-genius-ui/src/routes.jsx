import { Outlet, useLocation, useNavigate } from "react-router-dom";
import { useEffect } from "react";
import { Toaster } from "react-hot-toast";
import Navbar from "./components/Navbar.jsx";
import Footer from "./components/Footer.jsx";
import Home from "./pages/Home.jsx";
import Analyzer from "./pages/Analyzer.jsx";
import Preview from "./pages/Preview.jsx";
import PreviewsList from "./pages/PreviewsList.jsx";
import Login from "./pages/Login.jsx";
import Register from "./pages/Register.jsx";
import ResetPassword from "./pages/ResetPassword.jsx";
import Generate from "./pages/Generate.jsx";
import Critiques from "./pages/Critiques.jsx";
import CritiqueDetail from "./pages/CritiqueDetail.jsx";
import CoverLetter from "./pages/CoverLetter.jsx";
import Results from "./pages/Results.jsx";

function AuthWatcher() {
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    const publicPaths = ["/", "/login", "/register", "/generate-resume", "/cover-letter", "/reset-password"];

    const checkToken = () => {
      const token = localStorage.getItem("access_token") || localStorage.getItem("token");
      const isResetPath = location.pathname.startsWith("/reset-password");
      if (!token && !publicPaths.includes(location.pathname) && !isResetPath) {
        navigate("/login");
      }
    };

    checkToken();

    const handler = () => checkToken();
    window.addEventListener("auth:tokens-updated", handler);
    window.addEventListener("storage", handler);

    return () => {
      window.removeEventListener("auth:tokens-updated", handler);
      window.removeEventListener("storage", handler);
    };
  }, [location.pathname, navigate]);

  return null;
}

function RootLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100">
      <AuthWatcher />
      <Toaster
        position="top-center"
        toastOptions={{
          style: {
            background: "#0f172a",
            color: "#e2e8f0",
            border: "1px solid #1e293b",
          },
          success: {
            iconTheme: {
              primary: "#38bdf8",
              secondary: "#0f172a",
            },
          },
        }}
      />
      <Navbar />
      <main className="flex-1">
        <Outlet />
      </main>
      <Footer />
    </div>
  );
}

const routes = [
  {
    element: <RootLayout />,
    children: [
      { index: true, element: <Home /> },
      { path: "analyzer", element: <Analyzer /> },
      { path: "generate-resume", element: <Generate /> },
      { path: "preview/:id", element: <Preview /> },
      { path: "previews", element: <PreviewsList /> },
      { path: "critiques", element: <Critiques /> },
      { path: "critiques/:id", element: <CritiqueDetail /> },
      { path: "login", element: <Login /> },
      { path: "register", element: <Register /> },
      { path: "reset-password", element: <ResetPassword /> },
      { path: "reset-password/:token", element: <ResetPassword /> },
      { path: "cover-letter", element: <CoverLetter /> },
      { path: "results", element: <Results /> },
    ],
  },
];

export default routes;
