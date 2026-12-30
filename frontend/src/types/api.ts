export type ProfileMode = "auto" | "student" | "fresher" | "experienced" | "career_switcher";
export type FeedbackMode = "standard" | "no_sugarcoat";
export type FeedbackLanguage = "en" | "hi" | "hinglish";

export interface FormattingIssue {
  code: string;
  title: string;
  severity: "confirmed_problem" | "potential_risk" | "info";
  impact: "high" | "medium" | "low";
  explanation: string;
  recommendation: string;
  evidence?: string | null;
}

export interface Deduction {
  category: string;
  points_lost: number;
  reason: string;
  evidence?: string | null;
}

export interface CategoryScore {
  key: string;
  label: string;
  score: number;
  configured_weight: number;
  effective_weight: number;
  weighted_contribution: number;
  evaluated: boolean;
  unavailable_reason?: string | null;
  explanation: string;
  deductions: Deduction[];
}

export interface SkillGapItem {
  skill_id: string;
  name: string;
  category: string;
  requirement_type: "mandatory" | "preferred" | "additional";
  importance: "critical" | "high" | "medium" | "low";
  status: "matched_demonstrated" | "matched_weak_evidence" | "missing" | "related_only" | "additional";
  evidence_strength?: string | null;
  sections: string[];
  mention_count: number;
  resume_evidence?: string | null;
  jd_evidence?: string | null;
  related_skills_found: string[];
  reason: string;
  suggested_action: string;
}

export interface EligibilityItem {
  criterion: string;
  status: "met" | "partially_met" | "not_met" | "not_stated" | "needs_verification";
  required: string;
  candidate_evidence: string;
  explanation: string;
}

export interface SectionIssue {
  section: string;
  issue: string;
  why_it_matters: string;
  priority: "critical" | "high" | "medium" | "low";
  recommended_action: string;
  suggested_rewrite?: string | null;
  evidence?: string | null;
}

export interface RoadmapStep {
  rank: number;
  priority: "critical" | "high" | "medium" | "low";
  title: string;
  category: string;
  description: string;
  estimated_impact: "high" | "medium" | "low";
}

export interface FeedbackPackage {
  mode: FeedbackMode;
  language: FeedbackLanguage;
  headline: string;
  narrative: string;
  strengths: string[];
  critical_weaknesses: string[];
  section_issues: SectionIssue[];
  roadmap: RoadmapStep[];
  ollama_enhanced: boolean;
  disclaimer: string;
}

export interface ResumeParseResponse {
  filename?: string | null;
  source_type: string;
  parser_used: string;
  word_count: number;
  page_count: number;
  extracted_text: string;
  contact: Record<string, unknown>;
  links: Array<{ type: string; url: string }>;
  sections: Record<string, string>;
  section_headings_raw: string[];
  unusual_headings: string[];
  detected_profile: string;
  profile_confidence_note: string;
  estimated_experience_years: number;
  estimated_internship_months: number;
  project_count: number;
  has_quantified_outcomes: boolean;
  quantified_metric_count: number;
  formatting_issues: FormattingIssue[];
  formatting_metrics: Record<string, unknown>;
  parser_warnings: string[];
}

export interface JobParseResponse {
  filename?: string | null;
  source_type: string;
  job_title?: string | null;
  company_name?: string | null;
  location?: string | null;
  work_authorization?: string | null;
  min_experience_years?: number | null;
  max_experience_years?: number | null;
  is_fresher_friendly: boolean;
  education_requirements: string[];
  certifications_mentioned: string[];
  responsibilities: string[];
  mandatory_skills: string[];
  preferred_skills: string[];
  word_count: number;
  extracted_text: string;
}

export interface AnalysisRequest {
  resume_text: string;
  jd_text: string;
  job_title?: string | null;
  company_name?: string | null;
  profile_mode: ProfileMode;
  feedback_mode: FeedbackMode;
  feedback_language: FeedbackLanguage;
  custom_weights?: Record<string, number> | null;
  use_semantic_model?: boolean;
  use_ollama?: boolean;
  resume_meta?: Record<string, unknown> | null;
}

export interface AnalysisResponse {
  analysis_id: string;
  analyzed_at: string;
  algorithm_version: string;
  taxonomy_version: string;
  job_title: string;
  company_name?: string | null;
  overall_score: number;
  classification: string;
  classification_description: string;
  profile_detected: string;
  profile_used: string;
  profile_confidence_note: string;
  mandatory_coverage_pct: number;
  preferred_coverage_pct: number;
  categories: CategoryScore[];
  skill_gaps: {
    matched_mandatory: SkillGapItem[];
    missing_mandatory: SkillGapItem[];
    matched_preferred: SkillGapItem[];
    missing_preferred: SkillGapItem[];
    related_partial: SkillGapItem[];
    weak_evidence: SkillGapItem[];
    additional: SkillGapItem[];
  };
  keyword_analysis: {
    matched_keywords: string[];
    missing_keywords: string[];
    coverage_pct: number;
    general_jd_skills: string[];
  };
  eligibility: EligibilityItem[];
  formatting_issues: FormattingIssue[];
  formatting_metrics: Record<string, unknown>;
  keyword_stuffing_flags: Array<{
    skill: string;
    mention_count: number;
    density_pct: number;
    reason: string;
  }>;
  unavailable_evidence: string[];
  capabilities_used: {
    active_level: number;
    semantic_method: string;
    tfidf_cosine: number;
    embedding_cosine?: number | null;
    spacy_used: boolean;
    ollama_used: boolean;
    fallback_reason?: string | null;
    parser_used: string;
  };
  resume_summary: Record<string, unknown>;
  jd_summary: Record<string, unknown>;
  feedback: FeedbackPackage;
}

export interface CompareResponse {
  algorithm_version: string;
  job_title: string;
  original_score: number;
  improved_score: number;
  score_difference: number;
  original_classification: string;
  improved_classification: string;
  category_changes: Array<{
    key: string;
    label: string;
    original_score: number;
    improved_score: number;
    delta: number;
  }>;
  newly_matched_skills: string[];
  newly_evidenced_skills: string[];
  remaining_missing_mandatory: string[];
  remaining_missing_preferred: string[];
  resolved_formatting_issues: string[];
  remaining_formatting_issues: string[];
  wording_vs_skill_note: string;
  original_analysis: AnalysisResponse;
  improved_analysis: AnalysisResponse;
}

export interface CapabilitiesResponse {
  app_version: string;
  scoring_algorithm_version: string;
  taxonomy_version: string;
  active_default_level: number;
  levels: {
    level_1_rule_based: { available: boolean; methods: string[] };
    level_2_local_semantic: {
      available: boolean;
      model_name: string;
      loaded: boolean;
      spacy_available: boolean;
      unavailable_reason?: string | null;
    };
    level_3_ollama: {
      enabled: boolean;
      available: boolean;
      model: string;
      reason?: string | null;
    };
  };
  ocr: { available: boolean; reason?: string | null };
  privacy: {
    requires_registration: boolean;
    stores_resumes_by_default: boolean;
    external_ai_used: boolean;
  };
  limits: { max_upload_size_mb: number; allowed_extensions: string[] };
  free_memory_mb: number;
}

export interface MethodologyResponse {
  algorithm_version: string;
  taxonomy_version: string;
  disclaimer: string;
  categories: Array<{
    key: string;
    label: string;
    default_weight_pct: number;
    rationale: string;
  }>;
  classification_bands: Array<{
    min: number;
    max: number;
    label: string;
    description: string;
  }>;
  principles: string[];
  distinct_technology_guardrails: string[][];
  total_taxonomy_skills: number;
}

export interface SamplesResponse {
  resumes: Record<string, string>;
  job_descriptions: Record<string, string>;
}

export interface AuthUser {
  id: string;
  email: string;
  full_name: string;
  preferences: {
    default_feedback_mode: FeedbackMode;
    default_language: FeedbackLanguage;
    default_profile_mode: ProfileMode;
    allow_history_storage: boolean;
    theme: "light" | "dark";
  };
  created_at: string;
}

export interface HistoryItemSummary {
  id: string;
  job_title: string;
  company_name?: string | null;
  overall_score: number;
  classification: string;
  mandatory_coverage_pct: number;
  profile_mode: string;
  feedback_mode: string;
  feedback_language: string;
  algorithm_version: string;
  created_at: string;
}
