# ATS Saathi

**Real Scores. Honest Feedback. Better Opportunities.**

ATS Saathi is an open-source, privacy-first resume intelligence and career optimization platform built for students, freshers, experienced professionals, and career switchers. It pairs a deterministic, explainable scoring engine with real document parsing, mandatory vs preferred skill gap analysis, a recruiter-style **No Sugarcoat Mode**, English/Hindi/Hinglish feedback, resume comparison, and downloadable PDF/JSON reports — without requiring paid AI APIs or mandatory accounts.

> **Transparency Note:** ATS Saathi scores represent internal, application-defined compatibility levels (v1.0.0). They are **not** official employer ATS scores and do **not** guarantee shortlisting or interviews.

## Key Features

- **Document Parsing (In-Memory):** Upload PDF (`pdfplumber` + `pypdf` fallback), DOCX (`python-docx`), or TXT, or paste text directly, with extracted-text preview and formatting/layout auditing.
- **Deterministic 6-Category Scoring:** Skills (30%), Keywords (20%), Experience & Eligibility (20%), Semantic Relevance (15%), Formatting & Readability (10%), Completeness (5%) with full deduction audit trails, weight normalization, deduplication, and anti-keyword-stuffing protection.
- **No Sugarcoat Mode:** Switch between constructive Standard feedback and direct, recruiter-style honesty in **English**, **Hindi**, or **Hinglish** without changing the underlying score.
- **Profile-Aware Evaluation:** Student, Fresher, Experienced, and Career Switcher modes with auto-detection and manual override.
- **Strict Taxonomy & Synonyms:** Curated skill taxonomy (`datasets/skills_taxonomy.json`) handling abbreviations (Postgres, RESTful APIs, CI, JS, K8s) while refusing to conflate distinct technologies (Java vs JavaScript, React vs React Native, C vs C++ vs C#).
- **Evidence Distinction:** Separates demonstrated skills in projects/experience from skills merely listed in a Skills section.
- **Before vs After Comparison:** Evaluate original and improved resumes against the exact same JD and scoring weights.
- **Reports & Export:** Download professionally formatted PDF reports (ReportLab) and structured JSON exports.
- **3-Level Free AI / Fallback Architecture:** Level 1 rule-based + TF-IDF + RapidFuzz (always active), Level 2 optional local `all-MiniLM-L6-v2` + `spaCy`, Level 3 optional local `Ollama` (disabled by default; never controls scores).
- **Privacy & Optional Accounts:** Guest analysis requires no registration and never permanently stores resumes. Optional JWT accounts support consented snapshot history (without raw resume text) and one-click deletion.
- **Responsive PWA:** React + TypeScript + Vite + Tailwind CSS with light/dark modes and installable web app manifest.

## Architecture

```mermaid
flowchart LR
    U[User Browser / PWA] --> FE[React + TypeScript + Vite]
    FE -->|REST JSON / Multipart| API[FastAPI Modular Monolith]
    API --> SEC[Validation & Rate Limiting]
    SEC --> PARSE[PDF / DOCX / TXT Parsers]
    PARSE --> NLP[Taxonomy + Skill Extractor + TF-IDF / Optional MiniLM]
    NLP --> SCORE[Deterministic Scoring Engine v1.0.0]
    SCORE --> REC[Recommendation Engine & No Sugarcoat Mode]
    REC --> RPT[ReportLab PDF / JSON Export]
    API -.->|Optional, consent-only| DB[(PostgreSQL / SQLite)]
    REC -.->|Optional, disabled by default| OLL[Local Ollama]
```

See [docs/architecture.md](docs/architecture.md) and [docs/scoring_methodology.md](docs/scoring_methodology.md) for details.

## Technology Stack

- **Frontend:** React 18, TypeScript, Vite 6, Tailwind CSS 4, React Router 6, TanStack Query, React Hook Form, Zod, Recharts, Lucide Icons, `vite-plugin-pwa`.
- **Backend:** Python 3.12+ (tested locally on 3.14; Docker targets 3.12-slim), FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, PostgreSQL (with SQLite local dev fallback), PyJWT, ReportLab.
- **Parsing & NLP:** `pdfplumber` (MIT), `pypdf` (BSD), `python-docx` (MIT), `charset-normalizer`, `RapidFuzz`, `scikit-learn` (TF-IDF + cosine similarity), optional `sentence-transformers` / `spaCy` / `pytesseract` / `Ollama`.
- **Testing & DevOps:** Pytest, Ruff, Vitest, React Testing Library, Playwright, Docker, Docker Compose, GitHub Actions, Render, Vercel.

## Quick Start (Windows PowerShell)

### 1. Backend

```powershell
Set-Location d:\atsSaathi\backend
python -m pip install -r requirements.txt
Copy-Item d:\atsSaathi\.env.example d:\atsSaathi\.env
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

### 2. Frontend

Open a second PowerShell window:

```powershell
Set-Location d:\atsSaathi\frontend
npm install
npm run dev
```

Application UI: `http://localhost:5173`

Or launch both using the helper script:

```powershell
.\scripts\dev.ps1
```

## Docker Compose

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Open `http://localhost:3000`.

## Running Tests

```powershell
# Backend tests & lint
Set-Location d:\atsSaathi\backend
python -m pytest -v
python -m ruff check app tests

# Frontend typecheck, unit tests & production build
Set-Location d:\atsSaathi\frontend
npm run lint
npm test
npm run build

# End-to-end tests (with backend + frontend preview running)
npm run test:e2e
```

## REST API Summary

| Endpoint | Method | Purpose |
|---|---|---|
| `/health` | GET | Liveness check |
| `/ready` | GET | Readiness check |
| `/api/v1/capabilities` | GET | Active NLP/OCR/Ollama levels & limits |
| `/api/v1/samples` | GET | Synthetic sample resumes & JDs |
| `/api/v1/resumes/parse` | POST | Parse PDF/DOCX/TXT upload or raw text |
| `/api/v1/jobs/parse` | POST | Parse JD upload or raw text |
| `/api/v1/analysis` | POST | Run full deterministic resume-JD analysis |
| `/api/v1/analysis/compare` | POST | Compare original vs improved resumes |
| `/api/v1/reports/export` | POST | Export PDF or JSON report |
| `/api/v1/scoring/methodology` | GET | Weights, bands, principles, distinct pairs |
| `/api/v1/skills/search` | GET | Search canonical skill taxonomy & aliases |
| `/api/v1/auth/*` | POST/GET/PUT/DELETE | Optional account auth, preferences, deletion |
| `/api/v1/history` | GET/POST/DELETE | Consented snapshot history (no raw resumes) |

## Known Limitations

- Local OCR for scanned PDFs requires the external Tesseract binary; when absent, ATS Saathi clearly informs the user and prompts manual text pasting.
- Level 2 dense embeddings (`all-MiniLM-L6-v2`) and `spaCy` are optional extras (`backend/requirements-nlp.txt`) to keep installation light and reliable on 8 GB RAM laptops and newer Python releases.
- In-memory rate limiting and analysis caching apply per worker process. Multi-replica cloud deployments should configure an external shared store (such as Redis) if needed.
- Date-range experience extraction relies on standard formats and cannot verify undocumented freelance/contract timelines.

## Security & Privacy

- Validates extensions, magic bytes, file sizes, ZIP entry counts, and uncompressed DOCX limits.
- Sanitizes filenames against path traversal and strips unsafe control/zero-width characters.
- Excludes full resumes and contact PII from server logs.
- Uses PBKDF2-HMAC-SHA256 password hashing and signed JWTs for optional accounts.
- Wraps untrusted document text with injection-hardening delimiters if optional local Ollama is ever enabled.

## Deployment

See [docs/deployment.md](docs/deployment.md) for Docker Compose, Render (`render.yaml`), and Vercel (`frontend/vercel.json`) setup instructions.

## License

Licensed under the [MIT License](LICENSE).
