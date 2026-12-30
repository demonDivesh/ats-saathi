"""Resume and job description parsing endpoints."""

from dataclasses import asdict

from fastapi import APIRouter, Depends, File, Form, UploadFile
from starlette.concurrency import run_in_threadpool

from app.api.deps import enforce_analysis_rate_limit
from app.core.config import get_settings
from app.core.errors import AppError
from app.nlp.skill_extractor import extract_jd_skills
from app.nlp.taxonomy import get_taxonomy
from app.parsers.job_parser import parse_job_description
from app.parsers.resume_parser import parse_resume
from app.parsers.text_extractor import extract_from_bytes, extract_from_raw_text
from app.schemas.api import JobParseResponse, ResumeParseResponse
from app.security.file_validation import read_validated_upload

router = APIRouter(prefix="/api/v1", tags=["Parsing"], dependencies=[Depends(enforce_analysis_rate_limit)])


@router.post("/resumes/parse", response_model=ResumeParseResponse, summary="Parse resume file or raw text")
async def parse_resume_endpoint(
    file: UploadFile | None = File(default=None),
    text: str | None = Form(default=None),
) -> ResumeParseResponse:
    settings = get_settings()
    filename: str | None = None
    if file is not None and file.filename:
        safe_name, ext, data = await read_validated_upload(file, settings.max_upload_size_bytes)
        filename = safe_name
        doc = await run_in_threadpool(
            extract_from_bytes,
            data,
            ext,
            enable_ocr=settings.enable_ocr,
            max_chars=settings.max_text_length_chars,
        )
    elif text and text.strip():
        doc = await run_in_threadpool(
            extract_from_raw_text, text, max_chars=settings.max_text_length_chars
        )
    else:
        raise AppError(
            "Provide either a resume file (PDF, DOCX, TXT) or resume text.",
            code="MISSING_RESUME_INPUT",
            status_code=400,
        )

    parsed = await run_in_threadpool(parse_resume, doc)
    return ResumeParseResponse(
        filename=filename,
        source_type=parsed.source_type,
        parser_used=parsed.parser_used,
        word_count=parsed.word_count,
        page_count=parsed.page_count,
        extracted_text=parsed.raw_text,
        contact=parsed.contact,
        links=parsed.links,
        sections=parsed.sections,
        section_headings_raw=parsed.section_headings_raw,
        unusual_headings=parsed.unusual_headings,
        detected_profile=parsed.detected_profile,
        profile_confidence_note=parsed.profile_confidence_note,
        estimated_experience_years=parsed.estimated_experience_years,
        estimated_internship_months=parsed.estimated_internship_months,
        project_count=parsed.project_count,
        has_quantified_outcomes=parsed.has_quantified_outcomes,
        quantified_metric_count=parsed.quantified_metric_count,
        formatting_issues=[asdict(i) for i in parsed.formatting_issues],  # type: ignore[arg-type]
        formatting_metrics=parsed.formatting_metrics,
        parser_warnings=parsed.parser_warnings,
    )


@router.post("/jobs/parse", response_model=JobParseResponse, summary="Parse job description file or raw text")
async def parse_job_endpoint(
    file: UploadFile | None = File(default=None),
    text: str | None = Form(default=None),
    job_title: str | None = Form(default=None),
    company_name: str | None = Form(default=None),
) -> JobParseResponse:
    settings = get_settings()
    filename: str | None = None
    if file is not None and file.filename:
        safe_name, ext, data = await read_validated_upload(file, settings.max_upload_size_bytes)
        filename = safe_name
        doc = await run_in_threadpool(
            extract_from_bytes,
            data,
            ext,
            enable_ocr=settings.enable_ocr,
            max_chars=settings.max_text_length_chars,
        )
    elif text and text.strip():
        doc = await run_in_threadpool(
            extract_from_raw_text, text, max_chars=settings.max_text_length_chars
        )
    else:
        raise AppError(
            "Provide either a job description file (PDF, DOCX, TXT) or job description text.",
            code="MISSING_JD_INPUT",
            status_code=400,
        )

    parsed = await run_in_threadpool(
        parse_job_description,
        doc,
        job_title_override=job_title,
        company_name_override=company_name,
    )
    tax = get_taxonomy()
    mandatory, preferred, _general = extract_jd_skills(
        parsed.mandatory_text, parsed.preferred_text, parsed.raw_text, tax
    )
    return JobParseResponse(
        filename=filename,
        source_type=doc.file_type,
        job_title=parsed.job_title,
        company_name=parsed.company_name,
        location=parsed.location,
        work_authorization=parsed.work_authorization,
        min_experience_years=parsed.min_experience_years,
        max_experience_years=parsed.max_experience_years,
        is_fresher_friendly=parsed.is_fresher_friendly,
        education_requirements=parsed.education_requirements,
        certifications_mentioned=parsed.certifications_mentioned,
        responsibilities=parsed.responsibilities,
        mandatory_skills=sorted(s.name for s in mandatory.values()),
        preferred_skills=sorted(s.name for s in preferred.values()),
        word_count=parsed.word_count,
        extracted_text=parsed.raw_text,
    )
