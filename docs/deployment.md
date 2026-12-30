# Deployment Guide

ATS Saathi ships ready for local Docker Compose, Render (backend), and Vercel (frontend).

## Option 1: Docker Compose (Local Full Stack)

```powershell
Copy-Item .env.example .env
# Set strong JWT_SECRET_KEY and POSTGRES_PASSWORD in .env
docker compose up --build
```

Services:
- Frontend (Nginx + SPA + API reverse proxy): `http://localhost:3000`
- Backend API & OpenAPI Docs: `http://localhost:8000/docs`
- PostgreSQL 16: internal network port `5432`

Run Alembic migrations explicitly when managing PostgreSQL schema:

```powershell
docker compose exec backend alembic upgrade head
```

## Option 2: Render (Backend) + Vercel (Frontend)

1. **Backend (Render)**:
   - Connect the repository and deploy using `render.yaml`.
   - Set `DATABASE_URL` to a PostgreSQL connection string (or leave SQLite only for ephemeral single-instance demos).
   - Set `CORS_ORIGINS` to your deployed frontend origin (e.g., `https://your-app.vercel.app`).
   - Keep `ENABLE_SEMANTIC_MODEL=false` on memory-constrained instances so Level 1 TF-IDF + taxonomy scoring stays fast and reliable.
   - `GET /health` is configured as the health check path.

2. **Frontend (Vercel)**:
   - Import the repository with Root Directory set to `frontend`.
   - `frontend/vercel.json` handles SPA rewrites and security headers.
   - Set `VITE_API_BASE_URL` to your deployed Render backend URL (no trailing slash).

## Optional Local NLP / Ollama

- Level 2 semantic embeddings (`sentence-transformers/all-MiniLM-L6-v2` and `spaCy`): install `backend/requirements-nlp.txt` on Python 3.12 or 3.13 with sufficient RAM/disk.
- Level 3 local Ollama: run Ollama locally, pull a compact model (e.g., `llama3.2:1b`), and set `OLLAMA_ENABLED=true`. Never expose Ollama publicly without authentication.
