"""Shared Pydantic schema types."""

from typing import Literal

from pydantic import BaseModel, Field

ProfileMode = Literal["auto", "student", "fresher", "experienced", "career_switcher"]
FeedbackMode = Literal["standard", "no_sugarcoat"]
FeedbackLanguage = Literal["en", "hi", "hinglish"]


class FormattingIssueSchema(BaseModel):
    code: str
    title: str
    severity: str
    impact: str
    explanation: str
    recommendation: str
    evidence: str | None = None


class DeductionSchema(BaseModel):
    category: str
    points_lost: float
    reason: str
    evidence: str | None = None


class CategoryScoreSchema(BaseModel):
    key: str
    label: str
    score: float
    configured_weight: float
    effective_weight: float
    weighted_contribution: float
    evaluated: bool
    unavailable_reason: str | None = None
    explanation: str
    deductions: list[DeductionSchema] = Field(default_factory=list)


class SkillGapItemSchema(BaseModel):
    skill_id: str
    name: str
    category: str
    requirement_type: str
    importance: str
    status: str
    evidence_strength: str | None = None
    sections: list[str] = Field(default_factory=list)
    mention_count: int = 0
    resume_evidence: str | None = None
    jd_evidence: str | None = None
    related_skills_found: list[str] = Field(default_factory=list)
    reason: str
    suggested_action: str


class EligibilityItemSchema(BaseModel):
    criterion: str
    status: str
    required: str
    candidate_evidence: str
    explanation: str


class SectionIssueSchema(BaseModel):
    section: str
    issue: str
    why_it_matters: str
    priority: str
    recommended_action: str
    suggested_rewrite: str | None = None
    evidence: str | None = None


class RoadmapStepSchema(BaseModel):
    rank: int
    priority: str
    title: str
    category: str
    description: str
    estimated_impact: str


class FeedbackPackageSchema(BaseModel):
    mode: FeedbackMode
    language: FeedbackLanguage
    headline: str
    narrative: str
    strengths: list[str]
    critical_weaknesses: list[str]
    section_issues: list[SectionIssueSchema]
    roadmap: list[RoadmapStepSchema]
    ollama_enhanced: bool = False
    disclaimer: str
