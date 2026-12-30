"""Core deterministic ATS compatibility scoring engine with full audit trail."""

from dataclasses import dataclass, field
from typing import Any

from app.nlp.semantic import SemanticResult
from app.nlp.skill_extractor import ExtractedSkill, find_related_skills
from app.nlp.taxonomy import SkillTaxonomy
from app.parsers.job_parser import ParsedJobDescription
from app.parsers.resume_parser import ParsedResume
from app.scoring.config import CATEGORY_METADATA, ScoringConfig, classify_score


@dataclass
class Deduction:
    """Explicit reason points were lost within a category."""

    category: str
    points_lost: float
    reason: str
    evidence: str | None = None


@dataclass
class CategoryScore:
    """Score breakdown for one evaluation category."""

    key: str
    label: str
    score: float  # 0 to 100
    configured_weight: float
    effective_weight: float
    weighted_contribution: float
    evaluated: bool
    unavailable_reason: str | None = None
    explanation: str = ""
    deductions: list[Deduction] = field(default_factory=list)


@dataclass
class SkillGapItem:
    """Structured matched, missing, weak-evidence, or extra skill item."""

    skill_id: str
    name: str
    category: str
    requirement_type: str  # mandatory | preferred | additional
    importance: str  # critical | high | medium | low
    status: str  # matched_demonstrated | matched_weak_evidence | missing | related_only | additional
    evidence_strength: str | None = None
    sections: list[str] = field(default_factory=list)
    mention_count: int = 0
    resume_evidence: str | None = None
    jd_evidence: str | None = None
    related_skills_found: list[str] = field(default_factory=list)
    reason: str = ""
    suggested_action: str = ""


@dataclass
class EligibilityItem:
    """Explicit eligibility check result (experience, education, certifications, work auth)."""

    criterion: str
    status: str  # met | partially_met | not_met | not_stated | needs_verification
    required: str
    candidate_evidence: str
    explanation: str


@dataclass
class ScoringResult:
    """Complete deterministic scoring output independent of generative AI."""

    algorithm_version: str
    overall_score: float
    classification: str
    classification_description: str
    categories: list[CategoryScore]
    skill_gaps: dict[str, list[SkillGapItem]]
    eligibility: list[EligibilityItem]
    keyword_stuffing_flags: list[dict[str, Any]]
    unavailable_evidence: list[str]
    profile_used: str
    mandatory_coverage_pct: float
    preferred_coverage_pct: float


def _clamp(value: float) -> float:
    return round(max(0.0, min(100.0, value)), 1)


def _skill_importance(category: str, is_mandatory: bool) -> str:
    if is_mandatory:
        if category in {"programming_language", "backend", "frontend", "database", "cloud_devops", "api_architecture"}:
            return "critical"
        return "high"
    return "medium" if category != "soft_skill" else "low"


def _detect_keyword_stuffing(
    resume: ParsedResume,
    resume_skills: dict[str, ExtractedSkill],
    threshold: int,
) -> list[dict[str, Any]]:
    """Flag excessively repeated skill terms without allowing repetition to boost scores."""
    flags: list[dict[str, Any]] = []
    word_count = max(1, resume.word_count)
    for skill in sorted(resume_skills.values(), key=lambda s: (-s.mention_count, s.name)):
        density = skill.mention_count / word_count
        if skill.mention_count >= threshold or (skill.mention_count >= 5 and density > 0.04):
            flags.append(
                {
                    "skill": skill.name,
                    "mention_count": skill.mention_count,
                    "density_pct": round(density * 100, 2),
                    "reason": f"'{skill.name}' appears {skill.mention_count} times ({density * 100:.1f}% of all words). Repeated mentions are deduplicated and do not raise the score.",
                }
            )
    return flags[:8]


def _score_skills(
    resume_skills: dict[str, ExtractedSkill],
    mandatory_skills: dict[str, ExtractedSkill],
    preferred_skills: dict[str, ExtractedSkill],
    taxonomy: SkillTaxonomy,
    config: ScoringConfig,
) -> tuple[float, bool, str | None, str, list[Deduction], dict[str, list[SkillGapItem]], float, float]:
    buckets: dict[str, list[SkillGapItem]] = {
        "matched_mandatory": [],
        "missing_mandatory": [],
        "matched_preferred": [],
        "missing_preferred": [],
        "related_partial": [],
        "weak_evidence": [],
        "additional": [],
    }
    deductions: list[Deduction] = []

    def evaluate_group(
        group: dict[str, ExtractedSkill],
        is_mandatory: bool,
    ) -> tuple[float, float, int]:
        earned = 0.0
        possible = 0.0
        matched_count = 0
        req_type = "mandatory" if is_mandatory else "preferred"

        for sid in sorted(group.keys()):
            jd_skill = group[sid]
            entry = taxonomy.skills[sid]
            w = entry.weight
            possible += w
            importance = _skill_importance(entry.category, is_mandatory)

            if sid in resume_skills:
                r_skill = resume_skills[sid]
                matched_count += 1
                if r_skill.evidence_strength == "demonstrated":
                    credit = 1.0
                    status = "matched_demonstrated"
                    reason = f"Found in demonstrated section(s): {', '.join(r_skill.sections)}."
                    action = "Maintain concrete technical evidence showing how you used it."
                elif r_skill.evidence_strength == "listed":
                    credit = config.listed_only_evidence_credit
                    status = "matched_weak_evidence"
                    reason = f"Listed in {', '.join(r_skill.sections)} only without project or experience proof."
                    action = f"Add a truthful bullet in Projects or Experience describing where you actually used {entry.name}."
                else:
                    credit = config.mentioned_only_evidence_credit
                    status = "matched_weak_evidence"
                    reason = "Mentioned briefly without clear section context or hands-on proof."
                    action = f"Clarify your hands-on usage of {entry.name} in an experience or project bullet if applicable."

                earned += w * credit
                item = SkillGapItem(
                    skill_id=sid,
                    name=entry.name,
                    category=entry.category,
                    requirement_type=req_type,
                    importance=importance,
                    status=status,
                    evidence_strength=r_skill.evidence_strength,
                    sections=r_skill.sections,
                    mention_count=r_skill.mention_count,
                    resume_evidence=r_skill.evidence_snippet,
                    jd_evidence=jd_skill.evidence_snippet,
                    reason=reason,
                    suggested_action=action,
                )
                if is_mandatory:
                    buckets["matched_mandatory"].append(item)
                else:
                    buckets["matched_preferred"].append(item)
                if status == "matched_weak_evidence":
                    buckets["weak_evidence"].append(item)
            else:
                related = find_related_skills(entry, resume_skills, taxonomy)
                partial_credit = 0.2 if related else 0.0
                earned += w * partial_credit
                item = SkillGapItem(
                    skill_id=sid,
                    name=entry.name,
                    category=entry.category,
                    requirement_type=req_type,
                    importance=importance,
                    status="related_only" if related else "missing",
                    resume_evidence=None,
                    jd_evidence=jd_skill.evidence_snippet,
                    related_skills_found=related,
                    reason=(
                        f"Not found directly, though related skill(s) exist: {', '.join(related)}. Note: distinct technologies are not treated as equivalent."
                        if related
                        else f"Explicitly requested in the JD {req_type} section but not detected in your resume."
                    ),
                    suggested_action=(
                        f"Only add {entry.name} if you genuinely have experience with it; otherwise consider learning or building a small project using {entry.name}."
                    ),
                )
                if is_mandatory:
                    buckets["missing_mandatory"].append(item)
                else:
                    buckets["missing_preferred"].append(item)
                if related:
                    buckets["related_partial"].append(item)

        return earned, possible, matched_count

    m_earned, m_possible, m_count = evaluate_group(mandatory_skills, True)
    p_earned, p_possible, p_count = evaluate_group(preferred_skills, False)

    # Record additional resume skills not requested in JD.
    jd_all_ids = set(mandatory_skills) | set(preferred_skills)
    for sid in sorted(resume_skills.keys()):
        if sid not in jd_all_ids:
            rs = resume_skills[sid]
            buckets["additional"].append(
                SkillGapItem(
                    skill_id=sid,
                    name=rs.name,
                    category=rs.category,
                    requirement_type="additional",
                    importance="low",
                    status="additional",
                    evidence_strength=rs.evidence_strength,
                    sections=rs.sections,
                    mention_count=rs.mention_count,
                    resume_evidence=rs.evidence_snippet,
                    reason="Present in resume; not explicitly listed as mandatory or preferred in this JD.",
                    suggested_action="Keep if relevant to the role; trim unrelated skills if the resume feels crowded.",
                )
            )

    if m_possible == 0 and p_possible == 0:
        return (
            0.0,
            False,
            "No specific technical or role skills could be extracted from the job description; this category weight was redistributed.",
            "Insufficient structured skill requirements found in JD.",
            deductions,
            buckets,
            100.0,
            100.0,
        )

    m_pct = (m_count / len(mandatory_skills) * 100.0) if mandatory_skills else 100.0
    p_pct = (p_count / len(preferred_skills) * 100.0) if preferred_skills else 100.0

    if m_possible > 0 and p_possible > 0:
        m_ratio = m_earned / m_possible
        p_ratio = p_earned / p_possible
        raw_score = (config.mandatory_skill_share * m_ratio + config.preferred_skill_share * p_ratio) * 100.0
        explanation = (
            f"Matched {m_count}/{len(mandatory_skills)} mandatory and {p_count}/{len(preferred_skills)} preferred skills "
            f"(mandatory weighted {int(config.mandatory_skill_share * 100)}%, preferred {int(config.preferred_skill_share * 100)}%)."
        )
    elif m_possible > 0:
        raw_score = (m_earned / m_possible) * 100.0
        explanation = f"Matched {m_count}/{len(mandatory_skills)} mandatory skills (no separate preferred skills detected)."
    else:
        raw_score = (p_earned / p_possible) * 100.0
        explanation = f"Matched {p_count}/{len(preferred_skills)} preferred skills (no explicit mandatory skills detected)."

    if buckets["missing_mandatory"]:
        names = ", ".join(x.name for x in buckets["missing_mandatory"][:5])
        est_loss = round(max(1.0, (len(buckets["missing_mandatory"]) / max(1, len(mandatory_skills))) * (config.mandatory_skill_share if preferred_skills else 1.0) * 100.0), 1)
        deductions.append(
            Deduction(
                category="skill_matching",
                points_lost=est_loss,
                reason=f"Missing mandatory skills: {names}.",
                evidence=f"{len(buckets['missing_mandatory'])} mandatory requirement(s) not directly found.",
            )
        )
    weak_mand = [x.name for x in buckets["matched_mandatory"] if x.status == "matched_weak_evidence"]
    if weak_mand:
        est_loss = round(len(weak_mand) / max(1, len(mandatory_skills)) * (1.0 - config.listed_only_evidence_credit) * 100.0 * 0.75, 1)
        deductions.append(
            Deduction(
                category="skill_matching",
                points_lost=max(0.5, est_loss),
                reason=f"Listed-only skills needing project/experience evidence: {', '.join(weak_mand[:5])}.",
            )
        )
    if buckets["missing_preferred"]:
        names = ", ".join(x.name for x in buckets["missing_preferred"][:4])
        est_loss = round((len(buckets["missing_preferred"]) / max(1, len(preferred_skills))) * config.preferred_skill_share * 100.0, 1)
        deductions.append(
            Deduction(
                category="skill_matching",
                points_lost=max(0.5, est_loss),
                reason=f"Missing preferred skills: {names}.",
            )
        )

    return _clamp(raw_score), True, None, explanation, deductions, buckets, round(m_pct, 1), round(p_pct, 1)


def _score_keywords(
    semantic: SemanticResult,
    stuffing_flags: list[dict[str, Any]],
) -> tuple[float, bool, str | None, str, list[Deduction]]:
    total_kw = len(semantic.matched_keywords) + len(semantic.missing_keywords)
    if total_kw == 0:
        return 0.0, False, "No significant JD keywords extracted.", "Insufficient text for keyword analysis.", []
    score = semantic.keyword_coverage_ratio * 100.0
    deductions: list[Deduction] = []
    if semantic.missing_keywords:
        loss = round((1.0 - semantic.keyword_coverage_ratio) * 100.0, 1)
        deductions.append(
            Deduction(
                category="keyword_relevance",
                points_lost=loss,
                reason=f"{len(semantic.missing_keywords)} relevant JD keyword(s) absent from resume.",
                evidence=", ".join(semantic.missing_keywords[:6]),
            )
        )
    if stuffing_flags:
        penalty = min(10.0, 3.0 * len(stuffing_flags))
        score -= penalty
        deductions.append(
            Deduction(
                category="keyword_relevance",
                points_lost=penalty,
                reason="Potential keyword stuffing detected; repeated keywords were deduplicated and lightly penalized.",
                evidence=", ".join(f"{f['skill']} ({f['mention_count']}x)" for f in stuffing_flags[:3]),
            )
        )
    explanation = f"Covered {len(semantic.matched_keywords)}/{total_kw} high-signal JD keywords ({semantic.keyword_coverage_ratio * 100:.0f}%)."
    return _clamp(score), True, None, explanation, deductions


def _score_experience_and_eligibility(
    resume: ParsedResume,
    jd: ParsedJobDescription,
    profile: str,
) -> tuple[float, bool, str | None, str, list[Deduction], list[EligibilityItem]]:
    deductions: list[Deduction] = []
    eligibility: list[EligibilityItem] = []
    score = 100.0

    # 1. Experience requirement vs candidate profile.
    if jd.min_experience_years is not None and not jd.is_fresher_friendly:
        req = jd.min_experience_years
        cand = resume.estimated_experience_years
        if cand >= req:
            eligibility.append(
                EligibilityItem(
                    criterion="Work Experience Duration",
                    status="met",
                    required=f"{req:g}+ years",
                    candidate_evidence=f"~{cand:.1f} years estimated from date ranges",
                    explanation="Estimated non-internship experience meets or exceeds the stated minimum.",
                )
            )
        elif cand >= req * 0.65:
            loss = 18.0
            score -= loss
            deductions.append(
                Deduction(
                    category="experience_eligibility",
                    points_lost=loss,
                    reason=f"JD asks for {req:g}+ years; resume indicates ~{cand:.1f} years.",
                )
            )
            eligibility.append(
                EligibilityItem(
                    criterion="Work Experience Duration",
                    status="partially_met",
                    required=f"{req:g}+ years",
                    candidate_evidence=f"~{cand:.1f} years estimated",
                    explanation="Slightly below the stated threshold; strong demonstrated impact helps offset minor gaps.",
                )
            )
        else:
            loss = 38.0 if profile in {"student", "fresher"} else 34.0
            score -= loss
            deductions.append(
                Deduction(
                    category="experience_eligibility",
                    points_lost=loss,
                    reason=f"Explicit experience requirement ({req:g}+ years) is not met (~{cand:.1f} years full-time detected).",
                )
            )
            eligibility.append(
                EligibilityItem(
                    criterion="Work Experience Duration",
                    status="not_met",
                    required=f"{req:g}+ years",
                    candidate_evidence=f"~{cand:.1f} years full-time ({resume.estimated_internship_months} mo internship)",
                    explanation="This role explicitly specifies prior work experience that is not demonstrated here. Internships and projects are valuable but usually counted separately.",
                )
            )
    elif jd.is_fresher_friendly:
        # Never penalize freshers for missing full-time experience on fresher-friendly JDs.
        has_project_or_intern = resume.project_count >= 1 or resume.estimated_internship_months > 0 or bool(resume.sections.get("experience"))
        if has_project_or_intern:
            eligibility.append(
                EligibilityItem(
                    criterion="Entry-Level / Fresher Readiness",
                    status="met",
                    required="Fresher / entry-level (projects or internships welcomed)",
                    candidate_evidence=f"{resume.project_count} project(s), {resume.estimated_internship_months} mo internship detected",
                    explanation="No full-time penalty applied because this role is fresher-friendly.",
                )
            )
        else:
            loss = 22.0
            score -= loss
            deductions.append(
                Deduction(
                    category="experience_eligibility",
                    points_lost=loss,
                    reason="Fresher-friendly role still expects hands-on academic/personal projects or internships, none clearly detected.",
                )
            )
            eligibility.append(
                EligibilityItem(
                    criterion="Entry-Level / Fresher Readiness",
                    status="not_met",
                    required="Projects, coursework, or internships",
                    candidate_evidence="No structured projects or internship entries found",
                    explanation="Add substantive academic or personal projects with technical details.",
                )
            )
    else:
        eligibility.append(
            EligibilityItem(
                criterion="Work Experience Duration",
                status="not_stated",
                required="Not explicitly stated in JD",
                candidate_evidence=f"~{resume.estimated_experience_years:.1f} years full-time, {resume.project_count} project(s)",
                explanation="JD did not state a minimum year count; evaluating depth of projects/experience instead.",
            )
        )
        if profile in {"student", "fresher"} and resume.project_count == 0 and resume.estimated_internship_months == 0:
            loss = 20.0
            score -= loss
            deductions.append(
                Deduction(
                    category="experience_eligibility",
                    points_lost=loss,
                    reason="Limited hands-on project or internship evidence found for a fresher/student profile.",
                )
            )
        elif profile == "experienced" and resume.estimated_experience_years < 1.0:
            loss = 18.0
            score -= loss
            deductions.append(
                Deduction(
                    category="experience_eligibility",
                    points_lost=loss,
                    reason="Experienced mode selected, but fewer than 1 year of dated work history was parsed.",
                )
            )

    # 2. Profile-specific technical depth & outcomes check.
    if profile in {"student", "fresher"}:
        if resume.project_count == 0:
            loss = 15.0
            score -= loss
            deductions.append(
                Deduction(
                    category="experience_eligibility",
                    points_lost=loss,
                    reason="No Projects section entries found (important evidence for freshers/students).",
                )
            )
    else:
        if not resume.has_quantified_outcomes:
            loss = 12.0
            score -= loss
            deductions.append(
                Deduction(
                    category="experience_eligibility",
                    points_lost=loss,
                    reason="No measurable business or engineering outcomes detected (e.g., latency, coverage, users, scale).",
                )
            )

    # 3. Education requirements.
    edu_text = resume.sections.get("education", "").lower()
    if jd.education_requirements:
        has_degree = any(
            tok in edu_text
            for tok in ("b.tech", "b.e", "b.sc", "bachelor", "bca", "m.tech", "m.sc", "mca", "master", "phd", "degree", "computer science", "information technology", "engineering")
        )
        if has_degree:
            eligibility.append(
                EligibilityItem(
                    criterion="Education Requirement",
                    status="met",
                    required="; ".join(jd.education_requirements),
                    candidate_evidence=edu_text.splitlines()[0][:90] if edu_text else "Present",
                    explanation="Degree keyword signal detected in Education section.",
                )
            )
        elif edu_text:
            loss = 8.0
            score -= loss
            deductions.append(
                Deduction(
                    category="experience_eligibility",
                    points_lost=loss,
                    reason="Education section found, but JD degree match could not be confirmed automatically.",
                )
            )
            eligibility.append(
                EligibilityItem(
                    criterion="Education Requirement",
                    status="needs_verification",
                    required="; ".join(jd.education_requirements),
                    candidate_evidence=edu_text.splitlines()[0][:90],
                    explanation="Verify that your degree title is written clearly in standard form.",
                )
            )
        else:
            loss = 16.0
            score -= loss
            deductions.append(
                Deduction(
                    category="experience_eligibility",
                    points_lost=loss,
                    reason=f"JD mentions education ({'; '.join(jd.education_requirements)}) but no Education section was detected.",
                )
            )
            eligibility.append(
                EligibilityItem(
                    criterion="Education Requirement",
                    status="not_met",
                    required="; ".join(jd.education_requirements),
                    candidate_evidence="No Education section detected",
                    explanation="Add your academic qualification or relevant equivalent background.",
                )
            )
    else:
        eligibility.append(
            EligibilityItem(
                criterion="Education Requirement",
                status="not_stated",
                required="Not explicitly stated in JD",
                candidate_evidence="Present" if edu_text else "No Education section detected",
                explanation="JD does not list a mandatory degree requirement.",
            )
        )

    # 4. Work authorization & certifications (never invent compliance!).
    if jd.work_authorization:
        eligibility.append(
            EligibilityItem(
                criterion="Work Authorization",
                status="needs_verification",
                required=jd.work_authorization,
                candidate_evidence="Not verifiable from resume alone",
                explanation="Confirm manually that you satisfy the work authorization or sponsorship condition.",
            )
        )
    if jd.certifications_mentioned:
        cert_text = (resume.sections.get("certifications", "") + " " + resume.raw_text).lower()
        found_any = any(c.lower().split()[0] in cert_text and "certif" in cert_text for c in jd.certifications_mentioned)
        eligibility.append(
            EligibilityItem(
                criterion="Certifications Mentioned in JD",
                status="met" if found_any else "needs_verification",
                required=", ".join(jd.certifications_mentioned[:3]),
                candidate_evidence="Certification section present" if resume.sections.get("certifications") else "Not clearly matched",
                explanation="Verify whether listed JD certifications are mandatory or optional.",
            )
        )

    explanation = (
        f"Evaluated using '{profile}' profile mode against JD requirements "
        f"(detected ~{resume.estimated_experience_years:.1f} yrs full-time, {resume.estimated_internship_months} mo internship, {resume.project_count} project(s))."
    )
    return _clamp(score), True, None, explanation, deductions, eligibility


def _score_formatting(resume: ParsedResume) -> tuple[float, list[Deduction], str]:
    score = 100.0
    deductions: list[Deduction] = []
    penalty_map = {
        ("confirmed_problem", "high"): 28.0,
        ("confirmed_problem", "medium"): 14.0,
        ("confirmed_problem", "low"): 8.0,
        ("potential_risk", "high"): 16.0,
        ("potential_risk", "medium"): 8.0,
        ("potential_risk", "low"): 4.0,
        ("info", "low"): 1.0,
    }
    for issue in resume.formatting_issues:
        loss = penalty_map.get((issue.severity, issue.impact), 3.0)
        score -= loss
        deductions.append(
            Deduction(
                category="formatting_readability",
                points_lost=loss,
                reason=f"[{issue.severity.replace('_', ' ')}] {issue.title}",
                evidence=issue.evidence,
            )
        )
    if not resume.formatting_issues:
        explanation = "Clean structure with readable text, contact info, and no detected ATS parsing risks."
    else:
        confirmed = sum(1 for i in resume.formatting_issues if i.severity == "confirmed_problem")
        risks = sum(1 for i in resume.formatting_issues if i.severity == "potential_risk")
        explanation = f"Detected {confirmed} confirmed parsing problem(s) and {risks} potential formatting risk(s)."
    return _clamp(score), deductions, explanation


def _score_completeness(resume: ParsedResume, profile: str) -> tuple[float, list[Deduction], str]:
    checks: list[tuple[str, bool, float, str]] = [
        ("summary", "summary" in resume.sections, 15.0, "Missing a concise Professional Summary."),
        ("skills", "skills" in resume.sections, 20.0, "Missing a dedicated Technical Skills section."),
        ("education", "education" in resume.sections, 15.0, "Missing an Education section."),
        ("contact_email", bool(resume.contact.get("has_email")), 15.0, "Missing plain-text email contact."),
        ("links", len(resume.links) >= 1, 10.0, "No GitHub, LinkedIn, or portfolio link detected."),
    ]
    if profile in {"student", "fresher"}:
        checks.append(("projects", resume.project_count >= 1, 20.0, "Missing Projects section for fresher/student profile."))
        checks.append(("cert_or_intern", "certifications" in resume.sections or "internships" in resume.sections or "experience" in resume.sections or "achievements" in resume.sections, 5.0, "No internships, certifications, or achievements listed."))
    else:
        checks.append(("experience", "experience" in resume.sections, 20.0, "Missing Work Experience section."))
        checks.append(("outcomes", resume.has_quantified_outcomes, 5.0, "No measurable outcomes detected in descriptions."))

    score = 0.0
    deductions: list[Deduction] = []
    missing_labels: list[str] = []
    for key, passed, pts, msg in checks:
        if passed:
            score += pts
        else:
            missing_labels.append(key)
            deductions.append(Deduction(category="completeness", points_lost=pts, reason=msg))

    explanation = (
        "All core resume sections expected for this profile are present."
        if not missing_labels
        else f"Missing or incomplete section elements: {', '.join(missing_labels)}."
    )
    return _clamp(score), deductions, explanation


def compute_scores(
    *,
    resume: ParsedResume,
    jd: ParsedJobDescription,
    resume_skills: dict[str, ExtractedSkill],
    mandatory_skills: dict[str, ExtractedSkill],
    preferred_skills: dict[str, ExtractedSkill],
    semantic: SemanticResult,
    taxonomy: SkillTaxonomy,
    profile_mode: str = "auto",
    config: ScoringConfig | None = None,
) -> ScoringResult:
    """Run the deterministic 6-category scoring algorithm with weight normalization."""
    cfg = config or ScoringConfig()
    profile = resume.detected_profile if profile_mode == "auto" else profile_mode
    if profile not in {"student", "fresher", "experienced", "career_switcher"}:
        profile = resume.detected_profile

    stuffing_flags = _detect_keyword_stuffing(resume, resume_skills, cfg.stuffing_repeat_threshold)
    unavailable_evidence: list[str] = []

    sk_score, sk_eval, sk_unavail, sk_expl, sk_ded, skill_gaps, m_cov, p_cov = _score_skills(
        resume_skills, mandatory_skills, preferred_skills, taxonomy, cfg
    )
    if sk_unavail:
        unavailable_evidence.append(sk_unavail)

    kw_score, kw_eval, kw_unavail, kw_expl, kw_ded = _score_keywords(semantic, stuffing_flags)
    if kw_unavail:
        unavailable_evidence.append(kw_unavail)

    exp_score, exp_eval, exp_unavail, exp_expl, exp_ded, eligibility = _score_experience_and_eligibility(
        resume, jd, profile
    )
    if exp_unavail:
        unavailable_evidence.append(exp_unavail)

    sem_score = _clamp(semantic.similarity_score * 100.0)
    sem_ded: list[Deduction] = []
    if sem_score < 70.0:
        sem_ded.append(
            Deduction(
                category="semantic_relevance",
                points_lost=round(100.0 - sem_score, 1),
                reason=f"Contextual wording alignment measured {sem_score:.1f}/100 ({semantic.method_used}).",
                evidence=(
                    f"TF-IDF cosine={semantic.tfidf_cosine:.2f}"
                    + (f", MiniLM cosine={semantic.embedding_cosine:.2f}" if semantic.embedding_cosine is not None else "")
                ),
            )
        )
    sem_expl = (
        f"Semantic similarity measured via {semantic.method_used} "
        f"(TF-IDF cosine: {semantic.tfidf_cosine:.2f}"
        + (f", MiniLM cosine: {semantic.embedding_cosine:.2f})." if semantic.embedding_cosine is not None else ").")
    )

    fmt_score, fmt_ded, fmt_expl = _score_formatting(resume)
    comp_score, comp_ded, comp_expl = _score_completeness(resume, profile)

    raw_categories = [
        ("skill_matching", sk_score, sk_eval, sk_unavail, sk_expl, sk_ded),
        ("keyword_relevance", kw_score, kw_eval, kw_unavail, kw_expl, kw_ded),
        ("experience_eligibility", exp_score, exp_eval, exp_unavail, exp_expl, exp_ded),
        ("semantic_relevance", sem_score, True, None, sem_expl, sem_ded),
        ("formatting_readability", fmt_score, True, None, fmt_expl, fmt_ded),
        ("completeness", comp_score, True, None, comp_expl, comp_ded),
    ]

    active_keys = {key for key, _, evaluated, _, _, _ in raw_categories if evaluated}
    eff_weights = cfg.normalized_weights(active_keys)

    categories: list[CategoryScore] = []
    overall = 0.0
    for key, val, evaluated, unavail, expl, deds in raw_categories:
        cfg_w = float(cfg.weights.get(key, 0.0))
        eff_w = float(eff_weights.get(key, 0.0)) if evaluated else 0.0
        contrib = (val * eff_w) / 100.0 if evaluated else 0.0
        overall += contrib
        categories.append(
            CategoryScore(
                key=key,
                label=CATEGORY_METADATA[key]["label"],
                score=val,
                configured_weight=round(cfg_w, 2),
                effective_weight=round(eff_w, 2),
                weighted_contribution=round(contrib, 2),
                evaluated=evaluated,
                unavailable_reason=unavail,
                explanation=expl,
                deductions=deds,
            )
        )

    final_score = _clamp(overall)
    classification, class_desc = classify_score(final_score)

    if jd.work_authorization is None:
        unavailable_evidence.append("Work authorization requirements were not stated in the job description.")
    if semantic.fallback_reason:
        unavailable_evidence.append(semantic.fallback_reason)

    return ScoringResult(
        algorithm_version=cfg.version,
        overall_score=final_score,
        classification=classification,
        classification_description=class_desc,
        categories=categories,
        skill_gaps=skill_gaps,
        eligibility=eligibility,
        keyword_stuffing_flags=stuffing_flags,
        unavailable_evidence=unavailable_evidence,
        profile_used=profile,
        mandatory_coverage_pct=m_cov,
        preferred_coverage_pct=p_cov,
    )
