import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useQuery } from "@tanstack/react-query";
import { Eye, FileWarning, Info, Loader2, Sparkles } from "lucide-react";
import { api, ApiError } from "../services/api";
import { useAnalysis } from "../features/analysis/AnalysisContext";
import { analyzeFormSchema, type AnalyzeFormValues } from "../utils/validation";
import { Alert, Badge, Button, Card } from "../components/ui/Primitives";
import { FileDropzone } from "../components/upload/FileDropzone";
import { FeedbackModeToggle } from "../components/analysis/FeedbackModeToggle";
import type { ResumeParseResponse } from "../types/api";

export function AnalyzePage() {
  const navigate = useNavigate();
  const { setAnalysisResult, customWeights } = useAnalysis();
  const [resumeFile, setResumeFile] = useState<string | null>(null);
  const [jdFile, setJdFile] = useState<string | null>(null);
  const [parsedResumeMeta, setParsedResumeMeta] = useState<ResumeParseResponse | null>(null);
  const [parsingResume, setParsingResume] = useState(false);
  const [parsingJd, setParsingJd] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [showPreview, setShowPreview] = useState(false);

  const { data: capabilities } = useQuery({
    queryKey: ["capabilities"],
    queryFn: api.getCapabilities,
    staleTime: 60_000,
  });

  const { data: samples } = useQuery({
    queryKey: ["samples"],
    queryFn: api.getSamples,
    staleTime: 300_000,
  });

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors },
  } = useForm<AnalyzeFormValues>({
    resolver: zodResolver(analyzeFormSchema),
    defaultValues: {
      resumeText: "",
      jdText: "",
      jobTitle: "",
      companyName: "",
      profileMode: "auto",
      feedbackMode: "standard",
      feedbackLanguage: "en",
    },
  });

  const feedbackMode = watch("feedbackMode");
  const feedbackLanguage = watch("feedbackLanguage");
  const resumeText = watch("resumeText");

  const handleResumeUpload = async (file: File) => {
    setErrorMsg(null);
    setParsingResume(true);
    try {
      const parsed = await api.parseResumeFile(file);
      setResumeFile(parsed.filename || file.name);
      setParsedResumeMeta(parsed);
      setValue("resumeText", parsed.extracted_text, { shouldValidate: true });
      setShowPreview(true);
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Failed to parse the uploaded resume.");
    } finally {
      setParsingResume(false);
    }
  };

  const handleJdUpload = async (file: File) => {
    setErrorMsg(null);
    setParsingJd(true);
    try {
      const parsed = await api.parseJobFile(file, watch("jobTitle"), watch("companyName"));
      setJdFile(parsed.filename || file.name);
      setValue("jdText", parsed.extracted_text, { shouldValidate: true });
      if (parsed.job_title && !watch("jobTitle")) setValue("jobTitle", parsed.job_title);
      if (parsed.company_name && !watch("companyName")) setValue("companyName", parsed.company_name);
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Failed to parse the uploaded job description.");
    } finally {
      setParsingJd(false);
    }
  };

  const loadSample = (resumeKey: string, jdKey: string) => {
    if (!samples) return;
    const r = samples.resumes[resumeKey];
    const j = samples.job_descriptions[jdKey];
    if (r) {
      setValue("resumeText", r, { shouldValidate: true });
      setResumeFile(null);
      setParsedResumeMeta(null);
    }
    if (j) {
      setValue("jdText", j, { shouldValidate: true });
      setJdFile(null);
      setValue("jobTitle", "");
      setValue("companyName", "");
    }
    setErrorMsg(null);
  };

  const onSubmit = async (values: AnalyzeFormValues) => {
    setErrorMsg(null);
    setSubmitting(true);
    try {
      const resumeMeta = parsedResumeMeta
        ? {
            table_count: parsedResumeMeta.formatting_metrics.table_count,
            image_count: parsedResumeMeta.formatting_metrics.image_count,
            likely_multi_column: parsedResumeMeta.formatting_metrics.likely_multi_column,
            likely_scanned: parsedResumeMeta.formatting_metrics.likely_scanned,
            ocr_used: parsedResumeMeta.formatting_metrics.ocr_used,
            page_count: parsedResumeMeta.page_count,
            parser_used: parsedResumeMeta.parser_used,
            formatting_issues: parsedResumeMeta.formatting_issues,
          }
        : null;

      const result = await api.analyze({
        resume_text: values.resumeText,
        jd_text: values.jdText,
        job_title: values.jobTitle?.trim() || null,
        company_name: values.companyName?.trim() || null,
        profile_mode: values.profileMode,
        feedback_mode: values.feedbackMode,
        feedback_language: values.feedbackLanguage,
        custom_weights: customWeights,
        use_semantic_model: true,
        use_ollama: false,
        resume_meta: resumeMeta,
      });

      setAnalysisResult(result, {
        resumeText: values.resumeText,
        jdText: values.jdText,
        jobTitle: values.jobTitle,
        companyName: values.companyName,
        profileMode: values.profileMode,
        feedbackMode: values.feedbackMode,
        feedbackLanguage: values.feedbackLanguage,
        resumeMeta,
      });
      navigate("/results");
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Analysis failed. Please check your inputs and retry.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-ink sm:text-3xl">
            Analyze Your Resume
          </h1>
          <p className="mt-1 text-sm text-muted">
            Upload or paste your resume and target job description. Guest analysis requires no account and never stores your resume permanently.
          </p>
        </div>
        {capabilities ? (
          <Badge className="self-start border-blue-200 bg-blue-50 text-blue-800 dark:border-blue-900 dark:bg-blue-950/60 dark:text-blue-200">
            <Info className="h-3.5 w-3.5" />
            Active Engine: Level {capabilities.active_default_level}
            {capabilities.active_default_level === 1 ? " (Rule-based + TF-IDF)" : capabilities.active_default_level === 2 ? " (+ Local MiniLM)" : " (+ Local Ollama)"}
          </Badge>
        ) : null}
      </div>

      {capabilities && !capabilities.levels.level_2_local_semantic.available ? (
        <Alert tone="info" title="Running in reliable Level 1 fallback mode">
          Optional dense embedding model ({capabilities.levels.level_2_local_semantic.model_name}) is unavailable in this environment; ATS Saathi automatically uses deterministic rule-based matching, RapidFuzz, curated skill taxonomy, and TF-IDF cosine similarity.
        </Alert>
      ) : null}

      {samples && Object.keys(samples.resumes).length > 0 ? (
        <Card className="p-4">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-ink">
              <Sparkles className="h-3.5 w-3.5 text-brand" />
              Try synthetic sample pairs:
            </span>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => loadSample("fresher_python", "backend_python")}
            >
              Fresher vs Backend (2+ yrs)
            </Button>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => loadSample("fresher_python", "fresher_swe")}
            >
              Fresher vs Entry-Level Role
            </Button>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => loadSample("experienced_fullstack", "fullstack_senior")}
            >
              Experienced Full Stack
            </Button>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => loadSample("weak_generic", "backend_python")}
            >
              Weak Resume Demo
            </Button>
          </div>
        </Card>
      ) : null}

      {errorMsg ? <Alert tone="error" title="Could not complete request">{errorMsg}</Alert> : null}

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        <div className="grid gap-6 lg:grid-cols-2">
          {/* Resume Column */}
          <Card className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-ink">1. Resume Input</h2>
              <button
                type="button"
                onClick={() => setShowPreview((v) => !v)}
                className="inline-flex items-center gap-1 text-xs font-medium text-brand hover:underline"
              >
                <Eye className="h-3.5 w-3.5" />
                {showPreview ? "Hide extracted preview" : "Preview parsed text"}
              </button>
            </div>

            <FileDropzone
              label="Upload your resume"
              selectedFilename={resumeFile}
              loading={parsingResume}
              maxMb={capabilities?.limits.max_upload_size_mb ?? 5}
              onFileSelected={handleResumeUpload}
              onClear={() => {
                setResumeFile(null);
                setParsedResumeMeta(null);
              }}
            />

            {parsedResumeMeta?.parser_warnings?.length ? (
              <Alert tone="warning" title="Parser notice">
                <ul className="list-disc space-y-1 pl-4">
                  {parsedResumeMeta.parser_warnings.map((w) => (
                    <li key={w}>{w}</li>
                  ))}
                </ul>
              </Alert>
            ) : null}

            {parsedResumeMeta ? (
              <div className="flex flex-wrap gap-2 text-xs">
                <Badge className="border-line bg-subtle text-ink">
                  {parsedResumeMeta.page_count} page(s)
                </Badge>
                <Badge className="border-line bg-subtle text-ink">
                  {parsedResumeMeta.word_count} words
                </Badge>
                <Badge className="border-line bg-subtle text-ink">
                  Detected profile: {parsedResumeMeta.detected_profile}
                </Badge>
                <Badge className="border-line bg-subtle text-ink">
                  Parser: {parsedResumeMeta.parser_used}
                </Badge>
                {parsedResumeMeta.formatting_issues.some((i) => i.severity === "confirmed_problem") ? (
                  <Badge className="border-red-200 bg-red-50 text-red-800 dark:border-red-900 dark:bg-red-950/60 dark:text-red-300">
                    <FileWarning className="h-3 w-3" />
                    Parsing issues found
                  </Badge>
                ) : null}
              </div>
            ) : null}

            <div>
              <label htmlFor="resumeText" className="mb-1.5 block text-xs font-medium text-muted">
                Or paste / edit extracted resume text
              </label>
              <textarea
                id="resumeText"
                rows={12}
                placeholder="Paste your complete resume text here (Summary, Skills, Projects, Experience, Education)..."
                {...register("resumeText")}
                className="w-full rounded-lg border border-line bg-surface p-3 font-mono text-xs leading-relaxed text-ink focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/30"
              />
              {errors.resumeText ? (
                <p className="mt-1 text-xs text-red-600">{errors.resumeText.message}</p>
              ) : null}
            </div>

            {showPreview && resumeText.trim() ? (
              <div className="rounded-lg border border-line bg-subtle/50 p-3">
                <div className="mb-1.5 text-xs font-semibold text-ink">
                  Extracted Text Preview ({resumeText.trim().split(/\s+/).length} words)
                </div>
                <pre className="max-h-48 overflow-auto whitespace-pre-wrap break-words text-[11px] leading-relaxed text-muted">
                  {resumeText}
                </pre>
              </div>
            ) : null}
          </Card>

          {/* Job Description Column */}
          <Card className="space-y-4">
            <h2 className="text-base font-semibold text-ink">2. Target Job Description</h2>

            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label htmlFor="jobTitle" className="mb-1 block text-xs font-medium text-muted">
                  Job title (optional)
                </label>
                <input
                  id="jobTitle"
                  type="text"
                  placeholder="e.g., Backend Engineer"
                  {...register("jobTitle")}
                  className="w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm text-ink focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/30"
                />
              </div>
              <div>
                <label htmlFor="companyName" className="mb-1 block text-xs font-medium text-muted">
                  Company (optional)
                </label>
                <input
                  id="companyName"
                  type="text"
                  placeholder="e.g., Acme Systems"
                  {...register("companyName")}
                  className="w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm text-ink focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/30"
                />
              </div>
            </div>

            <FileDropzone
              label="Upload job description (optional)"
              selectedFilename={jdFile}
              loading={parsingJd}
              maxMb={capabilities?.limits.max_upload_size_mb ?? 5}
              onFileSelected={handleJdUpload}
              onClear={() => setJdFile(null)}
            />

            <div>
              <label htmlFor="jdText" className="mb-1.5 block text-xs font-medium text-muted">
                Paste job description text
              </label>
              <textarea
                id="jdText"
                rows={12}
                placeholder="Paste the full job description including Required Qualifications, Preferred Skills, and Responsibilities..."
                {...register("jdText")}
                className="w-full rounded-lg border border-line bg-surface p-3 font-mono text-xs leading-relaxed text-ink focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/30"
              />
              {errors.jdText ? (
                <p className="mt-1 text-xs text-red-600">{errors.jdText.message}</p>
              ) : null}
            </div>
          </Card>
        </div>

        {/* Options & Submit */}
        <Card className="flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap items-center gap-4">
            <div>
              <label htmlFor="profileMode" className="mb-1 block text-xs font-medium text-muted">
                Candidate profile mode
              </label>
              <select
                id="profileMode"
                {...register("profileMode")}
                className="rounded-lg border border-line bg-card px-3 py-1.5 text-xs font-medium text-ink focus:outline-none focus:ring-2 focus:ring-brand/40"
              >
                <option value="auto">Auto-detect</option>
                <option value="student">Student</option>
                <option value="fresher">Fresher (0-1 yrs)</option>
                <option value="experienced">Experienced</option>
                <option value="career_switcher">Career Switcher</option>
              </select>
            </div>

            <div>
              <div className="mb-1 text-xs font-medium text-muted">Feedback mode & language</div>
              <FeedbackModeToggle
                mode={feedbackMode}
                language={feedbackLanguage}
                onModeChange={(m) => setValue("feedbackMode", m)}
                onLanguageChange={(l) => setValue("feedbackLanguage", l)}
              />
            </div>
          </div>

          <Button type="submit" size="lg" disabled={submitting || parsingResume || parsingJd}>
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Analyzing...
              </>
            ) : (
              "Run ATS Analysis"
            )}
          </Button>
        </Card>
      </form>
    </div>
  );
}
