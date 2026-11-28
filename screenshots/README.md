# Screenshots

Captured from the production build (FastAPI serving the built frontend) with seeded demo data, at 1280×800 unless noted. 26–27 are from the live Render deployment.

Demo data: Alice owns **Q3 Launch Plan**, shared with Bob as **viewer** and Carol as **editor**. Carol shares **Team Retro Notes** with Alice as editor; Bob shares **Hiring Checklist** with Alice as viewer.

## Core features

| # | File | What it shows |
|---|---|---|
| 01 | [01-dashboard-owner.png](01-dashboard-owner.png) | Alice's dashboard: **My documents** vs **Shared with me**, role badges (Owner / Viewer / Editor), who shared each doc, last edited, New document, Import file with the supported types and 2 MB limit stated, delete (owned docs only). |
| 02 | [02-editor-formatting.png](02-editor-formatting.png) | Editor as owner: bold, italic, underline, H2/H3, bulleted and numbered lists, blockquote. The toolbar highlights the active format (cursor in a bullet → "• List" active). Inline title, Comments, Export, Share. |
| 03 | [03-share-dialog.png](03-share-dialog.png) | Owner-only Share dialog: pick a user and role, people with access (Owner, Bob as Viewer, Carol as Editor), change role from the dropdown, Remove to revoke. |
| 04 | [04-viewer-read-only.png](04-viewer-read-only.png) | Bob (viewer): "View only" banner, no formatting toolbar, no Share button, read-only editor. Export and Comments are still available. |
| 05 | [05-editor-role-can-edit.png](05-editor-role-can-edit.png) | Carol (editor): full toolbar, can edit ("Carol added this line."), autosave shows ✓ Saved. No Share button, because only the owner can share. |
| 06 | [06-dashboard-shared-with-me.png](06-dashboard-shared-with-me.png) | Bob's dashboard: owns Hiring Checklist; Q3 Launch Plan appears under **Shared with me** with a Viewer badge. |
| 16 | [16-import-docx-result.png](16-import-docx-result.png) | Importing `Client Meeting Notes.docx` creates a new editable document titled after the file. Headings, bold, italic and underline from Word are preserved. |

## Stretch features

| # | File | What it shows |
|---|---|---|
| 07 | [07-comments-owner.png](07-comments-owner.png) | Comments panel as the owner: comments from all three roles, Delete on every comment (the owner can moderate), a new comment being typed (⌘/Ctrl+Enter to post). |
| 08 | [08-comments-viewer.png](08-comments-viewer.png) | Same doc as Bob (viewer): he can read and add comments, and sees Delete only on his own comment. |
| 09 | [09-export-menu.png](09-export-menu.png) | Export menu: Markdown (.md) download or PDF via the browser's print dialog. |
| 10 | [10-export-pdf-output.png](10-export-pdf-output.png) | Page 1 of the PDF rendered through Chrome's print pipeline with the app's print stylesheet: only the title and content (no toolbar, buttons or comments). |
| 19 | [19-export-markdown-file.png](19-export-markdown-file.png) | The actual exported `Q3 Launch Plan.md` and its download header (safe ASCII name plus the exact UTF-8 name). |
| — | [sample-export-Test Doc.md](sample-export-Test%20Doc.md) | A real `.md` file exported from the **live** site: a test doc created as Carol, edited by Bob (editor), with headings, bold/italic and both list types. |

## Validation and error handling

| # | File | What it shows |
|---|---|---|
| 11 | [11-autosave-saving.png](11-autosave-saving.png) | Autosave in progress: "Saving…" in the header (the save request was slowed down to capture it). |
| 12 | [12-autosave-error-retry.png](12-autosave-error-retry.png) | The network cut mid-edit: "Couldn't save: Can't reach the server … Retry". The text stays on screen; Retry saved it once the network was back. |
| 13 | [13-validation-empty-title.png](13-validation-empty-title.png) | An empty title is blocked in the UI ("Title can't be empty"); nothing is sent. The server also rejects titles that are empty or longer than 200 characters. |
| 14 | [14-import-rejected-type.png](14-import-rejected-type.png) | Importing `report.pdf` is refused immediately with the list of supported types. |
| 15 | [15-import-rejected-corrupt-docx.png](15-import-rejected-corrupt-docx.png) | A `.docx` that isn't really a Word file passes the browser's checks but is rejected by the server: "This .docx file is corrupt or not a Word document". |
| 17 | [17-no-access-404.png](17-no-access-404.png) | Carol opens a document she has no access to: the same page as for a document that doesn't exist (the API returns 404, not 403, so IDs aren't leaked). |

## Bugs found and fixed

| # | File | What it shows |
|---|---|---|
| 18 | [18-bug-list-backspace-before-after.png](18-bug-list-backspace-before-after.png) | Found in manual testing. **Before** (commit `0f47671`): Backspace at the start of a bullet merged the line into the bullet above (`<li><p>apples</p><p>pears</p></li>`), trapping it in the list. **After** (`f3c1e0c`): the bullet is removed and the line becomes a normal paragraph, like Google Docs. Both halves are real captures of the two builds. |
| 24 | [24-bug-mobile-title-before-after.png](24-bug-mobile-title-before-after.png) | Found while taking these screenshots. On a 390 px phone the header buttons squeezed the title input to a letter or two. Fixed in `0755e59`: the title keeps its own row and the buttons wrap below. |

Bugs with no visual (described in `AI_WORKFLOW.md`): deleting a shared document returned 500 on Postgres only (foreign keys), and the Swagger UI route shadowed `GET /api/docs`.

## Mobile, API, tests, deployment

| # | File | What it shows |
|---|---|---|
| 20 | [20-mobile-dashboard.png](20-mobile-dashboard.png) | Dashboard at 390×844 (phone). |
| 21 | [21-mobile-editor-comments.png](21-mobile-editor-comments.png) | Editor at phone width (full page): the toolbar wraps and comments move below the document. |
| 22 | [22-api-swagger.png](22-api-swagger.png) | Interactive API docs at `/api/swagger`, listing every endpoint. |
| 23 | [23-tests-passing.png](23-tests-passing.png) | `pytest -v`: **113 passed**, grouped by area. This includes the full permission matrix (owner / editor / viewer / stranger × read / edit / delete / share / comment), import of each type and every reject path, export and comments. |
| 26 | [26-live-site-dashboard.png](26-live-site-dashboard.png) | The **live** deployment at https://docs-lite-jgow.onrender.com (signed in as Carol). |
| 27 | [27-live-health-check.png](27-live-health-check.png) | Live `/api/health`: `db: postgresql` (Neon) and the deployed Git commit, which confirms auto-deploy from `main`. |
