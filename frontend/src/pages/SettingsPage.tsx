import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { RotateCcw, Trash2 } from "lucide-react";
import { useTheme } from "../features/theme/ThemeContext";
import { useAnalysis } from "../features/analysis/AnalysisContext";
import { useAuth } from "../features/auth/AuthContext";
import { api, ApiError } from "../services/api";
import { Alert, Badge, Button, Card } from "../components/ui/Primitives";

const DEFAULT_WEIGHTS: Record<string, number> = {
  skill_matching: 30,
  keyword_relevance: 20,
  experience_eligibility: 20,
  semantic_relevance: 15,
  formatting_readability: 10,
  completeness: 5,
};

const WEIGHT_LABELS: Record<string, string> = {
  skill_matching: "Technical & Role-Specific Skills",
  keyword_relevance: "Keyword Relevance",
  experience_eligibility: "Experience & Eligibility",
  semantic_relevance: "Semantic Relevance",
  formatting_readability: "ATS Formatting & Readability",
  completeness: "Resume Completeness",
};

export function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const { customWeights, setCustomWeights, clearAnalysis } = useAnalysis();
  const { user, logout } = useAuth();
  const [draftWeights, setDraftWeights] = useState<Record<string, number>>(customWeights ?? DEFAULT_WEIGHTS);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: caps } = useQuery({
    queryKey: ["capabilities"],
    queryFn: api.getCapabilities,
    staleTime: 30_000,
  });

  const weightSum = Object.values(draftWeights).reduce((acc, v) => acc + v, 0);

  const applyWeights = () => {
    setErrorMsg(null);
    if (weightSum <= 0) {
      setErrorMsg("At least one scoring category weight must be greater than 0.");
      return;
    }
    setCustomWeights(draftWeights);
    setStatusMsg("Custom scoring weights saved locally for future analyses (automatically normalized to 100%).");
  };

  const resetWeights = () => {
    setDraftWeights(DEFAULT_WEIGHTS);
    setCustomWeights(null);
    setStatusMsg("Restored default ATS Saathi v1.0.0 scoring weights.");
  };

  const handleDeleteAccount = async () => {
    if (!window.confirm("Permanently delete your optional account and all saved analysis snapshots?")) return;
    try {
      await api.deleteAccount();
      logout();
      setStatusMsg("Your account and saved snapshots have been permanently deleted.");
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Failed to delete account.");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-ink">Settings & System Capabilities</h1>
        <p className="mt-1 text-sm text-muted">Customize appearance, local scoring weights, and inspect active NLP/fallback levels.</p>
      </div>

      {statusMsg ? <Alert tone="success">{statusMsg}</Alert> : null}
      {errorMsg ? <Alert tone="error">{errorMsg}</Alert> : null}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="space-y-4">
          <h2 className="text-base font-semibold text-ink">Appearance & Local Data</h2>
          <div className="flex items-center justify-between">
            <div>
              <div className="text-sm font-medium text-ink">Theme</div>
              <div className="text-xs text-muted">Choose light or dark display mode.</div>
            </div>
            <div className="inline-flex rounded-lg border border-line bg-subtle p-0.5 text-xs">
              <button
                type="button"
                onClick={() => setTheme("light")}
                className={`rounded-md px-3 py-1.5 font-medium ${theme === "light" ? "bg-card text-ink shadow-xs" : "text-muted"}`}
              >
                Light
              </button>
              <button
                type="button"
                onClick={() => setTheme("dark")}
                className={`rounded-md px-3 py-1.5 font-medium ${theme === "dark" ? "bg-card text-ink shadow-xs" : "text-muted"}`}
              >
                Dark
              </button>
            </div>
          </div>

          <div className="flex items-center justify-between border-t border-line pt-4">
            <div>
              <div className="text-sm font-medium text-ink">Clear session analysis</div>
              <div className="text-xs text-muted">Remove the active analysis from browser sessionStorage.</div>
            </div>
            <Button variant="secondary" size="sm" onClick={() => { clearAnalysis(); setStatusMsg("Active browser session cleared."); }}>
              Clear Session
            </Button>
          </div>
        </Card>

        <Card className="space-y-3">
          <h2 className="text-base font-semibold text-ink">Active Analysis Engines</h2>
          {caps ? (
            <div className="space-y-2.5 text-xs">
              <div className="flex items-center justify-between rounded-lg border border-line p-2.5">
                <span className="font-medium text-ink">Level 1: Rule-based + TF-IDF + Taxonomy</span>
                <Badge className="border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/50 dark:text-emerald-300">Active</Badge>
              </div>
              <div className="rounded-lg border border-line p-2.5">
                <div className="flex items-center justify-between">
                  <span className="font-medium text-ink">Level 2: Local Semantic ({caps.levels.level_2_local_semantic.model_name.split("/").pop()})</span>
                  <Badge className={caps.levels.level_2_local_semantic.available ? "border-emerald-200 bg-emerald-50 text-emerald-800" : "border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-900 dark:bg-amber-950/50 dark:text-amber-300"}>
                    {caps.levels.level_2_local_semantic.available ? "Available" : "Fallback to L1"}
                  </Badge>
                </div>
                {caps.levels.level_2_local_semantic.unavailable_reason ? (
                  <p className="mt-1 text-[11px] text-muted">{caps.levels.level_2_local_semantic.unavailable_reason}</p>
                ) : null}
              </div>
              <div className="rounded-lg border border-line p-2.5">
                <div className="flex items-center justify-between">
                  <span className="font-medium text-ink">Level 3: Optional Local Ollama ({caps.levels.level_3_ollama.model})</span>
                  <Badge className="border-line bg-subtle text-muted">
                    {caps.levels.level_3_ollama.available ? "Available" : "Disabled / Off"}
                  </Badge>
                </div>
                {caps.levels.level_3_ollama.reason ? (
                  <p className="mt-1 text-[11px] text-muted">{caps.levels.level_3_ollama.reason}</p>
                ) : null}
              </div>
              <div className="rounded-lg border border-line p-2.5">
                <div className="flex items-center justify-between">
                  <span className="font-medium text-ink">Local OCR (Tesseract for scanned PDFs)</span>
                  <Badge className="border-line bg-subtle text-muted">
                    {caps.ocr.available ? "Available" : "Manual Paste Fallback"}
                  </Badge>
                </div>
              </div>
            </div>
          ) : (
            <p className="text-xs text-muted">Loading server capability status...</p>
          )}
        </Card>
      </div>

      <Card className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-ink">Configurable Scoring Weights</h2>
            <p className="text-xs text-muted">
              Current sum: <span className="tabular-nums font-semibold text-ink">{weightSum.toFixed(0)}</span> (normalized automatically to 100% during scoring).
            </p>
          </div>
          <Button variant="ghost" size="sm" onClick={resetWeights}>
            <RotateCcw className="h-3.5 w-3.5" /> Reset Defaults
          </Button>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Object.keys(DEFAULT_WEIGHTS).map((key) => (
            <div key={key} className="space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <label htmlFor={`w-${key}`} className="font-medium text-ink">{WEIGHT_LABELS[key]}</label>
                <span className="tabular-nums text-muted">{draftWeights[key]}</span>
              </div>
              <input
                id={`w-${key}`}
                type="range"
                min={0}
                max={60}
                step={5}
                value={draftWeights[key]}
                onChange={(e) =>
                  setDraftWeights((prev) => ({ ...prev, [key]: Number(e.target.value) }))
                }
                className="w-full accent-brand"
              />
            </div>
          ))}
        </div>

        <div>
          <Button onClick={applyWeights}>Save Custom Weights</Button>
        </div>
      </Card>

      {user ? (
        <Card className="border-red-200 dark:border-red-900">
          <h2 className="text-base font-semibold text-red-700 dark:text-red-400">Account Data Deletion</h2>
          <p className="mt-1 text-xs text-muted">
            Permanently remove your account ({user.email}), consent records, and all saved analysis snapshots.
          </p>
          <Button variant="danger" size="sm" className="mt-4" onClick={() => void handleDeleteAccount()}>
            <Trash2 className="h-3.5 w-3.5" /> Delete Account & Saved Data
          </Button>
        </Card>
      ) : null}
    </div>
  );
}
