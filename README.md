# Docs-lite

Lightweight collaborative doc editor. FastAPI + SQLModel backend, Vite + React + Tiptap frontend.

## Local dev

```bash
# backend (http://127.0.0.1:8000)
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload

# frontend (http://localhost:5173, proxies /api to :8000)
cd frontend && npm install && npm run dev

# tests
cd backend && .venv/bin/python -m pytest -q
```

`DATABASE_URL` defaults to `sqlite:///./dev.db`. Postgres URLs (`postgres://` / `postgresql://`) are auto-mapped to the psycopg3 driver.

## Deploy (Render)

Push to GitHub, then in Render: New → Blueprint → pick the repo (uses `render.yaml`).
Set `DATABASE_URL` to your Neon connection string (keep `?sslmode=require`).
FastAPI serves `frontend/dist` in production; health check is `/api/health`.
