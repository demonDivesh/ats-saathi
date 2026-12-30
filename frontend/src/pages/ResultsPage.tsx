import { useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  BookmarkCheck,
  CheckCircle2,
  Download,
  FileJson,
  FileSearch,
  GitCompare,
  Info,
  XCircle,
} from "lucide-react";
import { useAnalysis } from "../features/analysis/AnalysisContext";
import { useAuth } from "../features/auth/AuthContext";
import { api, ApiError } from "../services/api";
import { priorityBadgeClass, scoreTone } from "../utils/format";
import {
  Alert,
  Badge,
  Button,
  Card,
  EmptyState,
  ScoreGauge,
} from "../components/ui/Primitives";
import { FeedbackModeToggle } from "../components/analysis/FeedbackModeToggle";
import { ScoreBreakdownChart } from "../components/analysis/ScoreBreakdownChart";

export function ResultsPage() {
  const { currentAnalysis, switchFeedbackMode, isSwitchingMode } = useAnalysis();
  const { user } = useAuth();
  const [exporting, setExporting] = useState<"pdf" | "json" | null>(null);
  const [saveState, setSaveState] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (!currentAnalysis) {
    return (
      <EmptyState
        icon={<FileSearch className="h-6 w-6" />}
        title="No analysis loaded yet"
        description="Upload or paste a resume and target job description to generate a transparent, deterministic compatibility breakdown."
        action={
          <Link to="/analyze">
            <Button>Start Free Analysis</Button>
          </Link>
        }
      />
    );
  }

  const a = currentAnalysis;
  const tone = scoreTone(a.overall_score);
  const honest = a.feedback.mode === "no_sugarcoat";

  const handleExport = async (format: "pdf" | "json") => {
    setErrorMsg(null);
    setExporting(format);
    try {
      await api.exportReport(a, format);
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Failed to export report.");
    } finally {
      setExporting(null);
    }
  };

  const handleSaveToHistory = async () => {
    setErrorMsg(null);
    try {
      await api.saveHistory(a, true);
      setSaveState("Saved snapshot to your history (without raw resume text).");
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Could not save analysis.");
    }
  };

  return (
    <div className="space-y-6">
      {/* Header bar */}
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-ink">{a.job_title}</h1>
            <Badge className={`${tone.badgeBg} ${tone.badgeText}`}>{a.classification}</Badge>
            <Badge className="border-line bg-subtle text-muted">
              Profile: {a.profile_used.replace("_", " ")}
            </Badge>
          </div>
          <p className="mt-1 text-xs text-muted">
            {a.company_name ? `${a.company_name} · ` : ""}Algorithm v{a.algorithm_version} · Method: {a.capabilities_used.semantic_method}
            {a.capabilities_used.active_level === 1 ? " (Rule-based + TF-IDF fallback)" : ""}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <FeedbackModeToggle
            mode={a.feedback.mode}
            language={a.feedback.language}
            disabled={isSwitchingMode}
            onModeChange={(m) => void switchFeedbackMode(m)}
            onLanguageChange={(l) => void switchFeedbackMode(a.feedback.mode, l)}
          />
          <Button
            variant="secondary"
            size="sm"
            disabled={exporting !== null}
            onClick={() => void handleExport("pdf")}
          >
            <Download className="h-3.5 w-3.5" />
            {exporting === "pdf" ? "Generating..." : "Export PDF"}
          </Button>
          <Button
            variant="secondary"
            size="sm"
            disabled={exporting !== null}
            onClick={() => void handleExport("json")}
          >
            <FileJson className="h-3.5 w-3.5" />
            JSON
          </Button>
          <Link to="/compare">
            <Button size="sm">
              <GitCompare className="h-3.5 w-3.5" />
              Compare Improved
            </Button>
          </Link>
        </div>
      </div>

      {errorMsg ? <Alert tone="error">{errorMsg}</Alert> : null}
      {saveState ? <Alert tone="success">{saveState}</Alert> : null}

      {/* Top Score & Honest Feedback */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="flex flex-col items-center justify-center text-center lg:col-span-4">
          <ScoreGauge score={a.overall_score} size={176} label={a.classification} />
          <p className="mt-4 text-xs leading-relaxed text-muted">{a.classification_description}</p>
          <div className="mt-4 grid w-full grid-cols-2 gap-2 border-t border-line pt-4 text-left">
            <div>
              <div className="text-[11px] uppercase tracking-wider text-muted">Mandatory</div>
              <div className="tabular-nums text-lg font-bold text-ink">{a.mandatory_coverage_pct.toFixed(0)}%</div>
            </div>
            <div>
              <div className="text-[11px] uppercase tracking-wider text-muted">Preferred</div>
              <div className="tabular-nums text-lg font-bold text-ink">{a.preferred_coverage_pct.toFixed(0)}%</div>
            </div>
            <div>
              <div className="text-[11px] uppercase tracking-wider text-muted">Keywords</div>
              <div className="tabular-nums text-lg font-bold text-ink">{a.keyword_analysis.coverage_pct.toFixed(0)}%</div>
            </div>
            <div>
              <div className="text-[11px] uppercase tracking-wider text-muted">Weak Evidence</div>
              <div className="tabular-nums text-lg font-bold text-amber-700 dark:text-amber-400">
                {a.skill_gaps.weak_evidence.length}
              </div>
            </div>
          </div>
          {user ? (
            <Button
              variant="ghost"
              size="sm"
              className="mt-3 w-full"
              onClick={() => void handleSaveToHistory()}
            >
              <BookmarkCheck className="h-3.5 w-3.5" />
              Save Snapshot (Consent)
            </Button>
          ) : null}
        </Card>

        <Card
          className={`flex flex-col justify-between lg:col-span-8 ${
            honest ? "border-amber-400/70 bg-navy text-white" : ""
          }`}
        >
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span
                className={`text-xs font-semibold uppercase tracking-wider ${
                  honest ? "text-amber-400" : "text-brand"
                }`}
              >
                {honest ? "No Sugarcoat Mode — Direct Recruiter View" : "Standard Constructive Feedback"}
              </span>
              <span className={`text-[11px] ${honest ? "text-slate-300" : "text-muted"}`}>
                Switching tone never changes your score
              </span>
            </div>
            <h2 className={`mt-2 text-lg font-bold ${honest ? "text-white" : "text-ink"}`}>
              {a.feedback.headline}
            </h2>
            <p className={`mt-2.5 text-sm leading-relaxed ${honest ? "text-slate-200" : "text-muted"}`}>
              {a.feedback.narrative}
            </p>

            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <div className={`rounded-lg p-3.5 ${honest ? "bg-white/10" : "bg-emerald-50/70 dark:bg-emerald-950/30"}`}>
                <div className={`mb-2 text-xs font-semibold uppercase tracking-wider ${honest ? "text-emerald-300" : "text-emerald-800 dark:text-emerald-300"}`}>
                  Verified Strengths
                </div>
                <ul className={`space-y-1.5 text-xs ${honest ? "text-slate-100" : "text-emerald-950 dark:text-emerald-100"}`}>
                  {a.feedback.strengths.map((s) => (
                    <li key={s} className="flex items-start gap-1.5">
                      <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-500" />
                      <span>{s}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <div className={`rounded-lg p-3.5 ${honest ? "bg-white/10" : "bg-red-50/70 dark:bg-red-950/30"}`}>
                <div className={`mb-2 text-xs font-semibold uppercase tracking-wider ${honest ? "text-red-300" : "text-red-800 dark:text-red-300"}`}>
                  Key Weaknesses & Gaps
                </div>
                <ul className={`space-y-1.5 text-xs ${honest ? "text-slate-100" : "text-red-950 dark:text-red-100"}`}>
                  {a.feedback.critical_weaknesses.map((w) => (
                    <li key={w} className="flex items-start gap-1.5">
                      <XCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-red-400" />
                      <span>{w}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

          <p className={`mt-4 border-t pt-3 text-[11px] ${honest ? "border-white/15 text-slate-300" : "border-line text-muted"}`}>
            {a.feedback.disclaimer}
          </p>
        </Card>
      </div>

      {/* Category Breakdown & Deductions */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-6">
          <h2 className="text-base font-semibold text-ink">Category Score Breakdown</h2>
          <p className="mb-3 text-xs text-muted">Weighted contributions sum strictly to your overall score.</p>
          <ScoreBreakdownChart categories={a.categories} />
        </Card>

        <Card className="space-y-3 lg:col-span-6">
          <h2 className="text-base font-semibold text-ink">Deduction Audit Trail</h2>
          <div className="max-h-64 space-y-2.5 overflow-y-auto pr-1">
            {a.categories.flatMap((cat) =>
              cat.deductions.map((d, idx) => (
                <div
                  key={`${cat.key}-${idx}`}
                  className="rounded-lg border border-line bg-subtle/40 p-2.5 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-ink">{cat.label}</span>
                    <span className="tabular-nums font-semibold text-red-700 dark:text-red-400">
                      -{d.points_lost.toFixed(1)} pts
                    </span>
                  </div>
                  <p className="mt-1 text-muted">{d.reason}</p>
                  {d.evidence ? <p className="mt-0.5 text-[11px] text-muted italic">Evidence: {d.evidence}</p> : null}
                </div>
              ))
            )}
            {a.categories.every((c) => c.deductions.length === 0) ? (
              <p className="text-sm text-muted">No scoring deductions recorded.</p>
            ) : null}
          </div>
        </Card>
      </div>

      {/* Quick Skills Snapshot + Eligibility */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-ink">Skills Snapshot</h2>
            <Link to="/skills" className="text-xs font-medium text-brand hover:underline">
              Full skills & keywords view
            </Link>
          </div>
          <div>
            <div className="mb-1.5 text-xs font-semibold text-emerald-700 dark:text-emerald-400">
              Matched Mandatory ({a.skill_gaps.matched_mandatory.length})
            </div>
            <div className="flex flex-wrap gap-1.5">
              {a.skill_gaps.matched_mandatory.map((s) => (
                <Badge key={s.skill_id} className="border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300">
                  {s.name}
                  {s.status === "matched_weak_evidence" ? " (listed)" : ""}
                </Badge>
              ))}
              {a.skill_gaps.matched_mandatory.length === 0 ? <span className="text-xs text-muted">None matched.</span> : null}
            </div>
          </div>
          <div>
            <div className="mb-1.5 text-xs font-semibold text-red-700 dark:text-red-400">
              Missing Mandatory ({a.skill_gaps.missing_mandatory.length})
            </div>
            <div className="flex flex-wrap gap-1.5">
              {a.skill_gaps.missing_mandatory.map((s) => (
                <Badge key={s.skill_id} className="border-red-200 bg-red-50 text-red-800 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300">
                  {s.name}
                </Badge>
              ))}
              {a.skill_gaps.missing_mandatory.length === 0 ? <span className="text-xs text-muted">All detected mandatory skills matched.</span> : null}
            </div>
          </div>
        </Card>

        <Card className="space-y-3">
          <h2 className="text-base font-semibold text-ink">Eligibility Assessment</h2>
          <div className="space-y-2.5">
            {a.eligibility.map((el) => (
              <div key={el.criterion} className="rounded-lg border border-line p-3 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-ink">{el.criterion}</span>
                  <Badge
                    className={
                      el.status === "met"
                        ? "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/50 dark:text-emerald-300"
                        : el.status === "not_met"
                        ? "border-red-200 bg-red-50 text-red-800 dark:border-red-900 dark:bg-red-950/50 dark:text-red-300"
                        : "border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-900 dark:bg-amber-950/50 dark:text-amber-300"
                    }
                  >
                    {el.status.replace("_", " ")}
                  </Badge>
                </div>
                <div className="mt-1 text-muted">
                  <strong>Required:</strong> {el.required} | <strong>Found:</strong> {el.candidate_evidence}
                </div>
                <p className="mt-1 text-muted">{el.explanation}</p>
              </div>
            ))}
          </div>
        </Card>
      </div>

      {/* Formatting & Prioritized Roadmap */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="space-y-3">
          <h2 className="text-base font-semibold text-ink">ATS Formatting & Parsing Audit</h2>
          {a.formatting_issues.length === 0 ? (
            <Alert tone="success">
              No confirmed parsing problems or significant formatting risks were detected in the extracted document.
            </Alert>
          ) : (
            <div className="space-y-2.5">
              {a.formatting_issues.map((fi) => (
                <div key={fi.code} className="rounded-lg border border-line p-3 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1.5 font-semibold text-ink">
                      <AlertTriangle className={`h-3.5 w-3.5 ${fi.severity === "confirmed_problem" ? "text-red-600" : "text-amber-600"}`} />
                      {fi.title}
                    </span>
                    <Badge className={fi.severity === "confirmed_problem" ? priorityBadgeClass("critical") : priorityBadgeClass("medium")}>
                      {fi.severity.replace("_", " ")}
                    </Badge>
                  </div>
                  <p className="mt-1 text-muted">{fi.explanation}</p>
                  <p className="mt-1 text-ink"><strong>Fix:</strong> {fi.recommendation}</p>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-ink">Prioritized Improvement Roadmap</h2>
            <Link to="/improvements" className="text-xs font-medium text-brand hover:underline">
              Section-wise rewrites
            </Link>
          </div>
          <ol className="space-y-2.5">
            {a.feedback.roadmap.map((step) => (
              <li key={step.rank} className="rounded-lg border border-line p-3 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-ink">
                    {step.rank}. {step.title}
                  </span>
                  <Badge className={priorityBadgeClass(step.priority)}>{step.priority}</Badge>
                </div>
                <p className="mt-1 text-muted">{step.description}</p>
              </li>
            ))}
          </ol>
        </Card>
      </div>

      {/* Disclosures & Unavailable Evidence */}
      {a.unavailable_evidence.length > 0 ? (
        <Alert tone="info" title="Transparency & Unavailable Evidence Disclosures">
          <ul className="list-disc space-y-1 pl-4 text-xs">
            {a.unavailable_evidence.map((note) => (
              <li key={note}>
                <Info className="mr-1 inline h-3 w-3" />
                {note}
              </li>
            ))}
          </ul>
        </Alert>
      ) : null}
    </div>
  );
}
