import { useState } from "react";
import { Link } from "react-router-dom";
import { FileSearch } from "lucide-react";
import { useAnalysis } from "../features/analysis/AnalysisContext";
import { formatCategoryName, priorityBadgeClass } from "../utils/format";
import { Alert, Badge, Button, Card, EmptyState } from "../components/ui/Primitives";
import type { SkillGapItem } from "../types/api";

type TabKey =
  | "missing_mandatory"
  | "matched_mandatory"
  | "weak_evidence"
  | "missing_preferred"
  | "matched_preferred"
  | "related_partial"
  | "additional";

const TABS: Array<{ key: TabKey; label: string }> = [
  { key: "missing_mandatory", label: "Missing Mandatory" },
  { key: "matched_mandatory", label: "Matched Mandatory" },
  { key: "weak_evidence", label: "Weak Evidence" },
  { key: "missing_preferred", label: "Missing Preferred" },
  { key: "matched_preferred", label: "Matched Preferred" },
  { key: "related_partial", label: "Related Only" },
  { key: "additional", label: "Additional Skills" },
];

export function SkillsPage() {
  const { currentAnalysis } = useAnalysis();
  const [activeTab, setActiveTab] = useState<TabKey>("missing_mandatory");

  if (!currentAnalysis) {
    return (
      <EmptyState
        icon={<FileSearch className="h-6 w-6" />}
        title="No skill gap analysis loaded"
        description="Run a resume analysis first to inspect matched, missing, related, and weakly evidenced skills."
        action={<Link to="/analyze"><Button>Start Free Analysis</Button></Link>}
      />
    );
  }

  const a = currentAnalysis;
  const items: SkillGapItem[] = a.skill_gaps[activeTab] ?? [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-ink">Skills & Keyword Gap Analysis</h1>
        <p className="mt-1 text-sm text-muted">
          Distinct technologies (such as Java vs JavaScript or React vs React Native) are never conflated. Never add skills you do not genuinely possess.
        </p>
      </div>

      {a.keyword_stuffing_flags.length > 0 ? (
        <Alert tone="warning" title="Keyword repetition detected (no score boost)">
          <ul className="list-disc pl-4 text-xs">
            {a.keyword_stuffing_flags.map((f) => (
              <li key={f.skill}>{f.reason}</li>
            ))}
          </ul>
        </Alert>
      ) : null}

      <div className="flex flex-wrap gap-2">
        {TABS.map((t) => {
          const count = a.skill_gaps[t.key]?.length ?? 0;
          const active = activeTab === t.key;
          return (
            <button
              key={t.key}
              type="button"
              onClick={() => setActiveTab(t.key)}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                active
                  ? "border-brand bg-brand text-white"
                  : "border-line bg-card text-ink hover:bg-subtle"
              }`}
            >
              {t.label}
              <span className={`tabular-nums rounded-full px-1.5 py-0.5 text-[10px] ${active ? "bg-white/20" : "bg-subtle text-muted"}`}>
                {count}
              </span>
            </button>
          );
        })}
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {items.map((item) => (
          <Card key={`${activeTab}-${item.skill_id}`} className="space-y-2.5">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h2 className="text-base font-semibold text-ink">{item.name}</h2>
                <div className="mt-0.5 text-xs text-muted">
                  {formatCategoryName(item.category)} · {item.requirement_type}
                  {item.evidence_strength ? ` · ${item.evidence_strength}` : ""}
                </div>
              </div>
              <Badge className={priorityBadgeClass(item.importance)}>{item.importance}</Badge>
            </div>
            <p className="text-xs leading-relaxed text-muted">{item.reason}</p>
            {item.jd_evidence ? (
              <div className="rounded-md bg-subtle/60 p-2 text-[11px] text-muted">
                <strong className="text-ink">JD Evidence:</strong> {item.jd_evidence}
              </div>
            ) : null}
            {item.resume_evidence ? (
              <div className="rounded-md bg-emerald-50/60 p-2 text-[11px] text-emerald-950 dark:bg-emerald-950/30 dark:text-emerald-100">
                <strong>Resume Evidence:</strong> {item.resume_evidence}
              </div>
            ) : null}
            {item.related_skills_found.length > 0 ? (
              <div className="text-[11px] text-amber-800 dark:text-amber-300">
                Adjacent skills found (not equivalent): {item.related_skills_found.join(", ")}
              </div>
            ) : null}
            <div className="border-t border-line pt-2 text-xs text-ink">
              <strong>Recommended action:</strong> {item.suggested_action}
            </div>
          </Card>
        ))}
        {items.length === 0 ? (
          <Card className="md:col-span-2 text-center text-sm text-muted py-8">
            No skills in this category for the current analysis.
          </Card>
        ) : null}
      </div>

      {/* Keyword Coverage */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="text-base font-semibold text-ink">
            Matched JD Keywords ({a.keyword_analysis.matched_keywords.length})
          </h2>
          <div className="mt-3 flex flex-wrap gap-1.5">
            {a.keyword_analysis.matched_keywords.map((kw) => (
              <Badge key={kw} className="border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300">
                {kw}
              </Badge>
            ))}
          </div>
        </Card>
        <Card>
          <h2 className="text-base font-semibold text-ink">
            Missing JD Keywords ({a.keyword_analysis.missing_keywords.length})
          </h2>
          <div className="mt-3 flex flex-wrap gap-1.5">
            {a.keyword_analysis.missing_keywords.map((kw) => (
              <Badge key={kw} className="border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-300">
                {kw}
              </Badge>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
