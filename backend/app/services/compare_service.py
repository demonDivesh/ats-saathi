"""Compare original vs improved resume against the exact same JD and ScoringConfig."""

from typing import Any

from app.services.analysis_service import run_analysis_pipeline


def compare_resumes(
    *,
    original_resume_text: str,
    improved_resume_text: str,
    jd_text: str,
    job_title: str | None = None,
    company_name: str | None = None,
    profile_mode: str = "auto",
    feedback_mode: str = "standard",
    feedback_language: str = "en",
    custom_weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Run identical analysis configuration on both versions and compute structured deltas."""
    original = run_analysis_pipeline(
        resume_text=original_resume_text,
        jd_text=jd_text,
        job_title=job_title,
        company_name=company_name,
        profile_mode=profile_mode,
        feedback_mode=feedback_mode,
        feedback_language=feedback_language,
        custom_weights=custom_weights,
        use_semantic_model=True,
        use_ollama=False,
    )
    improved = run_analysis_pipeline(
        resume_text=improved_resume_text,
        jd_text=jd_text,
        job_title=job_title,
        company_name=company_name,
        profile_mode=profile_mode,
        feedback_mode=feedback_mode,
        feedback_language=feedback_language,
        custom_weights=custom_weights,
        use_semantic_model=True,
        use_ollama=False,
    )

    orig_cats = {c["key"]: c for c in original["categories"]}
    imp_cats = {c["key"]: c for c in improved["categories"]}
    category_changes = []
    for key, imp_c in imp_cats.items():
        orig_c = orig_cats.get(key, {})
        o_score = float(orig_c.get("score", 0.0))
        i_score = float(imp_c.get("score", 0.0))
        category_changes.append(
            {
                "key": key,
                "label": imp_c["label"],
                "original_score": o_score,
                "improved_score": i_score,
                "delta": round(i_score - o_score, 1),
            }
        )

    def skill_names(analysis: dict[str, Any], buckets: tuple[str, ...]) -> set[str]:
        out: set[str] = set()
        for b in buckets:
            for item in analysis["skill_gaps"].get(b, []):
                out.add(item["name"])
        return out

    orig_matched = skill_names(original, ("matched_mandatory", "matched_preferred"))
    imp_matched = skill_names(improved, ("matched_mandatory", "matched_preferred"))
    newly_matched = sorted(imp_matched - orig_matched)

    orig_weak = skill_names(original, ("weak_evidence",))
    imp_weak = skill_names(improved, ("weak_evidence",))
    newly_evidenced = sorted((orig_weak & imp_matched) - imp_weak)

    orig_fmt = {i["title"] for i in original["formatting_issues"]}
    imp_fmt = {i["title"] for i in improved["formatting_issues"]}
    resolved_fmt = sorted(orig_fmt - imp_fmt)
    remaining_fmt = sorted(imp_fmt)

    remaining_missing_mand = sorted(skill_names(improved, ("missing_mandatory",)))
    remaining_missing_pref = sorted(skill_names(improved, ("missing_preferred",)))

    diff = round(float(improved["overall_score"]) - float(original["overall_score"]), 1)

    if newly_matched:
        note = (
            f"The improved resume includes {len(newly_matched)} newly detected JD skill(s) "
            f"({', '.join(newly_matched[:6])}). Verify that every added skill reflects genuine "
            "experience or hands-on work rather than wording changes alone."
        )
    elif newly_evidenced:
        note = (
            f"Improvements came primarily from stronger evidence and clearer wording ({', '.join(newly_evidenced[:5])} "
            "moved from listed-only to demonstrated context)."
        )
    else:
        note = (
            "Score changes reflect phrasing, keyword clarity, completeness, or formatting adjustments rather than newly added JD skills."
        )

    return {
        "algorithm_version": improved["algorithm_version"],
        "job_title": improved["job_title"],
        "original_score": original["overall_score"],
        "improved_score": improved["overall_score"],
        "score_difference": diff,
        "original_classification": original["classification"],
        "improved_classification": improved["classification"],
        "category_changes": category_changes,
        "newly_matched_skills": newly_matched,
        "newly_evidenced_skills": newly_evidenced,
        "remaining_missing_mandatory": remaining_missing_mand,
        "remaining_missing_preferred": remaining_missing_pref,
        "resolved_formatting_issues": resolved_fmt,
        "remaining_formatting_issues": remaining_fmt,
        "wording_vs_skill_note": note,
        "original_analysis": original,
        "improved_analysis": improved,
    }
