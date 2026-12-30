import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "../App";

const mockCapabilities = {
  app_version: "1.0.0",
  scoring_algorithm_version: "1.0.0",
  taxonomy_version: "1.0.0",
  active_default_level: 1,
  levels: {
    level_1_rule_based: { available: true, methods: ["tfidf_cosine"] },
    level_2_local_semantic: {
      available: false,
      model_name: "sentence-transformers/all-MiniLM-L6-v2",
      loaded: false,
      spacy_available: false,
      unavailable_reason: "Optional package not installed.",
    },
    level_3_ollama: { enabled: false, available: false, model: "llama3.2:1b", reason: "Disabled" },
  },
  ocr: { available: false, reason: "Not installed" },
  privacy: { requires_registration: false, stores_resumes_by_default: false, external_ai_used: false },
  limits: { max_upload_size_mb: 5, allowed_extensions: [".pdf", ".docx", ".txt"] },
  free_memory_mb: 2400,
};

const mockAnalysis = {
  analysis_id: "test-123",
  analyzed_at: "2026-12-30T18:00:00Z",
  algorithm_version: "1.0.0",
  taxonomy_version: "1.0.0",
  job_title: "Backend Python Engineer",
  company_name: "SampleCo",
  overall_score: 64.5,
  classification: "Needs Improvement",
  classification_description: "Noticeable gaps in mandatory requirements.",
  profile_detected: "fresher",
  profile_used: "fresher",
  profile_confidence_note: "Detected fresher profile.",
  mandatory_coverage_pct: 60,
  preferred_coverage_pct: 50,
  categories: [
    {
      key: "skill_matching",
      label: "Technical & Role-Specific Skill Matching",
      score: 60,
      configured_weight: 30,
      effective_weight: 30,
      weighted_contribution: 18,
      evaluated: true,
      explanation: "Matched 3/5 mandatory skills.",
      deductions: [{ category: "skill_matching", points_lost: 20, reason: "Missing mandatory skills: CI/CD." }],
    },
  ],
  skill_gaps: {
    matched_mandatory: [
      {
        skill_id: "python",
        name: "Python",
        category: "programming_language",
        requirement_type: "mandatory",
        importance: "critical",
        status: "matched_demonstrated",
        evidence_strength: "demonstrated",
        sections: ["projects"],
        mention_count: 3,
        reason: "Found in projects.",
        suggested_action: "Keep concrete evidence.",
        related_skills_found: [],
      },
    ],
    missing_mandatory: [
      {
        skill_id: "ci_cd",
        name: "CI/CD",
        category: "cloud_devops",
        requirement_type: "mandatory",
        importance: "critical",
        status: "missing",
        sections: [],
        mention_count: 0,
        reason: "Not found in resume.",
        suggested_action: "Only add if genuinely used.",
        related_skills_found: [],
      },
    ],
    matched_preferred: [],
    missing_preferred: [],
    related_partial: [],
    weak_evidence: [],
    additional: [],
  },
  keyword_analysis: { matched_keywords: ["python", "fastapi"], missing_keywords: ["ci/cd"], coverage_pct: 66.7, general_jd_skills: [] },
  eligibility: [
    {
      criterion: "Work Experience Duration",
      status: "not_met",
      required: "2+ years",
      candidate_evidence: "0.0 years",
      explanation: "Explicit requirement not satisfied.",
    },
  ],
  formatting_issues: [],
  formatting_metrics: {},
  keyword_stuffing_flags: [],
  unavailable_evidence: ["Fallback to Level 1."],
  capabilities_used: { active_level: 1, semantic_method: "tfidf_only", tfidf_cosine: 0.42, spacy_used: false, ollama_used: false, parser_used: "direct_text" },
  resume_summary: {},
  jd_summary: {},
  feedback: {
    mode: "standard",
    language: "en",
    headline: "Needs Improvement (65/100) for Backend Python Engineer",
    narrative: "Your resume shows alignment with Python.",
    strengths: ["Demonstrated Python."],
    critical_weaknesses: ["Missing CI/CD."],
    section_issues: [
      {
        section: "projects",
        issue: "Add CI/CD testing details.",
        why_it_matters: "Important for production.",
        priority: "high",
        recommended_action: "Document verified pipeline tests.",
      },
    ],
    roadmap: [
      { rank: 1, priority: "critical", title: "Close mandatory gaps", category: "skills", description: "Address CI/CD.", estimated_impact: "high" },
    ],
    ollama_enhanced: false,
    disclaimer: "Internal score only.",
  },
};

describe("ATS Saathi UI", () => {
  beforeEach(() => {
    sessionStorage.clear();
    localStorage.clear();
    vi.stubGlobal(
      "fetch",
      vi.fn((url: string | URL | Request) => {
        const u = String(url);
        if (u.includes("/api/v1/capabilities")) {
          return Promise.resolve(new Response(JSON.stringify(mockCapabilities), { status: 200, headers: { "Content-Type": "application/json" } }));
        }
        if (u.includes("/api/v1/samples")) {
          return Promise.resolve(new Response(JSON.stringify({ resumes: {}, job_descriptions: {} }), { status: 200, headers: { "Content-Type": "application/json" } }));
        }
        if (u.includes("/api/v1/analysis")) {
          return Promise.resolve(new Response(JSON.stringify(mockAnalysis), { status: 200, headers: { "Content-Type": "application/json" } }));
        }
        return Promise.resolve(new Response(JSON.stringify({}), { status: 200, headers: { "Content-Type": "application/json" } }));
      })
    );
  });

  it("renders landing page branding and navigates to analyze page", async () => {
    const user = userEvent.setup();
    window.history.pushState({}, "", "/");
    render(<App />);
    expect(screen.getByText(/Real Scores\. Honest Feedback\. Better Opportunities\./i)).toBeInTheDocument();
    await user.click(screen.getByRole("link", { name: /Start Free Analysis/i }));
    expect(await screen.findByText(/Analyze Your Resume/i)).toBeInTheDocument();
  });

  it("validates short input and submits valid analysis to results dashboard", async () => {
    const user = userEvent.setup();
    window.history.pushState({}, "", "/analyze");
    render(<App />);
    await user.click(screen.getByRole("button", { name: /Run ATS Analysis/i }));
    expect(await screen.findByText(/at least 20 characters of resume text/i)).toBeInTheDocument();

    await user.type(
      screen.getByLabelText(/paste \/ edit extracted resume text/i),
      "Aarav Verma Python FastAPI PostgreSQL developer building REST APIs with automated tests."
    );
    await user.type(
      screen.getByLabelText(/Paste job description text/i),
      "Backend Python Engineer required skills Python FastAPI PostgreSQL Docker CI/CD."
    );
    await user.click(screen.getByRole("button", { name: /Run ATS Analysis/i }));

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Backend Python Engineer" })).toBeInTheDocument();
    });
    expect(screen.getAllByText("Needs Improvement").length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/64\.5/).length).toBeGreaterThanOrEqual(1);

    await user.click(screen.getByRole("link", { name: "Skills & Keywords" }));
    expect(await screen.findByRole("heading", { name: /Skills & Keyword Gap Analysis/i })).toBeInTheDocument();
    expect(screen.getAllByText("CI/CD").length).toBeGreaterThanOrEqual(1);
  });
});
