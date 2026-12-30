import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { CategoryScore } from "../../types/api";

function barColor(score: number): string {
  if (score >= 80) return "#15803d";
  if (score >= 60) return "#b45309";
  return "#b91c1c";
}

export function ScoreBreakdownChart({ categories }: { categories: CategoryScore[] }) {
  const data = categories.map((cat) => ({
    name: cat.label
      .replace("Technical & Role-Specific Skill Matching", "Skills")
      .replace("Keyword Relevance", "Keywords")
      .replace("Experience & Eligibility Relevance", "Experience")
      .replace("Semantic Relevance", "Semantic")
      .replace("ATS Formatting & Readability", "Formatting")
      .replace("Resume Completeness", "Completeness"),
    fullName: cat.label,
    score: cat.evaluated ? cat.score : 0,
    weight: cat.effective_weight,
    contribution: cat.weighted_contribution,
    evaluated: cat.evaluated,
  }));

  return (
    <div className="h-64 w-full" aria-label="Category score breakdown chart">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 4, right: 20, left: 10, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border-line)" horizontal={false} />
          <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11, fill: "var(--text-muted)" }} />
          <YAxis
            type="category"
            dataKey="name"
            width={88}
            tick={{ fontSize: 12, fill: "var(--text-ink)" }}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "var(--bg-card)",
              border: "1px solid var(--border-line)",
              borderRadius: "8px",
              fontSize: "12px",
              color: "var(--text-ink)",
            }}
            formatter={(_val, _name, item) => {
              const p = item?.payload as { score: number; weight: number; contribution: number; evaluated: boolean };
              if (!p?.evaluated) return ["N/A (weight redistributed)", "Score"];
              return [`${p.score.toFixed(1)}/100 (weight ${p.weight.toFixed(1)}%, +${p.contribution.toFixed(2)} pts)`, "Score"];
            }}
          />
          <Bar dataKey="score" radius={[0, 6, 6, 0]} barSize={20}>
            {data.map((entry) => (
              <Cell
                key={entry.name}
                fill={entry.evaluated ? barColor(entry.score) : "#94a3b8"}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
