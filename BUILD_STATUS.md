# ATS Saathi Build Status

Last updated: 2026-12-30

## Environment
- OS: Windows 11
- Python: 3.14.6 (local), Docker targets Python 3.12-slim
- Node: 24.13.0, npm: 11.6.2
- Git: 2.56.1, Docker: 29.7.2
- Optional binaries: Ollama and Tesseract not installed locally (handled via graceful fallback)

## Completed
- [x] Monorepo structure created under `d:\atsSaathi`
- [x] Curated skill taxonomy (`datasets/skills_taxonomy.json`) with distinct-technology guardrails and synthetic sample TXT/PDF/DOCX documents
- [x] In-memory PDF (`pdfplumber` + `pypdf`), DOCX (`python-docx`), and TXT extraction + structure/formatting auditing
- [x] Job description parser separating mandatory, preferred (including parenthetical alternatives), education, experience, and work authorization
- [x] Deterministic, versioned 6-category ATS scoring engine v1.0.0 with anti-stuffing, deduplication, evidence strength, weight normalization, and profile modes
- [x] Recommendation engine with Standard & flagship No Sugarcoat Mode (English, Hindi, Hinglish) and prioritized roadmap
- [x] Level 1 TF-IDF/RapidFuzz/taxonomy engine, Level 2 lazy MiniLM/spaCy fallback, Level 3 optional local Ollama client with prompt-injection boundaries
- [x] Resume comparison service and ReportLab PDF + JSON exporters
- [x] FastAPI v1 REST API, SQLAlchemy models, Alembic initial migration (upgrade/downgrade verified), PBKDF2+JWT optional auth, consent-gated history, rate limiter, structured JSON logging
- [x] React 18 + TypeScript + Vite 6 + Tailwind CSS 4 + Recharts + PWA frontend with all 12 pages, light/dark modes, responsive shell, and ErrorBoundary
- [x] Backend verification: Pytest 28/28 passed, Ruff clean
- [x] Frontend verification: TypeScript clean, Vitest 2/2 passed, Vite production + PWA build succeeded
- [x] Dockerfiles, `docker-compose.yml`, `render.yaml`, `frontend/vercel.json`, `.github/workflows/ci.yml`, PowerShell scripts, and documentation (`README.md`, `docs/*`)
- [x] Packaged `ATS-Saathi.zip`

## Known Environmental Notes
- Playwright E2E test spec (`frontend/e2e/workflow.spec.ts`) is authored; Playwright browser binaries were not downloaded to avoid heavy network/disk usage on an 8 GB RAM machine.
- Optional Level 2 dense embeddings (`backend/requirements-nlp.txt`), Tesseract OCR, and local Ollama are not installed locally; Level 1 fallback runs automatically and is disclosed in the UI and `/api/v1/capabilities`.
