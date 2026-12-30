"""Resume analysis, comparison, scoring methodology, skill search, and report export routes."""

from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool

from app.api.deps import enforce_analysis_rate_limit, enforce_rate_limit
from app.core.version import SCORING_ALGORITHM_VERSION, TAXONOMY_VERSION
from app.nlp.taxonomy import get_taxonomy
from app.reports.json_exporter import generate_json_report
from app.reports.pdf_generator import generate_pdf_report
from app.schemas.api import (
    AnalysisRequest,
    AnalysisResponse,
    CompareRequest,
    CompareResponse,
    ReportExportRequest,
)
from app.scoring.config import CATEGORY_METADATA, CLASSIFICATION_BANDS, DEFAULT_WEIGHTS
from app.services.analysis_service import run_analysis_pipeline
from app.services.compare_service import compare_resumes

router = APIRouter(prefix="/api/v1", tags=["Analysis"])


@router.post(
    "/analysis",
    response_model=AnalysisResponse,
    dependencies=[Depends(enforce_analysis_rate_limit)],
    summary="Analyze resume against a job description",
)
async def analyze_endpoint(payload: AnalysisRequest) -> dict[str, Any]:
    return await run_in_threadpool(
        run_analysis_pipeline,
        resume_text=payload.resume_text,
        jd_text=payload.jd_text,
        job_title=payload.job_title,
        company_name=payload.company_name,
        profile_mode=payload.profile_mode,
        feedback_mode=payload.feedback_mode,
        feedback_language=payload.feedback_language,
        custom_weights=payload.custom_weights,
        use_semantic_model=payload.use_semantic_model,
        use_ollama=payload.use_ollama,
        resume_meta=payload.resume_meta,
    )


@router.post(
    "/analysis/compare",
    response_model=CompareResponse,
    dependencies=[Depends(enforce_analysis_rate_limit)],
    summary="Compare original vs improved resume using identical JD and weights",
)
async def compare_endpoint(payload: CompareRequest) -> dict[str, Any]:
    return await run_in_threadpool(
        compare_resumes,
        original_resume_text=payload.original_resume_text,
        improved_resume_text=payload.improved_resume_text,
        jd_text=payload.jd_text,
        job_title=payload.job_title,
        company_name=payload.company_name,
        profile_mode=payload.profile_mode,
        feedback_mode=payload.feedback_mode,
        feedback_language=payload.feedback_language,
        custom_weights=payload.custom_weights,
    )


@router.post(
    "/reports/export",
    dependencies=[Depends(enforce_analysis_rate_limit)],
    summary="Export analysis report as downloadable PDF or JSON",
)
async def export_report_endpoint(payload: ReportExportRequest) -> Response:
    if payload.format == "json":
        content = await run_in_threadpool(generate_json_report, payload.analysis)
        return Response(
            content=content,
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="ats-saathi-report.json"'},
        )
    pdf_bytes = await run_in_threadpool(generate_pdf_report, payload.analysis)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="ats-saathi-report.pdf"'},
    )


@router.get(
    "/scoring/methodology",
    dependencies=[Depends(enforce_rate_limit)],
    summary="Transparent scoring methodology, weights, and classification bands",
)
def scoring_methodology() -> dict[str, Any]:
    taxonomy = get_taxonomy()
    return {
        "algorithm_version": SCORING_ALGORITHM_VERSION,
        "taxonomy_version": TAXONOMY_VERSION,
        "disclaimer": (
            "These weights are application-defined starting weights designed for transparent, "
            "reproducible comparisons. They are NOT universal ATS industry standards, NOT official "
            "employer ATS scores, and do NOT guarantee shortlisting."
        ),
        "categories": [
            {
                "key": key,
                "label": CATEGORY_METADATA[key]["label"],
                "default_weight_pct": weight,
                "rationale": CATEGORY_METADATA[key]["rationale"],
            }
            for key, weight in DEFAULT_WEIGHTS.items()
        ],
        "classification_bands": [
            {"min": lo, "max": hi, "label": label, "description": desc}
            for lo, hi, label, desc in CLASSIFICATION_BANDS
        ],
        "principles": [
            "Identical inputs and configuration always produce identical scores.",
            "Every deduction includes an explicit explanation and supporting evidence.",
            "Mandatory requirements carry 75% weight inside Skill Matching; preferred carry 25%.",
            "Demonstrated skills in projects/experience receive full credit; listed-only skills receive partial credit (72%).",
            "Repeated skills are deduplicated to prevent keyword stuffing from inflating scores.",
            "Distinct technologies (e.g., Java vs JavaScript, React vs React Native) are never treated as synonyms.",
            "Weights automatically normalize across evaluable categories when evidence is unavailable.",
            "Switching between Standard and No Sugarcoat Mode changes feedback tone, never the underlying score.",
        ],
        "distinct_technology_guardrails": sorted([sorted(list(p)) for p in taxonomy.distinct_pairs])[:20],
        "total_taxonomy_skills": len(taxonomy.skills),
    }


@router.get(
    "/skills/search",
    dependencies=[Depends(enforce_rate_limit)],
    summary="Search the curated ATS Saathi skill taxonomy",
)
def search_skills(
    q: str = Query(default="", max_length=80),
    limit: int = Query(default=20, ge=1, le=50),
) -> dict[str, Any]:
    tax = get_taxonomy()
    matches = tax.search(q, limit=limit)
    return {
        "query": q,
        "count": len(matches),
        "skills": [
            {
                "id": entry.id,
                "name": entry.name,
                "category": entry.category,
                "aliases": list(entry.aliases),
                "weight": entry.weight,
            }
            for entry in matches
        ],
    }
