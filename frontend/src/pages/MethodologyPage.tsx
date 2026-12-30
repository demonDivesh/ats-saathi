import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { api } from "../services/api";
import { Alert, Badge, Card, Skeleton } from "../components/ui/Primitives";
import { formatCategoryName } from "../utils/format";

export function MethodologyPage() {
  const [skillQuery, setSkillQuery] = useState("");
  const { data: method, isLoading, error } = useQuery({
    queryKey: ["methodology"],
    queryFn: api.getMethodology,
    staleTime: 300_000,
  });

  const { data: skillResults } = useQuery({
    queryKey: ["skill-search", skillQuery],
    queryFn: () => api.searchSkills(skillQuery),
    staleTime: 60_000,
  });

  if (isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-40 w-full" />
        <Skeleton className="h-40 w-full" />
      </div>
    );
  }

  if (error || !method) {
    return (
      <Alert tone="error" title="Could not load scoring methodology">
        Ensure the ATS Saathi backend is running and accessible.
      </Alert>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-ink">Scoring Methodology</h1>
        <p className="mt-1 text-sm text-muted">
          Algorithm version {method.algorithm_version} · Taxonomy version {method.taxonomy_version} ({method.total_taxonomy_skills} curated skills)
        </p>
      </div>

      <Alert tone="warning" title="Important transparency notice">
        {method.disclaimer}
      </Alert>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {method.categories.map((cat) => (
          <Card key={cat.key} className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-brand">Weight</span>
              <span className="tabular-nums text-xl font-bold text-ink">{cat.default_weight_pct}%</span>
            </div>
            <h2 className="text-base font-semibold text-ink">{cat.label}</h2>
            <p className="text-xs leading-relaxed text-muted">{cat.rationale}</p>
          </Card>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="text-base font-semibold text-ink">Classification Bands</h2>
          <p className="mt-1 text-xs text-muted">Internal compatibility levels, not hiring probabilities.</p>
          <div className="mt-4 space-y-2.5">
            {method.classification_bands.map((b) => (
              <div key={b.label} className="flex items-start justify-between gap-4 border-b border-line pb-2.5 last:border-b-0">
                <div>
                  <div className="text-sm font-semibold text-ink">{b.label}</div>
                  <div className="text-xs text-muted">{b.description}</div>
                </div>
                <Badge className="shrink-0 border-line bg-subtle text-ink tabular-nums">
                  {Math.round(b.min)}–{Math.round(b.max)}
                </Badge>
              </div>
            ))}
          </div>
        </Card>

        <Card>
          <h2 className="text-base font-semibold text-ink">Core Engineering Principles</h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-xs leading-relaxed text-muted">
            {method.principles.map((p) => (
              <li key={p}>{p}</li>
            ))}
          </ul>
          <h3 className="mt-5 text-sm font-semibold text-ink">Distinct-Technology Guardrails</h3>
          <p className="mt-1 text-xs text-muted">Never merged as synonyms:</p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {method.distinct_technology_guardrails.map(([a, b]) => (
              <Badge key={`${a}-${b}`} className="border-line bg-subtle text-ink">
                {a} ≠ {b}
              </Badge>
            ))}
          </div>
        </Card>
      </div>

      <Card className="space-y-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-base font-semibold text-ink">Explore Skill Taxonomy & Synonyms</h2>
            <p className="text-xs text-muted">Inspect canonical names and accepted abbreviations recognized by ATS Saathi.</p>
          </div>
          <div className="relative w-full sm:w-72">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted" />
            <input
              type="text"
              value={skillQuery}
              onChange={(e) => setSkillQuery(e.target.value)}
              placeholder="Search skills (e.g., postgres, k8s)..."
              aria-label="Search skills taxonomy"
              className="w-full rounded-lg border border-line bg-surface py-2 pl-9 pr-3 text-xs text-ink focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/30"
            />
          </div>
        </div>
        <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
          {(skillResults?.skills ?? []).slice(0, 15).map((s) => (
            <div key={s.id} className="rounded-lg border border-line p-2.5 text-xs">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-ink">{s.name}</span>
                <span className="text-[10px] text-muted">{formatCategoryName(s.category)}</span>
              </div>
              {s.aliases.length > 0 ? (
                <div className="mt-1 text-[11px] text-muted">Aliases: {s.aliases.join(", ")}</div>
              ) : (
                <div className="mt-1 text-[11px] text-muted">Canonical exact match</div>
              )}
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
