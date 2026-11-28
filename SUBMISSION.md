# Submission — Ajaia AI-Native Full Stack Developer Assignment

**Candidate:** Tejas Nisar
**Live URL:** https://docs-lite-jgow.onrender.com (free tier: the first request after idle takes approx. 50 s)
**Video:** https://www.loom.com/share/30f846757d794cc0bdf377c916c6fc6f (also in `video-link.txt`)

## Included in this folder
| Item | Location |
|---|---|
| Source code | `backend/`, `frontend/` (also at https://github.com/txjxs/docs-lite) |
| Setup & run instructions | `README.md` |
| Architecture note | `ARCHITECTURE.md` |
| AI workflow note | `AI_WORKFLOW.md` |
| This checklist | `SUBMISSION.md` |
| Walkthrough video link | `video-link.txt` |
| Screenshots (26, with captions) | `screenshots/` (index: `screenshots/README.md`) |
| Deployment config | `render.yaml`, `build.sh` |
| Tests (113) | `backend/tests/` |

## Test accounts
Mock auth — choose a user in the top-right switcher: **Alice** (owner), **Bob** (viewer), **Carol** (editor). No passwords.

## Status
**Working end to end**
- [x] Create / rename / edit / delete / reopen documents
- [x] Rich text: bold, italic, underline, H1–H3, bullet & numbered lists
- [x] Autosave with status indicator (Saving / Saved / Error + Retry)
- [x] Import .txt / .md / .docx → new document (2 MB limit, stated in UI and README)
- [x] Share with Viewer / Editor roles; change role; revoke
- [x] Owned vs Shared dashboard
- [x] Persistence across refresh (Postgres on Neon)
- [x] Automated tests passing (113)
- [x] Live deployment (auto-deploys from `main`)

**Stretch (optional) items built**
- [x] Role-based sharing beyond basic access (Viewer / Editor)
- [x] Export to Markdown (download) and PDF (browser print dialog)
- [x] Commenting: document-level comments; anyone with access can comment, the author or the owner can delete

**Partial / incomplete**
- Comments are document-level, not anchored to selected text, and not live (a Refresh link loads new ones). No suggestion mode.
- PDF export uses the browser's print dialog rather than server-side generation.
- Mock auth only (header-based user ID); simultaneous edits are last-write-wins.

**Next with 2–4 more hours**
1. Real authentication
2. Edit-conflict detection (optimistic concurrency)
3. Version history
