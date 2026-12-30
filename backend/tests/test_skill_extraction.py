"""Tests for skill extraction, synonym resolution, and distinct-technology separation."""

from app.nlp.skill_extractor import extract_jd_skills, extract_skills_from_sections
from app.nlp.taxonomy import get_taxonomy


def test_synonym_and_abbreviation_matching() -> None:
    tax = get_taxonomy()
    sections = {
        "skills": "Postgres, RESTful APIs, Continuous Integration, JS, K8s",
    }
    found = extract_skills_from_sections(sections, sections["skills"], tax)
    names = {s.name for s in found.values()}
    assert "PostgreSQL" in names
    assert "REST API" in names
    assert "CI/CD" in names
    assert "JavaScript" in names
    assert "Kubernetes" in names


def test_distinct_technologies_not_conflated() -> None:
    tax = get_taxonomy()
    js_only = extract_skills_from_sections({"skills": "JavaScript, React Native"}, "JavaScript, React Native", tax)
    names = {s.name for s in js_only.values()}
    assert "JavaScript" in names
    assert "Java" not in names
    assert "React Native" in names
    assert "React" not in names

    c_only = extract_skills_from_sections({"skills": "CSS, HTML, C++"}, "CSS, HTML, C++", tax)
    c_names = {s.name for s in c_only.values()}
    assert "C++" in c_names
    assert "C" not in c_names
    assert "C#" not in c_names


def test_demonstrated_vs_listed_evidence_strength() -> None:
    tax = get_taxonomy()
    sections = {
        "skills": "Python, Kubernetes, Docker",
        "projects": "Built API service using Python and Docker Compose with automated unit tests.",
    }
    found = extract_skills_from_sections(sections, "\n".join(sections.values()), tax)
    assert found["python"].evidence_strength == "demonstrated"
    assert found["docker"].evidence_strength == "demonstrated"
    assert found["kubernetes"].evidence_strength == "listed"


def test_jd_skill_separation_no_double_counting() -> None:
    tax = get_taxonomy()
    mand, pref, _gen = extract_jd_skills(
        "Required: Python, PostgreSQL, Docker",
        "Preferred: Redis, Python, AWS",
        "Required: Python, PostgreSQL, Docker\nPreferred: Redis, Python, AWS",
        tax,
    )
    assert "python" in mand
    assert "python" not in pref  # deduplicated in favor of mandatory
    assert "redis" in pref
