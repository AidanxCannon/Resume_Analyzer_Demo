import axios from "axios";
import { toast } from "react-hot-toast";

const BASE_URL = import.meta.env.VITE_API_URL || import.meta.env.VITE_BACKEND_URL || "http://localhost:5000";

const API = axios.create({
  baseURL: BASE_URL,
  withCredentials: true,
});

API.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("access_token") || localStorage.getItem("token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    if (!config.headers["Content-Type"] && !(config.data instanceof FormData)) {
      config.headers["Content-Type"] = "application/json";
    }

    return config;
  },
  (error) => Promise.reject(error)
);

API.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const path = typeof window !== "undefined" ? window.location.pathname : "";
    const hasToken = Boolean(
      localStorage.getItem("access_token") || localStorage.getItem("token")
    );

    if (status === 401) {
      // Do not show a misleading session-expired toast on auth pages.
      const isAuthPage = ["/login", "/register", "/reset-password"].includes(path);
      if (!isAuthPage && hasToken) {
        toast.error("Session expired. Please log in again.");
      }
      // Clear any stale tokens and redirect only if not already on login
      localStorage.removeItem("access_token");
      localStorage.removeItem("token");
      localStorage.removeItem("refresh_token");
      window.dispatchEvent(new window.Event("auth:tokens-updated"));
      if (!isAuthPage && path !== "/login") {
        window.location.href = "/login";
      }
    } else if (
      error.code === "ERR_NETWORK" ||
      (typeof error.message === "string" && error.message.includes("Network Error"))
    ) {
      toast.error("Server not reachable. Check backend connection.");
    } else if (!error.response) {
      // Unknown error without response
      toast.error("Network error. Please try again.");
    }

    return Promise.reject(error);
  }
);

const api = API;

export function extractErrorMessage(error) {
  const responseData = error.response?.data;
  if (typeof responseData === "string") {
    return responseData;
  }
  return (
    responseData?.error?.message ||
    responseData?.message ||
    responseData?.error ||
    error.message ||
    "Request failed."
  );
}

export async function analyzeResume(resumeText, jobDesc) {
  if (!resumeText?.trim() || !jobDesc?.trim()) {
    throw new Error("Resume text and job description are required.");
  }

  try {
    const response = await api.post("/resume/analyze", {
      resume_text: resumeText,
      job_description: jobDesc,
    });
    return response.data;
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export async function improveResume(resumeText, jobDesc) {
  if (!resumeText?.trim() || !jobDesc?.trim()) {
    throw new Error("Resume text and job description are required.");
  }

  try {
    const response = await api.post("/improve", {
      resume_text: resumeText,
      job_description: jobDesc,
    });
    return response.data;
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export async function summarizeResume(resumeText) {
  if (!resumeText?.trim()) {
    throw new Error("Resume text is required.");
  }

  try {
    const response = await api.post("/summary", {
      resume_text: resumeText,
    });
    return response.data;
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export async function registerUser(email, password) {
  if (!email?.trim() || !password?.trim()) {
    throw new Error("Email and password are required.");
  }

  try {
    const response = await api.post("/register", {
      email: email.trim().toLowerCase(),
      password,
    });
    return response.data;
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export async function resetPassword(email, newPassword, token) {
  if (!email?.trim() || !newPassword?.trim()) {
    throw new Error("Email and new password are required.");
  }
  try {
    const { data } = await api.post("/auth/reset-password", {
      email: email.trim().toLowerCase(),
      new_password: newPassword,
      token,
    });
    return data;
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export async function createCheckoutSession(email, planType = "one_time") {
  try {
    const response = await api.post("/payments/create-checkout-session", {
      email,
      plan_type: planType,
    });
    return response.data;
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export async function fetchPreviews() {
  try {
    const { data } = await api.get("/previews");
    return Array.isArray(data) ? data : data?.items || [];
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export async function clearPreviews() {
  try {
    const { data } = await api.post("/previews/clear");
    return data;
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export async function deletePreview(id) {
  try {
    const { data } = await api.delete(`/previews/${id}`);
    return data;
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export async function renamePreview(id, jobTitle) {
  try {
    const { data } = await api.patch(`/previews/${id}`, { jobTitle });
    return data;
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export default api;

export async function fetchBuilderMetadata() {
  try {
    const { data } = await api.get("/resume/templates");
    return data;
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export async function fetchStylePresets() {
  try {
    const { data } = await api.get("/resume/builder/style-presets");
    return data;
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export async function requestBuilderPreview(payload) {
  try {
    const { data } = await api.post("/resume/preview", payload);
    return data;
  } catch (error) {
    const err = new Error(extractErrorMessage(error));
    if (error?.response?.data) err.details = error.response.data;
    throw err;
  }
}

export async function requestBuilderGeneration(payload) {
  try {
    const { data } = await api.post("/resume/builder/generate", payload);
    return data;
  } catch (error) {
    const err = new Error(extractErrorMessage(error));
    if (error?.response?.data) err.details = error.response.data;
    throw err;
  }
}

export async function requestBuilderExport(payload) {
  try {
    const { data } = await api.post("/resume/export", payload);
    return data;
  } catch (error) {
    const err = new Error(extractErrorMessage(error));
    if (error?.response?.data) err.details = error.response.data;
    throw err;
  }
}

export async function listCritiques() {
  try {
    const { data } = await api.get("/critiques");
    return data.items || [];
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export async function deleteCritique(id) {
  try {
    const { data } = await api.delete(`/critiques/${id}`);
    return data;
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export async function renameCritique(id, jobTitle) {
  try {
    const { data } = await api.patch(`/critiques/${id}`, { jobTitle });
    return data.critique;
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export async function reanalyzeCritique(id) {
  try {
    const { data } = await api.post(`/critiques/${id}/reanalyze`);
    return data.critique;
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export async function fetchCritique(id) {
  try {
    const { data } = await api.get(`/critiques/${id}`);
    return data.critique;
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

export async function saveResumeVersion(payload) {
  try {
    const { data } = await api.post("/resume/save", payload);
    return data;
  } catch (error) {
    throw new Error(extractErrorMessage(error));
  }
}

