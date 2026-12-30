"""Tests for PDF, DOCX, TXT, resume structure, and job description parsers."""

import io
from pathlib import Path

import pytest
from docx import Document
from pypdf import PdfWriter

from app.core.errors import AppError
from app.parsers.job_parser import parse_job_description
from app.parsers.resume_parser import parse_resume
from app.parsers.text_extractor import extract_from_bytes, extract_from_raw_text

SAMPLES_DIR = Path(__file__).resolve().parents[2] / "datasets" / "samples"


def test_parse_real_pdf_and_docx_samples() -> None:
    pdf_bytes = (SAMPLES_DIR / "resume_fresher_python.pdf").read_bytes()
    doc_pdf = extract_from_bytes(pdf_bytes, ".pdf", enable_ocr=False)
    assert doc_pdf.word_count > 100
    assert "FastAPI" in doc_pdf.text
    parsed_pdf = parse_resume(doc_pdf)
    assert parsed_pdf.contact["has_email"] is True
    assert "projects" in parsed_pdf.sections

    docx_bytes = (SAMPLES_DIR / "resume_fresher_python.docx").read_bytes()
    doc_docx = extract_from_bytes(docx_bytes, ".docx")
    assert doc_docx.word_count > 100
    parsed_docx = parse_resume(doc_docx)
    assert "skills" in parsed_docx.sections
    assert parsed_docx.project_count >= 1


def test_parse_txt_and_empty_handling() -> None:
    txt_bytes = (SAMPLES_DIR / "resume_fresher_python.txt").read_bytes()
    doc = extract_from_bytes(txt_bytes, ".txt")
    assert doc.word_count > 100
    with pytest.raises(AppError) as exc_info:
        extract_from_bytes(b"   \n\t  ", ".txt")
    assert exc_info.value.code == "EMPTY_EXTRACTED_TEXT"


def test_encrypted_pdf_handled_gracefully() -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.encrypt("secret123")
    buf = io.BytesIO()
    writer.write(buf)
    with pytest.raises(AppError) as exc_info:
        extract_from_bytes(buf.getvalue(), ".pdf", enable_ocr=False)
    assert exc_info.value.code == "PASSWORD_PROTECTED_PDF"


def test_docx_with_table_and_unusual_headings() -> None:
    document = Document()
    document.add_heading("MY TOOLKIT", level=2)
    document.add_paragraph("Python, PostgreSQL, Docker")
    tbl = document.add_table(rows=2, cols=2)
    tbl.cell(0, 0).text = "Role"
    tbl.cell(0, 1).text = "Company"
    tbl.cell(1, 0).text = "Backend Intern"
    tbl.cell(1, 1).text = "Sample Corp"
    buf = io.BytesIO()
    document.save(buf)

    doc = extract_from_bytes(buf.getvalue(), ".docx")
    assert doc.table_count == 1
    parsed = parse_resume(doc)
    assert "MY TOOLKIT" in parsed.unusual_headings
    assert any(i.code == "UNUSUAL_HEADINGS" for i in parsed.formatting_issues)


def test_job_parser_distinguishes_mandatory_preferred_and_fresher(sample_texts: dict[str, str]) -> None:
    jd_backend = parse_job_description(extract_from_raw_text(sample_texts["jd_backend"]))
    assert jd_backend.job_title == "Backend Software Engineer (Python / FastAPI)"
    assert jd_backend.min_experience_years == 2.0
    assert jd_backend.is_fresher_friendly is False
    assert "FastAPI" in jd_backend.mandatory_text
    # Parenthetical alternative "such as Django" moved to preferred text.
    assert "Django" in jd_backend.preferred_text
    assert "Redis" in jd_backend.preferred_text

    jd_fresher = parse_job_description(extract_from_raw_text(sample_texts["jd_fresher"]))
    assert jd_fresher.is_fresher_friendly is True
    assert "Bachelor" in " ".join(jd_fresher.education_requirements)

    jd_fs = parse_job_description(extract_from_raw_text(sample_texts["jd_fullstack"]))
    assert jd_fs.work_authorization is not None
