import { Link } from "react-router-dom";
import {
  ArrowRight,
  CheckCircle2,
  FileSearch,
  Flame,
  GitCompare,
  Lock,
  Scale,
  ShieldCheck,
  Target,
} from "lucide-react";
import { Card } from "../components/ui/Primitives";

const FEATURES = [
  {
    icon: Scale,
    title: "Deterministic, Explainable Scoring",
    desc: "Six weighted categories summing to 100. Identical inputs produce identical scores, and every deduction cites its exact reason.",
  },
  {
    icon: Flame,
    title: "No Sugarcoat Mode",
    desc: "Switch between constructive Standard feedback and blunt, recruiter-style honesty in English, Hindi, or Hinglish without altering the score.",
  },
  {
    icon: Target,
    title: "Mandatory vs Preferred Gaps",
    desc: "Separates must-have requirements from nice-to-haves, and distinguishes skills merely listed from skills proven inside projects or roles.",
  },
  {
    icon: FileSearch,
    title: "Real ATS Parsing Audit",
    desc: "Extracts PDF, DOCX, and TXT resumes safely to flag multi-column layouts, tables, unreadable glyphs, missing contacts, and unusual headings.",
  },
  {
    icon: GitCompare,
    title: "Before & After Comparison",
    desc: "Evaluate an original resume against your revised draft on the exact same job description and scoring weights to verify real progress.",
  },
  {
    icon: Lock,
    title: "Privacy-First by Default",
    desc: "No mandatory login, no paid AI APIs, no external transmission of resume data, and zero permanent resume storage without explicit consent.",
  },
];

const STEPS = [
  { num: "01", title: "Upload or Paste Resume", desc: "Add PDF, DOCX, TXT, or pasted text. Inspect the extracted text preview immediately." },
  { num: "02", title: "Add Target Job Description", desc: "Paste or upload the JD. ATS Saathi separates mandatory rules, preferred skills, and eligibility." },
  { num: "03", title: "Review Honest Breakdown", desc: "See your 0-100 score, deductions, skill gaps, formatting audit, and section-wise rewrites." },
  { num: "04", title: "Compare & Export Report", desc: "Re-test your revised resume side by side and download a clean PDF or JSON analysis report." },
];

const FAQS = [
  {
    q: "Is this an official employer ATS score?",
    a: "No. Every employer configures their own screening workflow differently. ATS Saathi provides a transparent, application-defined compatibility score to help you catch gaps before applying. It never guarantees shortlisting.",
  },
  {
    q: "Does ATS Saathi require paid AI keys or send my resume to third-party APIs?",
    a: "No. Core parsing, taxonomy matching, TF-IDF semantic scoring, recommendations, comparison, and PDF exports run locally with zero external AI calls and no credit card required.",
  },
  {
    q: "Are my resumes stored on the server?",
    a: "No. Guest analysis processes your document in memory and discards temporary content immediately. Only logged-in users who explicitly grant consent can save analysis snapshots (without raw resume text).",
  },
  {
    q: "Does turning on No Sugarcoat Mode lower my score?",
    a: "Never. Feedback mode changes the tone and directness of the narrative, not the deterministic score calculation.",
  },
  {
    q: "Does it work for students and freshers?",
    a: "Yes. Freshers and students are evaluated on projects, internships, coursework, technical skills, and certifications without automatic penalties for lacking full-time history on fresher-friendly job descriptions.",
  },
];

export function LandingPage() {
  return (
    <div className="space-y-16 py-4">
      {/* Hero */}
      <section className="relative overflow-hidden rounded-2xl border border-line bg-navy px-6 py-14 text-white sm:px-12 sm:py-20">
        <div className="max-w-3xl">
          <div className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs font-medium text-blue-100">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
            Free Core Analysis — No Login or Paid AI Required
          </div>
          <h1 className="mt-5 text-3xl font-extrabold tracking-tight sm:text-5xl">
            Real Scores. Honest Feedback. Better Opportunities.
          </h1>
          <p className="mt-5 max-w-2xl text-base leading-relaxed text-slate-200 sm:text-lg">
            ATS Saathi compares your resume against a target job description using transparent, deterministic scoring, real document parsing, mandatory vs preferred skill gap analysis, and recruiter-style feedback that never invents achievements.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            <Link
              to="/analyze"
              className="inline-flex items-center gap-2 rounded-lg bg-brand px-5 py-3 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-blue-500"
            >
              Start Free Analysis
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/methodology"
              className="inline-flex items-center gap-2 rounded-lg border border-white/25 bg-white/5 px-5 py-3 text-sm font-semibold text-white transition-colors hover:bg-white/15"
            >
              View Scoring Methodology
            </Link>
          </div>
          <div className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-xs text-slate-300">
            <span className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              Zero resume storage by default
            </span>
            <span className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              English, Hindi & Hinglish feedback
            </span>
            <span className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
              PDF, DOCX & TXT support
            </span>
          </div>
        </div>
      </section>

      {/* Key Features */}
      <section>
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold tracking-tight text-ink">
            Built for clarity, not inflated promises
          </h2>
          <p className="mt-2 text-sm text-muted">
            Every recommendation traces directly back to parsed evidence in your resume or the target job description.
          </p>
        </div>
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((feat) => (
            <Card key={feat.title} className="flex flex-col gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-subtle text-brand">
                <feat.icon className="h-5 w-5" />
              </div>
              <h3 className="text-base font-semibold text-ink">{feat.title}</h3>
              <p className="text-sm leading-relaxed text-muted">{feat.desc}</p>
            </Card>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section>
        <h2 className="text-2xl font-bold tracking-tight text-ink">How it works</h2>
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {STEPS.map((s) => (
            <Card key={s.num}>
              <div className="tabular-nums text-xs font-bold tracking-wider text-brand">STEP {s.num}</div>
              <h3 className="mt-2 text-base font-semibold text-ink">{s.title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-muted">{s.desc}</p>
            </Card>
          ))}
        </div>
      </section>

      {/* No Sugarcoat Mode Spotlight */}
      <section className="grid gap-6 lg:grid-cols-2">
        <Card className="border-l-4 border-l-brand">
          <div className="text-xs font-semibold uppercase tracking-wider text-brand">Standard Mode</div>
          <h3 className="mt-1 text-lg font-bold text-ink">Constructive & structured guidance</h3>
          <p className="mt-3 text-sm leading-relaxed text-muted">
            "Your resume shows relevant alignment with Python, FastAPI, and PostgreSQL. The highest-value opportunity to improve is addressing these missing mandatory requirements: Automated Testing and CI/CD (only include skills you genuinely possess)."
          </p>
        </Card>
        <Card className="border-l-4 border-l-amber-500 bg-navy text-white border-navy-light">
          <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-amber-400">
            <Flame className="h-3.5 w-3.5" />
            Flagship: No Sugarcoat Mode
          </div>
          <h3 className="mt-1 text-lg font-bold">Direct, recruiter-style honesty</h3>
          <p className="mt-3 text-sm leading-relaxed text-slate-200">
            "Your resume is currently a weak match for this role. Although Python and FastAPI are present, the job description requires database optimization and automated testing experience, neither of which is sufficiently demonstrated. Your project descriptions need stronger technical evidence."
          </p>
        </Card>
      </section>

      {/* Transparent Weights & Privacy */}
      <section className="grid gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="text-xl font-bold text-ink">Transparent scoring formula</h2>
          <p className="mt-2 text-sm text-muted">
            Application-defined starting weights (version 1.0.0) that normalize cleanly when a category lacks evaluable evidence:
          </p>
          <dl className="mt-4 space-y-2 text-sm">
            {[
              ["Technical & role-specific skills", "30%"],
              ["Keyword relevance (anti-stuffing)", "20%"],
              ["Experience & eligibility relevance", "20%"],
              ["Semantic relevance (TF-IDF / MiniLM)", "15%"],
              ["ATS formatting & readability", "10%"],
              ["Resume completeness", "5%"],
            ].map(([label, wt]) => (
              <div key={label} className="flex items-center justify-between border-b border-line pb-2 last:border-b-0">
                <dt className="text-ink">{label}</dt>
                <dd className="tabular-nums font-semibold text-brand">{wt}</dd>
              </div>
            ))}
          </dl>
        </Card>

        <Card>
          <h2 className="text-xl font-bold text-ink">Privacy by architecture</h2>
          <ul className="mt-4 space-y-3 text-sm text-muted">
            <li className="flex items-start gap-2.5">
              <Lock className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
              <span>Uploaded PDF, DOCX, and TXT files are validated and parsed in memory, never written permanently by default.</span>
            </li>
            <li className="flex items-start gap-2.5">
              <Lock className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
              <span>Full resumes and personal emails are excluded from structured server logs.</span>
            </li>
            <li className="flex items-start gap-2.5">
              <Lock className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
              <span>Optional saved history requires both an account and explicit per-save consent, with one-click deletion.</span>
            </li>
          </ul>
          <div className="mt-5">
            <Link to="/privacy" className="text-sm font-medium text-brand hover:underline">
              Read the full privacy policy
            </Link>
          </div>
        </Card>
      </section>

      {/* FAQ */}
      <section>
        <h2 className="text-2xl font-bold tracking-tight text-ink">Frequently asked questions</h2>
        <div className="mt-5 grid gap-4 md:grid-cols-2">
          {FAQS.map((item) => (
            <Card key={item.q}>
              <h3 className="text-sm font-semibold text-ink">{item.q}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{item.a}</p>
            </Card>
          ))}
        </div>
      </section>
    </div>
  );
}
