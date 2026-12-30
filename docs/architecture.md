# ATS Saathi Architecture

ATS Saathi uses a modular monolith architecture designed to run reliably on modest CPU-only hardware (such as an 8 GB RAM Windows laptop) without mandatory paid APIs.

## High-Level Flow

```mermaid
flowchart LR
    U[User Browser / PWA] --> FE[React + TypeScript + Vite]
    FE -->|REST JSON / Multipart| API[FastAPI Modular Monolith]
    API --> SEC[Security & Validation]
    SEC --> PARSE[PDF / DOCX / TXT Parsers]
    PARSE --> NLP[Taxonomy + Skill Extractor + TF-IDF / Optional MiniLM]
    NLP --> SCORE[Deterministic Scoring Engine v1.0.0]
    SCORE --> REC[Recommendation Engine & No Sugarcoat Mode]
    REC --> RPT[ReportLab PDF / JSON Export]
    API -.->|Optional, consent-only| DB[(PostgreSQL / SQLite)]
    REC -.->|Optional, disabled by default| OLL[Local Ollama]
```

## Key Design Decisions

1. **Scoring independence**: The deterministic 6-category scoring engine never calls generative AI. Switching feedback modes or languages (English, Hindi, Hinglish) cannot alter the numeric score.
2. **Graceful 3-level fallback**: Level 1 (regex, curated taxonomy, RapidFuzz, TF-IDF cosine similarity) always works. Level 2 (`sentence-transformers/all-MiniLM-L6-v2`, `spaCy`) loads lazily when installed and sufficient RAM is available. Level 3 (`Ollama`) is opt-in only for wording polish.
3. **Privacy-by-default**: Uploaded files are validated and parsed strictly in memory (`io.BytesIO`), never persisted on disk by default, and excluded from logs. Optional history snapshots require authentication and explicit consent per save.
4. **Non-blocking API**: CPU-bound extraction, NLP, scoring, and PDF rendering execute inside Starlette's threadpool (`run_in_threadpool`).
