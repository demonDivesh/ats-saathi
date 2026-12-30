"""Tests for comparison service, PDF/JSON report exports, and fallback behavior."""

from app.reports.json_exporter import generate_json_report
from app.reports.pdf_generator import generate_pdf_report
from app.services.analysis_service import run_analysis_pipeline
from app.services.compare_service import compare_resumes


def test_compare_original_vs_improved(sample_texts: dict[str, str]) -> None:
    cmp = compare_resumes(
        original_resume_text=sample_texts["resume_fresher"],
        improved_resume_text=sample_texts["resume_improved"],
        jd_text=sample_texts["jd_backend"],
    )
    assert cmp["improved_score"] > cmp["original_score"]
    assert cmp["score_difference"] == round(cmp["improved_score"] - cmp["original_score"], 1)
    assert len(cmp["category_changes"]) == 6
    assert "wording_vs_skill_note" in cmp


def test_pdf_and_json_report_export(sample_texts: dict[str, str]) -> None:
    analysis = run_analysis_pipeline(
        resume_text=sample_texts["resume_fresher"],
        jd_text=sample_texts["jd_backend"],
        feedback_mode="no_sugarcoat",
        use_semantic_model=False,
    )
    pdf = generate_pdf_report(analysis)
    assert pdf.startswith(b"%PDF-")
    assert len(pdf) > 1500

    json_bytes = generate_json_report(analysis)
    assert b"overall_score" in json_bytes
    assert b"ATS Saathi" in json_bytes


def test_model_unavailability_falls_back_to_level_1(sample_texts: dict[str, str]) -> None:
    analysis = run_analysis_pipeline(
        resume_text=sample_texts["resume_fresher"],
        jd_text=sample_texts["jd_backend"],
        use_semantic_model=True,
        use_ollama=True,  # disabled by default
    )
    assert analysis["capabilities_used"]["semantic_method"] in {"tfidf_only", "tfidf+minilm"}
    assert analysis["capabilities_used"]["ollama_used"] is False
    assert 0.0 <= analysis["overall_score"] <= 100.0
