# docs-lite

A lightweight collaborative document editor: create, format, import, share and reopen documents.

**Live:** https://docs-lite-jgow.onrender.com (Render free tier: the first request after idle takes approx. 50 s)
**Walkthrough video:** https://www.loom.com/share/30f846757d794cc0bdf377c916c6fc6f (also in `video-link.txt`)

## Features
- Create, rename, edit and delete documents; autosave (800 ms debounce) with a Saving / Saved / Error indicator
- Bold, italic, underline, normal text, H1–H3, bulleted and numbered lists
- Import `.txt`, `.md` or `.docx` (max 2 MB) as a new document; other, oversized, empty or corrupt files are rejected
- Share with another user as **Viewer** (read-only) or **Editor**; the owner can change roles or revoke
- Dashboard split into **My documents** and **Shared with me**, with role badges
- Export to Markdown (download) or PDF (browser print dialog); viewers can export too
- Document-level comments: anyone with access can comment; the author or the doc owner can delete
- Postgres (Neon) in production, SQLite locally; content stored as sanitized HTML

## Screenshots
All 26 screenshots, each with a description: [`screenshots/README.md`](screenshots/README.md).

| Dashboard | Editor (owner) |
|---|---|
| ![Dashboard with owned and shared documents](screenshots/01-dashboard-owner.png) | ![Editor with formatting toolbar](screenshots/02-editor-formatting.png) |
| **Sharing** | **Viewer (read-only)** |
| ![Share dialog with viewer and editor](screenshots/03-share-dialog.png) | ![Viewer sees a read-only document](screenshots/04-viewer-read-only.png) |
| **Comments** | **Autosave error + Retry** |
| ![Comments panel](screenshots/07-comments-owner.png) | ![Couldn't save with Retry](screenshots/12-autosave-error-retry.png) |

## Demo accounts
Mock auth: pick a user from the switcher in the top right. No passwords.

| User | Email |
|---|---|
| Alice | alice@example.com |
| Bob | bob@example.com |
| Carol | carol@example.com |

Sharing demo: as Alice, create a doc → Share → Bob as Viewer, Carol as Editor → switch to Bob (read-only, under "Shared with me") → switch to Carol (can edit).

## Stack
- Backend: Python 3.11, FastAPI, SQLModel, nh3, markdown, mammoth, markdownify
- Frontend: React + TypeScript (Vite), Tiptap
- Database: SQLite locally, Postgres (Neon) in production
- Deploy: one Render web service; FastAPI serves the built frontend

## Project layout
```
backend/app/
  main.py            app setup, /api/health, serves frontend/dist
  models.py          User, Document, Share, Comment
  access.py          get_access() + require_doc(): all permission checks
  routes_docs.py     documents, sharing, Markdown export (exporters.py)
  routes_import.py   POST /api/import  (importers.py: txt/md/docx → HTML)
  routes_comments.py comments API
  sanitize.py        nh3 allowlist, applied to every HTML write
  errors.py          {"error": {...}} responses
backend/tests/       pytest, in-memory SQLite
frontend/src/
  pages/Dashboard.tsx, pages/EditorPage.tsx, components/ShareModal.tsx, components/CommentsPanel.tsx
  useAutosave.ts     debounced autosave + status
  api.ts             fetch wrapper (adds X-User-Id)
```

## Run locally
Requires Python 3.11+ and Node 20+.

```bash
# backend: http://localhost:8000 (uses SQLite at backend/dev.db; no config needed)
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# frontend, in a second terminal: http://localhost:5173 (proxies /api to :8000)
cd frontend
npm install
npm run dev
```

Seed users are created on startup. API docs: http://localhost:8000/api/swagger. To use Postgres locally, set `DATABASE_URL` before starting the backend.

## Tests
```bash
cd backend && source .venv/bin/activate && pytest -q
```
113 tests on in-memory SQLite (foreign keys enforced): the permission matrix (owner / editor / viewer / no access × read / edit / delete / share / comment), import of each file type plus rejected and oversized files, export, HTML sanitization, and validation.

## Deployment
One Render web service, created from `render.yaml` (New → Blueprint) or by hand:

| Setting | Value |
|---|---|
| Language | Python 3 |
| Build command | `./build.sh` |
| Start command | `cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health check path | `/api/health` |

| Env var | Value |
|---|---|
| `DATABASE_URL` | Neon connection string (direct, not pooled, with `?sslmode=require`). Unset → SQLite. |
| `PYTHON_VERSION` | `3.11.9` |
| `NODE_VERSION` | `20` |

`build.sh` installs the Python dependencies and builds the frontend into `frontend/dist`. Tables are created and users seeded on startup. Pushes to `main` auto-deploy; `GET /api/health` returns the live commit.

## Known limitations
- Mock auth (header-based user ID), not secure
- Last write wins; no real-time co-editing
- Comments are document-level and not live (Refresh to see new ones); no version history or attachments

Decisions: `ARCHITECTURE.md`. Contents of the submission: `SUBMISSION.md`.
