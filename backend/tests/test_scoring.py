"""Tests for deterministic, bounded, anti-stuffing, profile-aware ATS scoring."""

from app.services.analysis_service import run_analysis_pipeline


def test_deterministic_identical_inputs(sample_texts: dict[str, str]) -> None:
    a1 = run_analysis_pipeline(
        resume_text=sample_texts["resume_fresher"],
        jd_text=sample_texts["jd_backend"],
        use_semantic_model=False,
    )
    a2 = run_analysis_pipeline(
        resume_text=sample_texts["resume_fresher"],
        jd_text=sample_texts["jd_backend"],
        use_semantic_model=False,
    )
    assert a1["overall_score"] == a2["overall_score"]
    assert a1["categories"] == a2["categories"]
    assert a1["classification"] == a2["classification"]


def test_score_boundaries_and_ordering(sample_texts: dict[str, str]) -> None:
    strong = run_analysis_pipeline(
        resume_text=sample_texts["resume_experienced"],
        jd_text=sample_texts["jd_fullstack"],
        use_semantic_model=False,
    )
    weak = run_analysis_pipeline(
        resume_text=sample_texts["resume_weak"],
        jd_text=sample_texts["jd_backend"],
        use_semantic_model=False,
    )
    assert 0.0 <= strong["overall_score"] <= 100.0
    assert 0.0 <= weak["overall_score"] <= 100.0
    assert strong["overall_score"] > weak["overall_score"]
    for cat in strong["categories"]:
        assert 0.0 <= cat["score"] <= 100.0
    assert round(sum(c["effective_weight"] for c in strong["categories"] if c["evaluated"]), 1) == 100.0


def test_feedback_mode_never_changes_score(sample_texts: dict[str, str]) -> None:
    std = run_analysis_pipeline(
        resume_text=sample_texts["resume_fresher"],
        jd_text=sample_texts["jd_backend"],
        feedback_mode="standard",
        use_semantic_model=False,
    )
    ns = run_analysis_pipeline(
        resume_text=sample_texts["resume_fresher"],
        jd_text=sample_texts["jd_backend"],
        feedback_mode="no_sugarcoat",
        use_semantic_model=False,
    )
    hi = run_analysis_pipeline(
        resume_text=sample_texts["resume_fresher"],
        jd_text=sample_texts["jd_backend"],
        feedback_mode="no_sugarcoat",
        feedback_language="hi",
        use_semantic_model=False,
    )
    hg = run_analysis_pipeline(
        resume_text=sample_texts["resume_fresher"],
        jd_text=sample_texts["jd_backend"],
        feedback_mode="no_sugarcoat",
        feedback_language="hinglish",
        use_semantic_model=False,
    )
    assert std["overall_score"] == ns["overall_score"] == hi["overall_score"] == hg["overall_score"]
    assert std["feedback"]["narrative"] != ns["feedback"]["narrative"]
    assert hi["feedback"]["language"] == "hi"
    assert hg["feedback"]["language"] == "hinglish"


def test_keyword_stuffing_does_not_inflate_score(sample_texts: dict[str, str]) -> None:
    normal = run_analysis_pipeline(
        resume_text=sample_texts["resume_fresher"],
        jd_text=sample_texts["jd_backend"],
        use_semantic_model=False,
    )
    stuffed_resume = sample_texts["resume_fresher"] + "\n" + ("Python FastAPI PostgreSQL Docker Pytest " * 18)
    stuffed = run_analysis_pipeline(
        resume_text=stuffed_resume,
        jd_text=sample_texts["jd_backend"],
        use_semantic_model=False,
    )
    assert len(stuffed["keyword_stuffing_flags"]) >= 1
    assert stuffed["overall_score"] <= normal["overall_score"] + 1.0


def test_fresher_mode_no_experience_penalty_on_fresher_jd(sample_texts: dict[str, str]) -> None:
    res = run_analysis_pipeline(
        resume_text=sample_texts["resume_fresher"],
        jd_text=sample_texts["jd_fresher"],
        profile_mode="fresher",
        use_semantic_model=False,
    )
    exp_elig = [e for e in res["eligibility"] if "Fresher" in e["criterion"] or "Entry-Level" in e["criterion"]]
    assert exp_elig and exp_elig[0]["status"] == "met"


def test_explicit_experience_gap_flagged_for_fresher(sample_texts: dict[str, str]) -> None:
    res = run_analysis_pipeline(
        resume_text=sample_texts["resume_fresher"],
        jd_text=sample_texts["jd_backend"],
        profile_mode="fresher",
        use_semantic_model=False,
    )
    exp_elig = [e for e in res["eligibility"] if e["criterion"] == "Work Experience Duration"]
    assert exp_elig and exp_elig[0]["status"] == "not_met"


def test_weight_normalization_when_jd_has_no_skills() -> None:
    res = run_analysis_pipeline(
        resume_text="Aarav Verma\naarav@example.com\nSUMMARY\nGeneralist coordinator with reporting experience.\nEDUCATION\nB.A. 2024",
        jd_text="We are looking for a thoughtful teammate to organize schedules, coordinate meetings, and prepare weekly notes for internal planning.",
        use_semantic_model=False,
    )
    sk_cat = next(c for c in res["categories"] if c["key"] == "skill_matching")
    assert sk_cat["evaluated"] is False
    assert sk_cat["effective_weight"] == 0.0
    assert round(sum(c["effective_weight"] for c in res["categories"] if c["evaluated"]), 1) == 100.0
    assert len(res["unavailable_evidence"]) >= 1
