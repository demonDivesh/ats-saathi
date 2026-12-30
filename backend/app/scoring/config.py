"""Configurable scoring weights, rationale, and classification bands."""

from dataclasses import dataclass, field

from app.core.version import SCORING_ALGORITHM_VERSION

DEFAULT_WEIGHTS: dict[str, float] = {
    "skill_matching": 30.0,
    "keyword_relevance": 20.0,
    "experience_eligibility": 20.0,
    "semantic_relevance": 15.0,
    "formatting_readability": 10.0,
    "completeness": 5.0,
}

CATEGORY_METADATA: dict[str, dict[str, str]] = {
    "skill_matching": {
        "label": "Technical & Role-Specific Skill Matching",
        "rationale": "Evaluates mandatory and preferred skills from the job description, prioritizing demonstrated usage in projects or experience over mere keyword listings.",
    },
    "keyword_relevance": {
        "label": "Keyword Relevance",
        "rationale": "Measures coverage of domain-specific unigrams and bigrams from the job description while ignoring stop words and guarding against keyword stuffing.",
    },
    "experience_eligibility": {
        "label": "Experience & Eligibility Relevance",
        "rationale": "Compares candidate profile (student, fresher, experienced, career switcher), estimated experience duration, degree signals, and internship/project depth against explicit JD requirements.",
    },
    "semantic_relevance": {
        "label": "Semantic Relevance",
        "rationale": "Captures contextual similarity between resume text and job description using TF-IDF cosine similarity (Level 1) or MiniLM dense embeddings (Level 2 when available).",
    },
    "formatting_readability": {
        "label": "ATS Formatting & Readability",
        "rationale": "Audits parsing health including selectable text, encoding integrity, contact details, layout columns/tables/graphics, heading conventions, and date consistency.",
    },
    "completeness": {
        "label": "Resume Completeness",
        "rationale": "Checks whether expected core sections (summary, skills, projects/experience, education, useful links, quantified outcomes) are present for the candidate's profile.",
    },
}

CLASSIFICATION_BANDS: list[tuple[float, float, str, str]] = [
    (90.0, 100.0, "Excellent Match", "Strong internal alignment across mandatory skills, context, evidence, and formatting."),
    (80.0, 89.99, "Strong Match", "Solid internal compatibility with only minor gaps or evidence refinements remaining."),
    (70.0, 79.99, "Good Match", "Competitive foundation with a few targeted improvements recommended before applying."),
    (60.0, 69.99, "Needs Improvement", "Noticeable gaps in mandatory requirements, technical evidence, or keyword relevance."),
    (40.0, 59.99, "Weak Match", "Significant missing mandatory qualifications or insufficient demonstrated evidence."),
    (0.0, 39.99, "Poor Match", "Low internal alignment with the target job description; major revision or role alignment needed."),
]


@dataclass(frozen=True)
class ScoringConfig:
    """Immutable, versioned scoring configuration."""

    version: str = SCORING_ALGORITHM_VERSION
    weights: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_WEIGHTS))
    mandatory_skill_share: float = 0.75
    preferred_skill_share: float = 0.25
    listed_only_evidence_credit: float = 0.72
    mentioned_only_evidence_credit: float = 0.55
    stuffing_repeat_threshold: int = 8

    def normalized_weights(self, active_categories: set[str] | None = None) -> dict[str, float]:
        """Normalize configured weights to sum strictly to 100.0 over active categories."""
        subset = {
            key: max(0.0, float(val))
            for key, val in self.weights.items()
            if active_categories is None or key in active_categories
        }
        total = sum(subset.values())
        if total <= 0:
            if not subset:
                return dict(DEFAULT_WEIGHTS)
            equal = 100.0 / len(subset)
            return {k: round(equal, 4) for k in subset}
        return {k: (v / total) * 100.0 for k, v in subset.items()}


def classify_score(score: float) -> tuple[str, str]:
    """Return (classification_label, description) for a clamped 0-100 score."""
    clamped = max(0.0, min(100.0, score))
    for lo, hi, label, desc in CLASSIFICATION_BANDS:
        if lo <= clamped <= hi:
            return label, desc
    return "Poor Match", CLASSIFICATION_BANDS[-1][3]


def validate_custom_weights(custom_weights: dict[str, float] | None) -> ScoringConfig:
    """Build a ScoringConfig from optional user-supplied weight overrides."""
    if not custom_weights:
        return ScoringConfig()
    merged = dict(DEFAULT_WEIGHTS)
    for k, v in custom_weights.items():
        if k in merged and v >= 0:
            merged[k] = float(v)
    if sum(merged.values()) <= 0:
        return ScoringConfig()
    return ScoringConfig(weights=merged)
