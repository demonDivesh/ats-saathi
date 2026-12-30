"""Core analysis pipeline orchestrator with bounded LRU caching and zero PII persistence."""

import hashlib
import json
import threading
import uuid
from collections import OrderedDict
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any

from app.core.config import get_settings
from app.core.version import SCORING_ALGORITHM_VERSION, TAXONOMY_VERSION
from app.nlp.semantic import semantic_engine
from app.nlp.skill_extractor import extract_jd_skills, extract_skills_from_sections
from app.nlp.taxonomy import get_taxonomy
from app.parsers.job_parser import parse_job_description
from app.parsers.resume_parser import FormattingIssue, ParsedResume, parse_resume
from app.parsers.text_extractor import ExtractedDocument, extract_from_raw_text
from app.recommendations.engine import generate_feedback
from app.scoring.config import validate_custom_weights
from app.scoring.engine import compute_scores

_cache_lock = threading.Lock()
_analysis_cache: OrderedDict[str, dict[str, Any]] = OrderedDict()


def _cache_key(payload: dict[str, Any]) -> str:
    serialized = json.dumps(payload, sort_keys=True, ensure_ascii=True, default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _merge_resume_meta(resume: ParsedResume, resume_meta: dict[str, Any] | None) -> ParsedResume:
    """Carry over file-level PDF/DOCX layout signals when user analyzes previously parsed text."""
    if not resume_meta:
        return resume
    existing_codes = {i.code for i in resume.formatting_issues}
    for key in ("table_count", "image_count", "likely_multi_column", "likely_scanned", "ocr_used"):
        if key in resume_meta:
            resume.formatting_metrics[key] = resume_meta[key]
    if resume_meta.get("page_count"):
        try:
            resume.page_count = int(resume_meta["page_count"])
        except (TypeError, ValueError):
            pass
    if resume_meta.get("parser_used"):
        resume.parser_used = str(resume_meta["parser_used"])
    for raw_issue in resume_meta.get("formatting_issues", []) or []:
        if isinstance(raw_issue, dict) and raw_issue.get("code") not in existing_codes:
            try:
                resume.formatting_issues.append(
                    FormattingIssue(
                        code=str(raw_issue["code"]),
                        title=str(raw_issue.get("title", "Formatting risk")),
                        severity=str(raw_issue.get("severity", "potential_risk")),
                        impact=str(raw_issue.get("impact", "low")),
                        explanation=str(raw_issue.get("explanation", "")),
                        recommendation=str(raw_issue.get("recommendation", "")),
                        evidence=raw_issue.get("evidence"),
                    )
                )
                existing_codes.add(str(raw_issue["code"]))
            except Exception:
                continue
    return resume


def run_analysis_pipeline(
    *,
    resume_text: str,
    jd_text: str,
    job_title: str | None = None,
    company_name: str | None = None,
    profile_mode: str = "auto",
    feedback_mode: str = "standard",
    feedback_language: str = "en",
    custom_weights: dict[str, float] | None = None,
    use_semantic_model: bool = True,
    use_ollama: bool = False,
    resume_doc: ExtractedDocument | None = None,
    resume_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute the full deterministic analysis pipeline (safe to run inside a worker thread)."""
    settings = get_settings()
    r_doc = resume_doc or extract_from_raw_text(resume_text, max_chars=settings.max_text_length_chars)
    j_doc = extract_from_raw_text(jd_text, max_chars=settings.max_text_length_chars)

    key = _cache_key(
        {
            "r": r_doc.text,
            "j": j_doc.text,
            "jt": job_title or "",
            "co": company_name or "",
            "pm": profile_mode,
            "fm": feedback_mode,
            "fl": feedback_language,
            "cw": custom_weights or {},
            "sem": use_semantic_model,
            "oll": use_ollama,
            "rm": resume_meta or {},
            "v": SCORING_ALGORITHM_VERSION,
        }
    )

    if not use_ollama:
        with _cache_lock:
            cached = _analysis_cache.get(key)
            if cached is not None:
                _analysis_cache.move_to_end(key)
                # Return a fresh analysis_id and timestamp while keeping deterministic content identical.
                cloned = dict(cached)
                cloned["analysis_id"] = str(uuid.uuid4())
                cloned["analyzed_at"] = datetime.now(UTC).isoformat()
                return cloned

    parsed_resume = parse_resume(r_doc)
    if resume_doc is None and resume_meta:
        parsed_resume = _merge_resume_meta(parsed_resume, resume_meta)

    parsed_jd = parse_job_description(
        j_doc,
        job_title_override=job_title,
        company_name_override=company_name,
    )

    taxonomy = get_taxonomy()
    resume_skills = extract_skills_from_sections(parsed_resume.sections, parsed_resume.raw_text, taxonomy)
    mandatory_skills, preferred_skills, general_skills = extract_jd_skills(
        parsed_jd.mandatory_text, parsed_jd.preferred_text, parsed_jd.raw_text, taxonomy
    )

    sem_result = semantic_engine.compute(
        parsed_resume.raw_text,
        parsed_jd.raw_text,
        attempt_level2=bool(use_semantic_model and settings.enable_semantic_model),
    )

    scoring_cfg = validate_custom_weights(custom_weights)
    scoring = compute_scores(
        resume=parsed_resume,
        jd=parsed_jd,
        resume_skills=resume_skills,
        mandatory_skills=mandatory_skills,
        preferred_skills=preferred_skills,
        semantic=sem_result,
        taxonomy=taxonomy,
        profile_mode=profile_mode,
        config=scoring_cfg,
    )

    feedback = generate_feedback(
        resume=parsed_resume,
        jd=parsed_jd,
        scoring=scoring,
        mode=feedback_mode,
        language=feedback_language,
        use_ollama=bool(use_ollama and settings.ollama_enabled),
    )

    result: dict[str, Any] = {
        "analysis_id": str(uuid.uuid4()),
        "analyzed_at": datetime.now(UTC).isoformat(),
        "algorithm_version": scoring.algorithm_version,
        "taxonomy_version": getattr(taxonomy, "version", TAXONOMY_VERSION),
        "job_title": parsed_jd.job_title or "Target Role",
        "company_name": parsed_jd.company_name,
        "overall_score": scoring.overall_score,
        "classification": scoring.classification,
        "classification_description": scoring.classification_description,
        "profile_detected": parsed_resume.detected_profile,
        "profile_used": scoring.profile_used,
        "profile_confidence_note": parsed_resume.profile_confidence_note,
        "mandatory_coverage_pct": scoring.mandatory_coverage_pct,
        "preferred_coverage_pct": scoring.preferred_coverage_pct,
        "categories": [asdict(cat) for cat in scoring.categories],
        "skill_gaps": {
            bucket: [asdict(item) for item in items]
            for bucket, items in scoring.skill_gaps.items()
        },
        "keyword_analysis": {
            "matched_keywords": sem_result.matched_keywords,
            "missing_keywords": sem_result.missing_keywords,
            "coverage_pct": round(sem_result.keyword_coverage_ratio * 100.0, 1),
            "general_jd_skills": [s.name for s in general_skills.values()],
        },
        "eligibility": [asdict(item) for item in scoring.eligibility],
        "formatting_issues": [asdict(item) for item in parsed_resume.formatting_issues],
        "formatting_metrics": parsed_resume.formatting_metrics,
        "keyword_stuffing_flags": scoring.keyword_stuffing_flags,
        "unavailable_evidence": list(dict.fromkeys(scoring.unavailable_evidence)),
        "capabilities_used": {
            "active_level": 3 if feedback.ollama_enhanced else (2 if sem_result.method_used == "tfidf+minilm" else 1),
            "semantic_method": sem_result.method_used,
            "tfidf_cosine": sem_result.tfidf_cosine,
            "embedding_cosine": sem_result.embedding_cosine,
            "spacy_used": sem_result.spacy_used,
            "ollama_used": feedback.ollama_enhanced,
            "fallback_reason": sem_result.fallback_reason,
            "parser_used": parsed_resume.parser_used,
        },
        "resume_summary": {
            "word_count": parsed_resume.word_count,
            "page_count": parsed_resume.page_count,
            "sections_found": sorted(parsed_resume.sections.keys()),
            "estimated_experience_years": parsed_resume.estimated_experience_years,
            "estimated_internship_months": parsed_resume.estimated_internship_months,
            "project_count": parsed_resume.project_count,
            "has_quantified_outcomes": parsed_resume.has_quantified_outcomes,
            "quantified_metric_count": parsed_resume.quantified_metric_count,
            "links_count": len(parsed_resume.links),
            "has_email": bool(parsed_resume.contact.get("has_email")),
            "total_skills_detected": len(resume_skills),
        },
        "jd_summary": {
            "word_count": parsed_jd.word_count,
            "location": parsed_jd.location,
            "work_authorization": parsed_jd.work_authorization,
            "min_experience_years": parsed_jd.min_experience_years,
            "max_experience_years": parsed_jd.max_experience_years,
            "is_fresher_friendly": parsed_jd.is_fresher_friendly,
            "education_requirements": parsed_jd.education_requirements,
            "certifications_mentioned": parsed_jd.certifications_mentioned,
            "mandatory_skills_count": len(mandatory_skills),
            "preferred_skills_count": len(preferred_skills),
        },
        "feedback": asdict(feedback),
    }

    if not use_ollama and settings.analysis_cache_size > 0:
        with _cache_lock:
            _analysis_cache[key] = result
            _analysis_cache.move_to_end(key)
            while len(_analysis_cache) > settings.analysis_cache_size:
                _analysis_cache.popitem(last=False)

    return result
