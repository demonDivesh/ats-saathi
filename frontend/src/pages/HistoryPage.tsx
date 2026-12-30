import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Eye, Lock, Trash2 } from "lucide-react";
import { useAuth } from "../features/auth/AuthContext";
import { useAnalysis } from "../features/analysis/AnalysisContext";
import { api, ApiError } from "../services/api";
import { formatDateShort, scoreTone } from "../utils/format";
import { Alert, Badge, Button, Card } from "../components/ui/Primitives";

export function HistoryPage() {
  const { user, login, register, logout } = useAuth();
  const { setAnalysisResult } = useAnalysis();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [authTab, setAuthTab] = useState<"login" | "register">("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const { data: items, isLoading } = useQuery({
    queryKey: ["history", user?.id],
    queryFn: api.listHistory,
    enabled: Boolean(user),
  });

  const handleAuth = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setBusy(true);
    try {
      if (authTab === "login") await login(email, password);
      else await register(fullName, email, password);
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Authentication failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleOpen = async (id: string) => {
    setErrorMsg(null);
    try {
      const res = await api.getHistoryItem(id);
      setAnalysisResult(res.analysis);
      navigate("/results");
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Failed to open history item.");
    }
  };

  const handleDelete = async (id: string) => {
    setErrorMsg(null);
    try {
      await api.deleteHistoryItem(id);
      await queryClient.invalidateQueries({ queryKey: ["history", user?.id] });
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Failed to delete history item.");
    }
  };

  if (!user) {
    return (
      <div className="mx-auto max-w-lg space-y-6">
        <div className="text-center">
          <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-subtle text-brand">
            <Lock className="h-6 w-6" />
          </div>
          <h1 className="text-2xl font-bold text-ink">Optional Analysis History</h1>
          <p className="mt-1 text-sm text-muted">
            Basic resume analysis never requires an account. Sign in only if you want to save consented score snapshots (without raw resume text).
          </p>
        </div>

        <Card className="space-y-4">
          <div className="grid grid-cols-2 rounded-lg bg-subtle p-1 text-xs font-medium">
            <button
              type="button"
              onClick={() => setAuthTab("login")}
              className={`rounded-md py-1.5 ${authTab === "login" ? "bg-card text-ink shadow-xs" : "text-muted"}`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => setAuthTab("register")}
              className={`rounded-md py-1.5 ${authTab === "register" ? "bg-card text-ink shadow-xs" : "text-muted"}`}
            >
              Create Account
            </button>
          </div>

          {errorMsg ? <Alert tone="error">{errorMsg}</Alert> : null}

          <form onSubmit={(e) => void handleAuth(e)} className="space-y-3">
            {authTab === "register" ? (
              <div>
                <label htmlFor="authName" className="mb-1 block text-xs font-medium text-muted">Full name</label>
                <input
                  id="authName"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm text-ink"
                />
              </div>
            ) : null}
            <div>
              <label htmlFor="authEmail" className="mb-1 block text-xs font-medium text-muted">Email</label>
              <input
                id="authEmail"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm text-ink"
              />
            </div>
            <div>
              <label htmlFor="authPassword" className="mb-1 block text-xs font-medium text-muted">Password</label>
              <input
                id="authPassword"
                type="password"
                minLength={authTab === "register" ? 8 : 1}
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm text-ink"
              />
            </div>
            <Button type="submit" disabled={busy} className="w-full">
              {busy ? "Please wait..." : authTab === "login" ? "Sign In" : "Create Free Account"}
            </Button>
          </form>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-ink">Saved Analysis History</h1>
          <p className="mt-1 text-sm text-muted">
            Signed in as {user.email}. Only explicitly consented score snapshots are saved; raw resume files are never stored.
          </p>
        </div>
        <Button variant="secondary" size="sm" onClick={logout}>Sign Out</Button>
      </div>

      {errorMsg ? <Alert tone="error">{errorMsg}</Alert> : null}

      {isLoading ? (
        <Card className="py-8 text-center text-sm text-muted">Loading saved snapshots...</Card>
      ) : !items || items.length === 0 ? (
        <Card className="py-10 text-center text-sm text-muted">
          No saved snapshots yet. After running an analysis, click "Save Snapshot (Consent)" on the results page to keep a copy here.
        </Card>
      ) : (
        <div className="space-y-3">
          {items.map((item) => {
            const tone = scoreTone(item.overall_score);
            return (
              <Card key={item.id} className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-base font-semibold text-ink">{item.job_title}</h2>
                    <Badge className={`${tone.badgeBg} ${tone.badgeText} tabular-nums`}>
                      {item.overall_score.toFixed(1)}/100 · {item.classification}
                    </Badge>
                  </div>
                  <div className="mt-1 text-xs text-muted">
                    {item.company_name ? `${item.company_name} · ` : ""}
                    {formatDateShort(item.created_at)} · Profile: {item.profile_mode} · Mode: {item.feedback_mode.replace("_", " ")} · v{item.algorithm_version}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Button variant="secondary" size="sm" onClick={() => void handleOpen(item.id)}>
                    <Eye className="h-3.5 w-3.5" /> Open
                  </Button>
                  <Button variant="ghost" size="sm" aria-label="Delete snapshot" onClick={() => void handleDelete(item.id)}>
                    <Trash2 className="h-4 w-4 text-red-600" />
                  </Button>
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
