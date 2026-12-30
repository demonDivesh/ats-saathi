"""Resume parse, job parse, analysis, compare, report, auth, and history schemas."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.common import (
    CategoryScoreSchema,
    EligibilityItemSchema,
    FeedbackLanguage,
    FeedbackMode,
    FeedbackPackageSchema,
    FormattingIssueSchema,
    ProfileMode,
    SkillGapItemSchema,
)


class ResumeParseResponse(BaseModel):
    filename: str | None = None
    source_type: str
    parser_used: str
    word_count: int
    page_count: int
    extracted_text: str
    contact: dict[str, Any]
    links: list[dict[str, str]]
    sections: dict[str, str]
    section_headings_raw: list[str]
    unusual_headings: list[str]
    detected_profile: str
    profile_confidence_note: str
    estimated_experience_years: float
    estimated_internship_months: int
    project_count: int
    has_quantified_outcomes: bool
    quantified_metric_count: int
    formatting_issues: list[FormattingIssueSchema]
    formatting_metrics: dict[str, Any]
    parser_warnings: list[str]


class JobParseResponse(BaseModel):
    filename: str | None = None
    source_type: str
    job_title: str | None
    company_name: str | None
    location: str | None
    work_authorization: str | None
    min_experience_years: float | None
    max_experience_years: float | None
    is_fresher_friendly: bool
    education_requirements: list[str]
    certifications_mentioned: list[str]
    responsibilities: list[str]
    mandatory_skills: list[str]
    preferred_skills: list[str]
    word_count: int
    extracted_text: str


class AnalysisRequest(BaseModel):
    resume_text: str = Field(..., min_length=20, max_length=120000)
    jd_text: str = Field(..., min_length=20, max_length=80000)
    job_title: str | None = Field(default=None, max_length=200)
    company_name: str | None = Field(default=None, max_length=160)
    profile_mode: ProfileMode = "auto"
    feedback_mode: FeedbackMode = "standard"
    feedback_language: FeedbackLanguage = "en"
    custom_weights: dict[str, float] | None = None
    use_semantic_model: bool = True
    use_ollama: bool = False
    resume_meta: dict[str, Any] | None = None


class AnalysisResponse(BaseModel):
    analysis_id: str
    analyzed_at: str
    algorithm_version: str
    taxonomy_version: str
    job_title: str
    company_name: str | None = None
    overall_score: float
    classification: str
    classification_description: str
    profile_detected: str
    profile_used: str
    profile_confidence_note: str
    mandatory_coverage_pct: float
    preferred_coverage_pct: float
    categories: list[CategoryScoreSchema]
    skill_gaps: dict[str, list[SkillGapItemSchema]]
    keyword_analysis: dict[str, Any]
    eligibility: list[EligibilityItemSchema]
    formatting_issues: list[FormattingIssueSchema]
    formatting_metrics: dict[str, Any]
    keyword_stuffing_flags: list[dict[str, Any]]
    unavailable_evidence: list[str]
    capabilities_used: dict[str, Any]
    resume_summary: dict[str, Any]
    jd_summary: dict[str, Any]
    feedback: FeedbackPackageSchema


class CompareRequest(BaseModel):
    original_resume_text: str = Field(..., min_length=20, max_length=120000)
    improved_resume_text: str = Field(..., min_length=20, max_length=120000)
    jd_text: str = Field(..., min_length=20, max_length=80000)
    job_title: str | None = Field(default=None, max_length=200)
    company_name: str | None = Field(default=None, max_length=160)
    profile_mode: ProfileMode = "auto"
    feedback_mode: FeedbackMode = "standard"
    feedback_language: FeedbackLanguage = "en"
    custom_weights: dict[str, float] | None = None


class CompareResponse(BaseModel):
    algorithm_version: str
    job_title: str
    original_score: float
    improved_score: float
    score_difference: float
    original_classification: str
    improved_classification: str
    category_changes: list[dict[str, Any]]
    newly_matched_skills: list[str]
    newly_evidenced_skills: list[str]
    remaining_missing_mandatory: list[str]
    remaining_missing_preferred: list[str]
    resolved_formatting_issues: list[str]
    remaining_formatting_issues: list[str]
    wording_vs_skill_note: str
    original_analysis: AnalysisResponse
    improved_analysis: AnalysisResponse


class ReportExportRequest(BaseModel):
    format: Literal["pdf", "json"] = "pdf"
    analysis: dict[str, Any]


class AuthRegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)


class AuthLoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class PreferencesUpdateRequest(BaseModel):
    default_feedback_mode: FeedbackMode | None = None
    default_language: FeedbackLanguage | None = None
    default_profile_mode: ProfileMode | None = None
    allow_history_storage: bool | None = None
    theme: Literal["light", "dark"] | None = None


class SaveHistoryRequest(BaseModel):
    consent_granted: bool
    analysis: dict[str, Any]


class HistoryItemSummary(BaseModel):
    id: str
    job_title: str
    company_name: str | None
    overall_score: float
    classification: str
    mandatory_coverage_pct: float
    profile_mode: str
    feedback_mode: str
    feedback_language: str
    algorithm_version: str
    created_at: datetime
