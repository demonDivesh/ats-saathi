"""Shared pytest fixtures for ATS Saathi backend test suite."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.database.base import Base
from app.database.session import reset_engine
from app.main import create_app
from app.security.rate_limit import rate_limiter

SAMPLES_DIR = Path(__file__).resolve().parents[2] / "datasets" / "samples"


@pytest.fixture(autouse=True)
def reset_limiter() -> None:
    rate_limiter.reset()


@pytest.fixture()
def sample_texts() -> dict[str, str]:
    return {
        "resume_fresher": (SAMPLES_DIR / "resume_fresher_python.txt").read_text(encoding="utf-8"),
        "resume_improved": (SAMPLES_DIR / "resume_improved_python.txt").read_text(encoding="utf-8"),
        "resume_experienced": (SAMPLES_DIR / "resume_experienced_fullstack.txt").read_text(encoding="utf-8"),
        "resume_weak": (SAMPLES_DIR / "resume_weak_generic.txt").read_text(encoding="utf-8"),
        "jd_backend": (SAMPLES_DIR / "jd_backend_python.txt").read_text(encoding="utf-8"),
        "jd_fresher": (SAMPLES_DIR / "jd_fresher_software_engineer.txt").read_text(encoding="utf-8"),
        "jd_fullstack": (SAMPLES_DIR / "jd_fullstack_react_node.txt").read_text(encoding="utf-8"),
    }


@pytest.fixture()
def api_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db_file = tmp_path / "test_ats_saathi.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("RATE_LIMIT_REQUESTS_PER_MINUTE", "500")
    monkeypatch.setenv("RATE_LIMIT_ANALYZE_PER_MINUTE", "500")
    get_settings.cache_clear()
    engine = reset_engine(f"sqlite:///{db_file.as_posix()}")
    from app.models import entities as _entities  # noqa: F401

    Base.metadata.create_all(bind=engine)
    app = create_app()
    with TestClient(app) as client:
        yield client
    get_settings.cache_clear()
