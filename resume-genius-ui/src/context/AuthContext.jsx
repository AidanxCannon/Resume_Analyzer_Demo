import { createContext, useContext, useEffect, useMemo, useState } from "react";

const AuthContext = createContext(undefined);

function getStoredEmail() {
  const stored = localStorage.getItem("user");
  if (!stored) return "";
  try {
    const parsed = JSON.parse(stored);
    return parsed?.email || "";
  } catch (error) {
    console.warn("[Auth] Failed to parse stored user", error);
    return "";
  }
}

export function AuthProvider({ children }) {
  const [accessToken, setAccessToken] = useState(
    () => localStorage.getItem("token") || localStorage.getItem("access_token") || ""
  );
  const [refreshToken, setRefreshToken] = useState(
    () => localStorage.getItem("refresh_token") || ""
  );
  const [userEmail, setUserEmail] = useState(getStoredEmail);

  useEffect(() => {
    const handleTokenUpdate = () => {
      setAccessToken(localStorage.getItem("token") || localStorage.getItem("access_token") || "");
      setRefreshToken(localStorage.getItem("refresh_token") || "");
      setUserEmail(getStoredEmail());
    };

    window.addEventListener("auth:tokens-updated", handleTokenUpdate);
    window.addEventListener("storage", handleTokenUpdate);
    return () => {
      window.removeEventListener("auth:tokens-updated", handleTokenUpdate);
      window.removeEventListener("storage", handleTokenUpdate);
    };
  }, []);

  const login = (tokens, email) => {
    const access = tokens?.accessToken || tokens?.token || "";
    const refresh = tokens?.refreshToken || "";
    const normalizedEmail = (email || "").trim().toLowerCase();

    if (access) {
      localStorage.setItem("token", access);
      localStorage.setItem("access_token", access);
    }
    if (refresh) {
      localStorage.setItem("refresh_token", refresh);
    }
    if (normalizedEmail) {
      localStorage.setItem("user", JSON.stringify({ email: normalizedEmail }));
    } else {
      localStorage.removeItem("user");
    }

    setAccessToken(access);
    setRefreshToken(refresh);
    setUserEmail(normalizedEmail);
    window.dispatchEvent(new window.Event("auth:tokens-updated"));
  };

  const logout = () => {
    setAccessToken("");
    setRefreshToken("");
    setUserEmail("");
    localStorage.removeItem("token");
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    localStorage.removeItem("user");
    window.dispatchEvent(new window.Event("auth:tokens-updated"));
  };

  const value = useMemo(
    () => ({
      accessToken,
      refreshToken,
      userEmail,
      isAuthenticated: Boolean(accessToken),
      login,
      logout,
    }),
    [accessToken, refreshToken, userEmail]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
