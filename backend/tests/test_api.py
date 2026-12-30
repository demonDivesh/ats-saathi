"""End-to-end FastAPI integration tests covering core and optional auth/history routes."""

from pathlib import Path

from fastapi.testclient import TestClient

SAMPLES_DIR = Path(__file__).resolve().parents[2] / "datasets" / "samples"


def test_health_ready_capabilities_and_methodology(api_client: TestClient) -> None:
    assert api_client.get("/health").status_code == 200
    assert api_client.get("/ready").status_code == 200
    caps = api_client.get("/api/v1/capabilities")
    assert caps.status_code == 200
    assert caps.json()["privacy"]["requires_registration"] is False

    method = api_client.get("/api/v1/scoring/methodology")
    assert method.status_code == 200
    total_w = sum(c["default_weight_pct"] for c in method.json()["categories"])
    assert total_w == 100.0

    skills = api_client.get("/api/v1/skills/search?q=postgres")
    assert skills.status_code == 200
    assert any(s["name"] == "PostgreSQL" for s in skills.json()["skills"])


def test_upload_analyze_compare_export_workflow(api_client: TestClient, sample_texts: dict[str, str]) -> None:
    pdf_path = SAMPLES_DIR / "resume_fresher_python.pdf"
    with pdf_path.open("rb") as f:
        res_parse = api_client.post(
            "/api/v1/resumes/parse",
            files={"file": ("resume.pdf", f, "application/pdf")},
        )
    assert res_parse.status_code == 200
    parsed = res_parse.json()
    assert parsed["word_count"] > 80

    anl = api_client.post(
        "/api/v1/analysis",
        json={
            "resume_text": parsed["extracted_text"],
            "jd_text": sample_texts["jd_backend"],
            "profile_mode": "auto",
            "feedback_mode": "no_sugarcoat",
            "feedback_language": "en",
        },
    )
    assert anl.status_code == 200
    anl_data = anl.json()
    assert 0 <= anl_data["overall_score"] <= 100
    assert anl_data["feedback"]["mode"] == "no_sugarcoat"
    assert "X-Request-ID" in anl.headers

    cmp = api_client.post(
        "/api/v1/analysis/compare",
        json={
            "original_resume_text": sample_texts["resume_fresher"],
            "improved_resume_text": sample_texts["resume_improved"],
            "jd_text": sample_texts["jd_backend"],
        },
    )
    assert cmp.status_code == 200
    assert cmp.json()["improved_score"] > cmp.json()["original_score"]

    pdf_export = api_client.post(
        "/api/v1/reports/export",
        json={"format": "pdf", "analysis": anl_data},
    )
    assert pdf_export.status_code == 200
    assert pdf_export.headers["content-type"] == "application/pdf"
    assert pdf_export.content.startswith(b"%PDF-")

    json_export = api_client.post(
        "/api/v1/reports/export",
        json={"format": "json", "analysis": anl_data},
    )
    assert json_export.status_code == 200
    assert json_export.headers["content-type"] == "application/json"


def test_optional_auth_consent_history_and_deletion(api_client: TestClient, sample_texts: dict[str, str]) -> None:
    reg = api_client.post(
        "/api/v1/auth/register",
        json={
            "email": "tester@example.com",
            "full_name": "Test Candidate",
            "password": "SafePassword123!",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    anl = api_client.post(
        "/api/v1/analysis",
        json={"resume_text": sample_texts["resume_fresher"], "jd_text": sample_texts["jd_fresher"]},
    ).json()

    # Without explicit consent, save MUST be rejected.
    denied = api_client.post(
        "/api/v1/history",
        headers=headers,
        json={"consent_granted": False, "analysis": anl},
    )
    assert denied.status_code == 400

    saved = api_client.post(
        "/api/v1/history",
        headers=headers,
        json={"consent_granted": True, "analysis": anl},
    )
    assert saved.status_code == 201
    sid = saved.json()["id"]

    listing = api_client.get("/api/v1/history", headers=headers)
    assert listing.status_code == 200
    assert any(item["id"] == sid for item in listing.json())

    assert api_client.delete(f"/api/v1/history/{sid}", headers=headers).status_code == 204
    assert api_client.delete("/api/v1/auth/account", headers=headers).status_code == 204


def test_validation_error_on_short_input(api_client: TestClient) -> None:
    resp = api_client.post("/api/v1/analysis", json={"resume_text": "too short", "jd_text": "short"})
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"
