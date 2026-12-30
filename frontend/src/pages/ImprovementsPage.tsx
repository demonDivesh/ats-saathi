import { Link } from "react-router-dom";
import { FileSearch, GitCompare } from "lucide-react";
import { useAnalysis } from "../features/analysis/AnalysisContext";
import { priorityBadgeClass } from "../utils/format";
import { Alert, Badge, Button, Card, EmptyState } from "../components/ui/Primitives";
import { FeedbackModeToggle } from "../components/analysis/FeedbackModeToggle";

export function ImprovementsPage() {
  const { currentAnalysis, switchFeedbackMode, isSwitchingMode } = useAnalysis();

  if (!currentAnalysis) {
    return (
      <EmptyState
        icon={<FileSearch className="h-6 w-6" />}
        title="No section-wise recommendations yet"
        description="Run an analysis first to get honest, evidence-based improvement guidance for every resume section."
        action={<Link to="/analyze"><Button>Start Free Analysis</Button></Link>}
      />
    );
  }

  const a = currentAnalysis;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-ink">Section-Wise Improvements</h1>
          <p className="mt-1 text-sm text-muted">
            Actionable guidance without fabricated metrics, employers, or skills.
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
          <Link to="/compare">
            <Button size="sm">
              <GitCompare className="h-3.5 w-3.5" />
              Test Improved Draft
            </Button>
          </Link>
        </div>
      </div>

      <Alert tone="info">
        Suggestions never invent performance percentages or experience. When measurable impact is missing, ATS Saathi suggests what real fact you can measure instead.
      </Alert>

      <div className="space-y-4">
        {a.feedback.section_issues.map((issue, idx) => (
          <Card key={`${issue.section}-${idx}`} className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Badge className="border-line bg-subtle text-ink uppercase tracking-wider text-[10px]">
                  {issue.section}
                </Badge>
                <h2 className="text-base font-semibold text-ink">{issue.issue}</h2>
              </div>
              <Badge className={priorityBadgeClass(issue.priority)}>{issue.priority}</Badge>
            </div>
            <p className="text-xs text-muted">
              <strong className="text-ink">Why it matters:</strong> {issue.why_it_matters}
            </p>
            <p className="text-xs text-ink">
              <strong>Recommended action:</strong> {issue.recommended_action}
            </p>
            {issue.suggested_rewrite ? (
              <div className="rounded-lg border border-blue-200 bg-blue-50/50 p-3 text-xs text-blue-950 dark:border-blue-900 dark:bg-blue-950/30 dark:text-blue-100">
                <div className="mb-1 font-semibold">Suggested structure / rewrite guide</div>
                <p className="leading-relaxed">{issue.suggested_rewrite}</p>
              </div>
            ) : null}
            {issue.evidence ? (
              <div className="rounded-md bg-subtle/60 p-2 text-[11px] text-muted">
                <strong>Excerpt:</strong> {issue.evidence}
              </div>
            ) : null}
          </Card>
        ))}
        {a.feedback.section_issues.length === 0 ? (
          <Card className="py-10 text-center text-sm text-muted">
            No major section-level issues detected. Double-check wording clarity and links before applying.
          </Card>
        ) : null}
      </div>
    </div>
  );
}
