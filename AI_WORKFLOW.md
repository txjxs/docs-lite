# AI Workflow

## Tools
| Tool | Used for |
|---|---|
| Claude (chat) | Researching the assignment, scoping, stack choice, architecture, drafting docs |
| Claude Code | Scaffolding, backend routes, React/Tiptap frontend, tests, deploy config, browser click-through |

## Process
1. **Scoped before coding.** Used Claude to turn the brief into a prioritized feature/cut list, a data model and an access matrix before writing code, so the coding agent had an unambiguous spec.
2. **One detailed spec prompt** to Claude Code (stack, data model, access rules, API, validation, tests), then **small verifiable steps**: a health endpoint deployed first, then one feature per step, each tested and checked on the live URL before moving on.
3. **I owned the decisions; AI produced the drafts.** I reviewed the security-relevant pieces (access checks, sanitization, upload validation) and verified them with targeted tests and live checks.

## Where AI sped me up
- Scaffolding FastAPI + Vite + Render config
- Tiptap toolbar and autosave hook (unfamiliar library)
- Permission-matrix and import tests, including building a .docx in code instead of committing binary fixtures

## What I changed or caught
- **Bug only Postgres exposed:** deleting a shared document returned 500 on the live deploy. Postgres enforces foreign keys; SQLite in the tests didn't, so all tests had passed. Fixed the delete order and enabled `PRAGMA foreign_keys=ON` in SQLite. The test suite reproduced the failure before the fix and passes after it.
- **Route collision:** FastAPI's Swagger UI defaults to `/docs`, which clashes with frontend routes. Moving it to `/api/docs` then shadowed the real `GET /api/docs`, and the tests caught it. Swagger now lives at `/api/swagger`, with a regression test.
- **Editor vs sanitizer mismatch:** Tiptap's StarterKit offers strikethrough and horizontal rules, which the sanitizer strips, so formatting would vanish after a reload. Disabled both in the editor.
- **Autosave race:** a plain debounce can send overlapping PATCHes (an older one landing last overwrites newer text) or lose edits when a save fails. Autosave keeps one request in flight, merges edits made during a save, and keeps unsent changes for Retry.
- **Stuck in lists (found in manual testing):** Backspace at the start of a bullet kept the line trapped inside the list, and the toolbar had no way back to plain text. Added Google-Docs-style Backspace (the first press removes the bullet, the second joins the line above) and a **Text** button that turns headings and list items back into paragraphs. Before/after, captured from both builds: [`screenshots/18-bug-list-backspace-before-after.png`](screenshots/18-bug-list-backspace-before-after.png).
- **PDF approach (stretch):** rejected server-side PDF generation (e.g. WeasyPrint) because it needs system libraries Render's free Python runtime may not have, which is deploy risk for little gain. Used the browser's print-to-PDF with a print stylesheet instead. Also made export save pending edits first, so you never download an older version than what's on screen.
- **Comments scope (stretch):** built document-level comments and rejected comments anchored to highlighted text for now. Anchors must survive edits, and the sanitizer strips all attributes, so it would need loosening, which risks the XSS guarantees for a demo feature. I decided viewers can comment and that the author or the owner can delete; both were added to the access matrix before building.
- **Error-handler bug found by the new tests:** validation errors dropped the field name when the field was literally called `body` (the handler removed every `"body"` from the error path, not just FastAPI's prefix). Fixed it to strip only the leading location.
- **Mobile layout (found while taking screenshots):** at phone width the header buttons squeezed the title input to a letter or two. Fixed so the title keeps its own row. See [`screenshots/24-bug-mobile-title-before-after.png`](screenshots/24-bug-mobile-title-before-after.png).
- **Unspecified rule decided:** the spec didn't say who can list a doc's collaborators. I made it owner-only, like share and revoke.
- **Mass assignment:** request bodies reject unknown fields, so a PATCH can't set `owner_id`.
- **Neon:** used the direct (non-pooled) connection string. psycopg 3's prepared statements can break behind a transaction-mode pooler.
- **Deploy:** Render auto-deploy wasn't firing until the GitHub connection was fixed. Added the commit hash to `/api/health` so it's always clear what's live.

## How I verified
- **Automated:** 113 pytest tests ([screenshot](screenshots/23-tests-passing.png)) on in-memory SQLite with foreign keys enforced:
  - permission matrix (owner/editor/viewer/stranger × read/edit/delete/share), checked both on `require_doc` and over HTTP
  - the no-access 404 is identical to the not-found 404; 401 on a missing or unknown user
  - title validation; sanitization (script, event handlers, `javascript:` links and style attributes stripped, allowed formatting kept)
  - share upsert, revoke, and delete removing shares
  - comments: add/list for every role, delete rules (author, owner, others 403), comment id from another doc 404, revoked user loses access but the comment stays, deleting a doc removes its comments
  - Markdown export (content, safe file name for unicode and unsafe titles, viewer allowed, stranger 404)
  - import of .txt / .md / .docx; exactly 2 MB accepted, 2 MB + 1 byte rejected; empty, whitespace-only, text-less .docx, fake .docx and 6 unsupported extensions rejected
- **Browser click-through** of the production build:
  - create → format → rename → reload (persisted)
  - share Bob as viewer and Carol as editor; Bob gets no toolbar and typing is ignored, Carol's edits save
  - Shared-with-me list and badges
  - import .md; .exe rejected
  - empty title blocked
  - after revoke, Bob gets the no-access page
  - comments as each role: viewer can comment but not edit; Delete only on own comments (owner sees it on all); HTML in a comment shows as text; panel moves below the document on tablet width
  - export: Markdown typed ~50 ms before clicking Export is included (pending save flushed); a viewer can export; the print view shows only title + content
- **Failure handling:** cut the network mid-edit. The indicator showed *Couldn't save … Retry*, and Retry saved the offline edit ([screenshot](screenshots/12-autosave-error-retry.png)).
- **Visual check of every feature and error state:** 26 screenshots at desktop and phone sizes, listed in [`screenshots/README.md`](screenshots/README.md). Doing this found the mobile title bug.
- **Live checks after every deploy:** health reports `postgresql` and the expected commit; API smoke tests (create, share, role limits, import with real files) run against the Render URL, then the test data is deleted.
- **Manual pass on the live URL:** as Carol, created a doc and shared it with Alice (viewer) and Bob (editor). Alice was read-only; Bob could edit.
  - This found a UX bug: once in a bullet list there was no clean way back to normal text. I reproduced it in the browser (Backspace at the start of a bullet merged the line into the item above instead of removing the bullet), fixed it, and re-tested on the live site.
