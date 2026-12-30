import type {
  AnalysisRequest,
  AnalysisResponse,
  AuthUser,
  CapabilitiesResponse,
  CompareResponse,
  FeedbackLanguage,
  FeedbackMode,
  HistoryItemSummary,
  JobParseResponse,
  MethodologyResponse,
  ProfileMode,
  ResumeParseResponse,
  SamplesResponse,
} from "../types/api";

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");
const TOKEN_KEY = "ats_saathi_token";

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(message: string, status: number, code = "API_ERROR") {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export function getStoredToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setStoredToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    // Ignore storage errors in restricted contexts.
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getStoredToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(
      "Could not reach the ATS Saathi backend API. Ensure the server is running and accessible.",
      0,
      "NETWORK_ERROR"
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const contentType = response.headers.get("content-type") || "";
  if (!response.ok) {
    let message = `Request failed (HTTP ${response.status}).`;
    let code = `HTTP_${response.status}`;
    if (contentType.includes("application/json")) {
      const data = await response.json().catch(() => null);
      if (data?.error?.message) {
        message = data.error.message;
        code = data.error.code || code;
      }
    }
    throw new ApiError(message, response.status, code);
  }

  return (await response.json()) as T;
}

export const api = {
  getCapabilities: () => request<CapabilitiesResponse>("/api/v1/capabilities"),
  getMethodology: () => request<MethodologyResponse>("/api/v1/scoring/methodology"),
  getSamples: () => request<SamplesResponse>("/api/v1/samples"),
  searchSkills: (q: string) =>
    request<{ query: string; count: number; skills: Array<{ id: string; name: string; category: string; aliases: string[] }> }>(
      `/api/v1/skills/search?q=${encodeURIComponent(q)}&limit=25`
    ),

  parseResumeFile: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<ResumeParseResponse>("/api/v1/resumes/parse", { method: "POST", body: form });
  },
  parseResumeText: (text: string) => {
    const form = new FormData();
    form.append("text", text);
    return request<ResumeParseResponse>("/api/v1/resumes/parse", { method: "POST", body: form });
  },

  parseJobFile: (file: File, jobTitle?: string, companyName?: string) => {
    const form = new FormData();
    form.append("file", file);
    if (jobTitle) form.append("job_title", jobTitle);
    if (companyName) form.append("company_name", companyName);
    return request<JobParseResponse>("/api/v1/jobs/parse", { method: "POST", body: form });
  },

  analyze: (payload: AnalysisRequest) =>
    request<AnalysisResponse>("/api/v1/analysis", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  compare: (payload: {
    original_resume_text: string;
    improved_resume_text: string;
    jd_text: string;
    job_title?: string | null;
    company_name?: string | null;
    profile_mode: ProfileMode;
    feedback_mode: FeedbackMode;
    feedback_language: FeedbackLanguage;
    custom_weights?: Record<string, number> | null;
  }) =>
    request<CompareResponse>("/api/v1/analysis/compare", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  exportReport: async (analysis: AnalysisResponse, format: "pdf" | "json"): Promise<void> => {
    const headers = new Headers({ "Content-Type": "application/json" });
    const token = getStoredToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
    const response = await fetch(`${API_BASE}/api/v1/reports/export`, {
      method: "POST",
      headers,
      body: JSON.stringify({ format, analysis }),
    });
    if (!response.ok) {
      throw new ApiError(`Report export failed (HTTP ${response.status}).`, response.status);
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    const slug = (analysis.job_title || "report").toLowerCase().replace(/[^a-z0-9]+/g, "-").slice(0, 32);
    link.download = `ats-saathi-${slug}.${format}`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },

  // Optional auth & consented history
  register: (payload: { email: string; full_name: string; password: string }) =>
    request<{ access_token: string; user: AuthUser }>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  login: (payload: { email: string; password: string }) =>
    request<{ access_token: string; user: AuthUser }>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  me: () => request<AuthUser>("/api/v1/auth/me"),
  updatePreferences: (prefs: Partial<AuthUser["preferences"]>) =>
    request<AuthUser>("/api/v1/auth/preferences", {
      method: "PUT",
      body: JSON.stringify(prefs),
    }),
  deleteAccount: () => request<void>("/api/v1/auth/account", { method: "DELETE" }),

  listHistory: () => request<HistoryItemSummary[]>("/api/v1/history"),
  saveHistory: (analysis: AnalysisResponse, consentGranted: boolean) =>
    request<{ id: string; saved_at: string }>("/api/v1/history", {
      method: "POST",
      body: JSON.stringify({ consent_granted: consentGranted, analysis }),
    }),
  getHistoryItem: (id: string) =>
    request<{ id: string; created_at: string; analysis: AnalysisResponse }>(`/api/v1/history/${id}`),
  deleteHistoryItem: (id: string) =>
    request<void>(`/api/v1/history/${id}`, { method: "DELETE" }),
};
