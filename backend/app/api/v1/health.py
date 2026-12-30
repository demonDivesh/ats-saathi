"""Health, readiness, and capability discovery endpoints."""

import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.core.config import PROJECT_ROOT, get_settings
from app.core.version import APP_VERSION, SCORING_ALGORITHM_VERSION, TAXONOMY_VERSION
from app.database.session import check_db_ready
from app.nlp.ollama_client import check_ollama_availability
from app.nlp.semantic import semantic_engine

router = APIRouter(tags=["System"])


@router.get("/health", summary="Liveness check")
def health() -> dict[str, Any]:
    return {
        "status": "healthy",
        "service": "ATS Saathi",
        "version": APP_VERSION,
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.get("/ready", summary="Readiness check")
def ready() -> JSONResponse:
    db_ok, db_msg = check_db_ready()
    payload = {
        "status": "ready" if db_ok else "degraded",
        "database": db_msg,
        "scoring_algorithm_version": SCORING_ALGORITHM_VERSION,
        "guest_analysis_available": True,
    }
    return JSONResponse(status_code=200 if db_ok else 503, content=payload)


@router.get("/api/v1/capabilities", summary="Active analysis levels and fallback disclosures")
def capabilities() -> dict[str, Any]:
    settings = get_settings()
    sem = semantic_engine.status()
    ollama = check_ollama_availability()
    ocr_available = shutil.which("tesseract") is not None and settings.enable_ocr
    level2_ready = bool(sem["semantic_package_installed"] and sem["semantic_model_enabled"])
    active_level = 3 if ollama["available"] else (2 if level2_ready else 1)
    return {
        "app_version": APP_VERSION,
        "scoring_algorithm_version": SCORING_ALGORITHM_VERSION,
        "taxonomy_version": TAXONOMY_VERSION,
        "active_default_level": active_level,
        "levels": {
            "level_1_rule_based": {
                "available": True,
                "methods": ["regex", "curated_skill_taxonomy", "rapidfuzz", "tfidf_cosine", "deterministic_rules"],
            },
            "level_2_local_semantic": {
                "available": level2_ready,
                "model_name": sem["semantic_model_name"],
                "loaded": sem["semantic_model_loaded"],
                "spacy_available": bool(sem["spacy_package_installed"]),
                "unavailable_reason": sem["semantic_unavailable_reason"],
            },
            "level_3_ollama": ollama,
        },
        "ocr": {
            "available": ocr_available,
            "reason": None if ocr_available else "Tesseract OCR binary is not installed; scanned PDFs will prompt manual text paste.",
        },
        "privacy": {
            "requires_registration": False,
            "stores_resumes_by_default": False,
            "external_ai_used": False,
        },
        "limits": {
            "max_upload_size_mb": settings.max_upload_size_mb,
            "allowed_extensions": [".pdf", ".docx", ".txt"],
        },
        "free_memory_mb": sem["free_memory_mb"],
    }


@router.get("/api/v1/samples", summary="Synthetic sample resumes and job descriptions for testing")
def list_samples() -> dict[str, Any]:
    samples_dir: Path = PROJECT_ROOT / "datasets" / "samples"
    items: dict[str, dict[str, str]] = {"resumes": {}, "job_descriptions": {}}
    if not samples_dir.exists():
        return items
    mapping = [
        ("resumes", "fresher_python", "Fresher Backend Resume (Python/FastAPI)", "resume_fresher_python.txt"),
        ("resumes", "improved_python", "Improved Backend Resume (Comparison Demo)", "resume_improved_python.txt"),
        ("resumes", "experienced_fullstack", "Experienced Full Stack Resume (5+ yrs)", "resume_experienced_fullstack.txt"),
        ("resumes", "weak_generic", "Weak Generic Resume (No Sugarcoat Demo)", "resume_weak_generic.txt"),
        ("job_descriptions", "backend_python", "Backend Engineer (Python/FastAPI, 2+ yrs)", "jd_backend_python.txt"),
        ("job_descriptions", "fresher_swe", "Junior Software Engineer (Fresher 0-1 yrs)", "jd_fresher_software_engineer.txt"),
        ("job_descriptions", "fullstack_senior", "Senior Full Stack Engineer (React/Node, 4+ yrs)", "jd_fullstack_react_node.txt"),
    ]
    for group, key, label, filename in mapping:
        fpath = samples_dir / filename
        if fpath.exists():
            items[group][key] = fpath.read_text(encoding="utf-8")
            items[group][f"{key}_label"] = label
    return items
