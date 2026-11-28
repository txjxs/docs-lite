# Architecture

## Priority
One complete, reliable loop: **create → format → save → import → share → reopen**, with access rules that are correct and tested.

## Overview
```
React + Tiptap (Vite build)  ──/api──▶  FastAPI  ──▶  SQLModel  ──▶  Postgres (Neon) / SQLite
        served as static files by the same FastAPI app (one deployable)
```

**Data model**
- `User(id, name, email)`, seeded
- `Document(id, owner_id, title, content_html, created_at, updated_at)`
- `Share(doc_id, user_id, role ∈ {viewer, editor})`, unique per (doc, user)
- `Comment(id, doc_id, author_id, body, created_at)`: plain-text, document-level (stretch)

**Access control:** one function, `get_access(doc, user) → owner | editor | viewer | none`, used by every route.

| Action | Owner | Editor | Viewer | None |
|---|---|---|---|---|
| Read | ✅ | ✅ | ✅ | 404 |
| Edit title/content | ✅ | ✅ | 403 | 404 |
| Delete / share / revoke / view share list | ✅ | 403 | 403 | 404 |
| Read / add comments | ✅ | ✅ | ✅ | 404 |
| Delete a comment | any | own only (403) | own only (403) | 404 |

- A document that doesn't exist and one you can't see return the same 404 body.
- A missing or unknown `X-User-Id` gets a 401.
- `require_doc(session, doc_id, user, action)` in `backend/app/access.py` is called first by every document and share route.

**API** (JSON, under `/api`; interactive docs at `/api/swagger`)

| Route | Who |
|---|---|
| `GET /health` (also checks the DB; returns the deployed commit) | public |
| `GET /users` (feeds the user switcher) | public |
| `GET /me` | any user |
| `GET /docs` → `{owned: [...], shared: [... with role]}` | any user, own docs only |
| `POST /docs` | any user (becomes owner) |
| `GET /docs/{id}` | read |
| `GET /docs/{id}/export.md` (Markdown download) | read |
| `PATCH /docs/{id}` (title and/or content_html) | edit |
| `DELETE /docs/{id}` (also deletes its shares and comments) | owner |
| `GET /docs/{id}/shares`, `POST /docs/{id}/shares` (grant or change role) | owner |
| `DELETE /docs/{id}/shares/{user_id}` | owner |
| `POST /import` (multipart field `file`) → new doc | any user (becomes owner) |
| `GET /docs/{id}/comments`, `POST /docs/{id}/comments` | read (any role) |
| `DELETE /docs/{id}/comments/{comment_id}` | author, or owner |

**Validation and errors**
- Title: 1–200 characters after trimming. Unknown request fields are rejected, so a client can't PATCH `owner_id`.
- The owner can't share with themselves; sharing with an unknown user returns 400.
- One error shape everywhere: `{"error": {"code": "not_found", "message": "...", "details": [...]}}`. `details` appears only on validation errors and names the field.

**Import** (`importers.py`, `routes_import.py`): always creates a new private document, titled with the file name minus its extension (max 200 characters).

| Type | Conversion |
|---|---|
| `.txt` | HTML-escaped; blank line → `<p>`, newline → `<br>`. UTF-8, falling back to Windows-1252 |
| `.md` | python-markdown (fenced code, sane lists); raw HTML, links and images are stripped by the sanitizer |
| `.docx` | mammoth (headings, bold, italic, underline, lists); images and tables are reduced to text by the sanitizer |

| Rejected | Status, `code` |
|---|---|
| Any other extension (case-insensitive) | 415 `unsupported_type` |
| Over 2 MB (checked on `Content-Length` and on the bytes read) | 413 `file_too_large` |
| 0 bytes, whitespace only, or a `.docx` with no text | 400 `empty_file` |
| A `.docx` that isn't a valid Word file | 400 `invalid_file` |

**Export (stretch):** Markdown on the server (`exporters.py`, markdownify; the title becomes the H1; underline becomes plain text because Markdown has none). PDF goes through the browser's print dialog with a print stylesheet that shows only the title and content, rather than server-side PDF generation, which needs system libraries Render's free Python runtime doesn't reliably have. Pending autosave changes are flushed before exporting, so the file matches the screen.

**Comments (stretch):** document-level, not anchored to a text range. Viewers can comment (view-and-discuss is the common case). The body is plain text (1–2000 characters after trimming), stored verbatim and rendered as text by React, so it never goes through the HTML path. Comments stay if the author's access is revoked. They aren't live; the panel has a Refresh link.

**Sanitization:** `sanitize_html()` (`sanitize.py`, nh3) runs on every write of `content_html` (create, update, import).
- Allowed tags: `p h1 h2 h3 strong em u ul ol li br blockquote code pre`.
- No attributes at all, so `onclick`, `style` and `javascript:` links are dropped.
- `<script>` and `<style>` are removed together with their contents.

**Frontend** (`frontend/src`)
- `api.ts`: fetch wrapper. Adds `X-User-Id` and turns the error shape into an `ApiError`.
- `user.tsx`: the selected user, stored in `localStorage`. Pages are keyed on the user, so switching users remounts them and nothing from the previous user stays on screen.
- `pages/Dashboard.tsx` (`/`): My documents / Shared with me, role badges, New, Import, Delete (owner).
- `pages/EditorPage.tsx` (`/d/:id`): title, toolbar, editor, Share (owner), read-only mode (viewer).
- `useAutosave.ts`: 800 ms debounce, at most one PATCH in flight. Edits made during a save are sent right after it. On failure, unsent changes are kept and the indicator shows *Couldn't save … Retry*. Closing the tab with unsaved changes asks for confirmation.
- Tiptap's StarterKit has strike and horizontal rule turned off, because the sanitizer would strip them.
- `components/CommentsPanel.tsx`: sits beside the editor (below it on narrow screens), toggled with a count. Delete is shown only where the server would allow it. Hidden when printing.
- `listBackspace.ts`: Google-Docs-style Backspace in lists. At the start of a bullet it removes the bullet; on the line after a list it joins the text onto the last item. The toolbar's **Text** button (`clearNodes`) turns headings and list items back into paragraphs.
- The UI hides controls a role can't use; the server is what enforces the rules.

## Key decisions and tradeoffs

| Decision | Why | Tradeoff |
|---|---|---|
| FastAPI backend, thin React frontend | The logic that must be correct (authz, sanitization, import) lives in the backend; my strongest stack | Two toolchains instead of one Next.js app |
| Store sanitized HTML (nh3 allowlist) | One format for the editor and every import path; one choke point for XSS | Less structured than Tiptap JSON; harder to diff for version history |
| Mock auth: user switcher + `X-User-Id` | The brief allows simulated users; time goes to sharing logic | Not secure; production needs real sessions or OAuth |
| 404, not 403, without access | Doesn't reveal which document IDs exist | Less explicit errors |
| Import creates a new document | Clearest behaviour; .docx is cheap via mammoth | No importing into an existing doc |
| Viewer/Editor roles | Makes sharing realistic at small cost | No public links or finer permissions |
| Debounced autosave, last write wins | Simple and predictable for one editor at a time | Concurrent edits can overwrite each other |
| Neon Postgres in production | Render's free tier has no persistent disk | External free-tier dependency |
| Single Render service | One URL, no CORS | Free-tier cold starts |

## Not built
- Real-time collaboration (needs Yjs/CRDT + WebSockets)
- Comments anchored to selected text, and suggestion mode (document-level comments are built)
- Version history
- Real authentication
- File attachments
- Server-side PDF rendering (PDF uses the print dialog)

## Next (2–4 hours)
1. Real auth (session cookies or OAuth) replacing the header mock
2. Optimistic concurrency: an `updated_at` check that warns on conflicting edits
3. Version history (snapshot on save, restore)
4. Playwright end-to-end test of the sharing flow
5. Anchored comments (highlight a passage, comment on it)
