import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useQuery } from "@tanstack/react-query";
import { ArrowDownRight, ArrowUpRight, Loader2, Sparkles } from "lucide-react";
import { api, ApiError } from "../services/api";
import { useAnalysis } from "../features/analysis/AnalysisContext";
import { compareFormSchema, type CompareFormValues } from "../utils/validation";
import type { CompareResponse } from "../types/api";
import { Alert, Badge, Button, Card } from "../components/ui/Primitives";
import { FileDropzone } from "../components/upload/FileDropzone";

export function ComparePage() {
  const { lastInputs, customWeights } = useAnalysis();
  const [result, setResult] = useState<CompareResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const { data: samples } = useQuery({
    queryKey: ["samples"],
    queryFn: api.getSamples,
    staleTime: 300_000,
  });

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<CompareFormValues>({
    resolver: zodResolver(compareFormSchema),
    defaultValues: {
      originalText: lastInputs?.resumeText ?? "",
      improvedText: "",
      jdText: lastInputs?.jdText ?? "",
      jobTitle: lastInputs?.jobTitle ?? "",
      profileMode: lastInputs?.profileMode ?? "auto",
      feedbackMode: lastInputs?.feedbackMode ?? "standard",
      feedbackLanguage: lastInputs?.feedbackLanguage ?? "en",
    },
  });

  const handleUpload = async (field: "originalText" | "improvedText", file: File) => {
    setErrorMsg(null);
    try {
      const parsed = await api.parseResumeFile(file);
      setValue(field, parsed.extracted_text, { shouldValidate: true });
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Could not parse uploaded file.");
    }
  };

  const loadDemo = () => {
    if (!samples) return;
    setValue("originalText", samples.resumes.fresher_python ?? "", { shouldValidate: true });
    setValue("improvedText", samples.resumes.improved_python ?? "", { shouldValidate: true });
    setValue("jdText", samples.job_descriptions.backend_python ?? "", { shouldValidate: true });
    setErrorMsg(null);
  };

  const onSubmit = async (values: CompareFormValues) => {
    setErrorMsg(null);
    setLoading(true);
    try {
      const res = await api.compare({
        original_resume_text: values.originalText,
        improved_resume_text: values.improvedText,
        jd_text: values.jdText,
        job_title: values.jobTitle?.trim() || null,
        profile_mode: values.profileMode,
        feedback_mode: values.feedbackMode,
        feedback_language: values.feedbackLanguage,
        custom_weights: customWeights,
      });
      setResult(res);
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Comparison failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-ink">Compare Original vs Improved</h1>
          <p className="mt-1 text-sm text-muted">
            Evaluates both resumes against the exact same job description and scoring weights.
          </p>
        </div>
        {samples?.resumes.improved_python ? (
          <Button variant="secondary" size="sm" onClick={loadDemo}>
            <Sparkles className="h-3.5 w-3.5" />
            Load Comparison Sample
          </Button>
        ) : null}
      </div>

      {errorMsg ? <Alert tone="error">{errorMsg}</Alert> : null}

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
        <div className="grid gap-5 lg:grid-cols-2">
          <Card className="space-y-3">
            <h2 className="text-sm font-semibold text-ink">Original Resume</h2>
            <FileDropzone label="Upload original resume" onFileSelected={(f) => void handleUpload("originalText", f)} />
            <textarea
              rows={8}
              placeholder="Paste original resume text..."
              {...register("originalText")}
              className="w-full rounded-lg border border-line bg-surface p-3 font-mono text-xs text-ink"
            />
            {errors.originalText ? <p className="text-xs text-red-600">{errors.originalText.message}</p> : null}
          </Card>

          <Card className="space-y-3">
            <h2 className="text-sm font-semibold text-ink">Improved Resume</h2>
            <FileDropzone label="Upload improved resume" onFileSelected={(f) => void handleUpload("improvedText", f)} />
            <textarea
              rows={8}
              placeholder="Paste revised resume text..."
              {...register("improvedText")}
              className="w-full rounded-lg border border-line bg-surface p-3 font-mono text-xs text-ink"
            />
            {errors.improvedText ? <p className="text-xs text-red-600">{errors.improvedText.message}</p> : null}
          </Card>
        </div>

        <Card className="space-y-3">
          <label htmlFor="cmpJd" className="block text-sm font-semibold text-ink">Target Job Description</label>
          <textarea
            id="cmpJd"
            rows={5}
            placeholder="Paste the target job description used for both versions..."
            {...register("jdText")}
            className="w-full rounded-lg border border-line bg-surface p-3 font-mono text-xs text-ink"
          />
          {errors.jdText ? <p className="text-xs text-red-600">{errors.jdText.message}</p> : null}
          <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
            <select
              {...register("profileMode")}
              aria-label="Candidate profile mode"
              className="rounded-lg border border-line bg-card px-3 py-2 text-xs font-medium text-ink"
            >
              <option value="auto">Auto-detect profile</option>
              <option value="student">Student</option>
              <option value="fresher">Fresher</option>
              <option value="experienced">Experienced</option>
              <option value="career_switcher">Career Switcher</option>
            </select>
            <Button type="submit" disabled={loading}>
              {loading ? <><Loader2 className="h-4 w-4 animate-spin" /> Comparing...</> : "Compare Versions"}
            </Button>
          </div>
        </Card>
      </form>

      {result ? (
        <div className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-3">
            <Card className="text-center">
              <div className="text-xs font-semibold uppercase tracking-wider text-muted">Original</div>
              <div className="mt-1 tabular-nums text-3xl font-bold text-ink">{result.original_score.toFixed(1)}</div>
              <div className="text-xs text-muted">{result.original_classification}</div>
            </Card>
            <Card className="text-center">
              <div className="text-xs font-semibold uppercase tracking-wider text-muted">Improved</div>
              <div className="mt-1 tabular-nums text-3xl font-bold text-brand">{result.improved_score.toFixed(1)}</div>
              <div className="text-xs text-muted">{result.improved_classification}</div>
            </Card>
            <Card className="text-center">
              <div className="text-xs font-semibold uppercase tracking-wider text-muted">Score Change</div>
              <div
                className={`mt-1 inline-flex items-center gap-1 tabular-nums text-3xl font-bold ${
                  result.score_difference >= 0 ? "text-emerald-700 dark:text-emerald-400" : "text-red-700 dark:text-red-400"
                }`}
              >
                {result.score_difference >= 0 ? <ArrowUpRight className="h-6 w-6" /> : <ArrowDownRight className="h-6 w-6" />}
                {result.score_difference >= 0 ? `+${result.score_difference.toFixed(1)}` : result.score_difference.toFixed(1)}
              </div>
              <div className="text-xs text-muted">Algorithm v{result.algorithm_version}</div>
            </Card>
          </div>

          <Alert tone="info" title="Wording vs genuinely added skills">
            {result.wording_vs_skill_note}
          </Alert>

          <Card>
            <h2 className="text-base font-semibold text-ink">Category-Wise Delta</h2>
            <div className="mt-3 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-line text-muted">
                  <tr>
                    <th className="py-2 pr-4">Category</th>
                    <th className="py-2 pr-4">Original</th>
                    <th className="py-2 pr-4">Improved</th>
                    <th className="py-2">Change</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {result.category_changes.map((c) => (
                    <tr key={c.key}>
                      <td className="py-2.5 pr-4 font-medium text-ink">{c.label}</td>
                      <td className="py-2.5 pr-4 tabular-nums text-muted">{c.original_score.toFixed(1)}</td>
                      <td className="py-2.5 pr-4 tabular-nums text-ink">{c.improved_score.toFixed(1)}</td>
                      <td
                        className={`py-2.5 tabular-nums font-semibold ${
                          c.delta > 0 ? "text-emerald-700 dark:text-emerald-400" : c.delta < 0 ? "text-red-700 dark:text-red-400" : "text-muted"
                        }`}
                      >
                        {c.delta > 0 ? `+${c.delta.toFixed(1)}` : c.delta.toFixed(1)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          <div className="grid gap-4 md:grid-cols-2">
            <Card className="space-y-3">
              <h3 className="text-sm font-semibold text-ink">Newly Matched JD Skills ({result.newly_matched_skills.length})</h3>
              <div className="flex flex-wrap gap-1.5">
                {result.newly_matched_skills.map((s) => (
                  <Badge key={s} className="border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300">{s}</Badge>
                ))}
                {result.newly_matched_skills.length === 0 ? <span className="text-xs text-muted">None</span> : null}
              </div>
              <h3 className="pt-2 text-sm font-semibold text-ink">Resolved Formatting Issues ({result.resolved_formatting_issues.length})</h3>
              <ul className="list-disc pl-4 text-xs text-muted">
                {result.resolved_formatting_issues.map((i) => <li key={i}>{i}</li>)}
                {result.resolved_formatting_issues.length === 0 ? <li>No formatting issues changed.</li> : null}
              </ul>
            </Card>
            <Card className="space-y-3">
              <h3 className="text-sm font-semibold text-ink">Remaining Missing Mandatory ({result.remaining_missing_mandatory.length})</h3>
              <div className="flex flex-wrap gap-1.5">
                {result.remaining_missing_mandatory.map((s) => (
                  <Badge key={s} className="border-red-200 bg-red-50 text-red-800 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300">{s}</Badge>
                ))}
                {result.remaining_missing_mandatory.length === 0 ? <span className="text-xs text-muted">None remaining.</span> : null}
              </div>
              <h3 className="pt-2 text-sm font-semibold text-ink">Moved to Demonstrated Evidence ({result.newly_evidenced_skills.length})</h3>
              <div className="flex flex-wrap gap-1.5">
                {result.newly_evidenced_skills.map((s) => (
                  <Badge key={s} className="border-blue-200 bg-blue-50 text-blue-800 dark:border-blue-900 dark:bg-blue-950/40 dark:text-blue-300">{s}</Badge>
                ))}
                {result.newly_evidenced_skills.length === 0 ? <span className="text-xs text-muted">None moved.</span> : null}
              </div>
            </Card>
          </div>
        </div>
      ) : null}
    </div>
  );
}
