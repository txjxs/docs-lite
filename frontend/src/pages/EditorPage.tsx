import Underline from "@tiptap/extension-underline";
import { Editor, EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError, Doc, downloadMarkdown, errorMessage } from "../api";
import CommentsPanel from "../components/CommentsPanel";
import RoleBadge from "../components/RoleBadge";
import ShareModal from "../components/ShareModal";
import { ListBackspace } from "../listBackspace";
import { SaveStatus, useAutosave } from "../useAutosave";

export default function EditorPage() {
  const { id } = useParams();
  const docId = Number(id);
  const [doc, setDoc] = useState<Doc | null>(null);
  const [error, setError] = useState<{ notFound: boolean; message: string } | null>(null);

  const load = () => {
    setError(null);
    api
      .getDoc(docId)
      .then(setDoc)
      .catch((e) =>
        setError({ notFound: e instanceof ApiError && e.status === 404, message: errorMessage(e) }),
      );
  };
  useEffect(() => {
    if (Number.isInteger(docId)) load();
    else setError({ notFound: true, message: "" });
  }, [docId]);

  if (error) {
    return (
      <div className="center-state">
        {error.notFound ? (
          <p>This document doesn't exist, or you don't have access to it.</p>
        ) : (
          <>
            <p className="error-text">Couldn't load the document: {error.message}</p>
            <button className="btn" onClick={load}>Retry</button>
          </>
        )}
        <p><Link to="/">← Back to documents</Link></p>
      </div>
    );
  }
  if (!doc) return <div className="center-state muted">Loading document…</div>;
  return <DocEditor doc={doc} />;
}

function DocEditor({ doc }: { doc: Doc }) {
  const canEdit = doc.role !== "viewer";
  const isOwner = doc.role === "owner";
  const { status, error, queue, retry, saveNow } = useAutosave(doc.id);
  const [title, setTitle] = useState(doc.title);
  const [titleError, setTitleError] = useState<string | null>(null);
  const [shareOpen, setShareOpen] = useState(false);
  const [commentsOpen, setCommentsOpen] = useState(true);
  const [commentCount, setCommentCount] = useState(0);
  const onCount = useCallback((n: number) => setCommentCount(n), []);

  const editor = useEditor({
    extensions: [
      // Only nodes/marks the backend sanitizer keeps (no strike / horizontal rule).
      StarterKit.configure({ heading: { levels: [1, 2, 3] }, strike: false, horizontalRule: false }),
      Underline,
      ListBackspace,
    ],
    content: doc.content_html,
    editable: canEdit,
    onUpdate: ({ editor }) => queue({ content_html: editor.getHTML() }),
  });

  const onTitle = (value: string) => {
    setTitle(value);
    if (!value.trim()) {
      setTitleError("Title can't be empty");
      return;
    }
    setTitleError(null);
    queue({ title: value });
  };

  return (
    <div className={`editor-page ${commentsOpen ? "with-comments" : ""}`}>
      <div className="editor-header">
        <Link to="/" className="back" aria-label="Back to documents">←</Link>
        <div className="title-wrap">
          <input
            className="title-input"
            value={title}
            maxLength={200}
            readOnly={!canEdit}
            onChange={(e) => onTitle(e.target.value)}
            aria-label="Document title"
            aria-invalid={!!titleError}
          />
          {titleError && <span className="field-error">{titleError}</span>}
        </div>
        <SaveIndicator status={status} error={error} onRetry={retry} hidden={!canEdit} />
        <RoleBadge role={doc.role} />
        <button
          className={`btn ${commentsOpen ? "btn-active" : ""}`}
          onClick={() => setCommentsOpen((o) => !o)}
          aria-pressed={commentsOpen}
        >
          Comments{commentCount ? ` (${commentCount})` : ""}
        </button>
        <ExportMenu docId={doc.id} title={title} beforeExport={canEdit ? saveNow : undefined} />
        {isOwner && (
          <button className="btn btn-primary" onClick={() => setShareOpen(true)}>Share</button>
        )}
      </div>

      {canEdit ? (
        <Toolbar editor={editor} />
      ) : (
        <div className="readonly-banner">
          View only — {doc.owner_name} shared this document with you as a viewer.
        </div>
      )}

      <div className="editor-body">
        <div className={`paper ${canEdit ? "" : "readonly"}`}>
          <EditorContent editor={editor} />
        </div>
        {/* kept mounted while hidden so the count in the button stays right */}
        <div hidden={!commentsOpen} className="comments-col">
          <CommentsPanel doc={doc} onCount={onCount} />
        </div>
      </div>

      {shareOpen && <ShareModal doc={doc} onClose={() => setShareOpen(false)} />}
    </div>
  );
}

function ExportMenu(props: { docId: number; title: string; beforeExport?: () => Promise<void> }) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent) => !ref.current?.contains(e.target as Node) && setOpen(false);
    const esc = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", esc);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", esc);
    };
  }, [open]);

  const run = async (fn: () => Promise<void> | void) => {
    setOpen(false);
    setBusy(true);
    setError(null);
    try {
      await props.beforeExport?.(); // export what's on screen, not an older saved version
      await fn();
    } catch (e) {
      setError(e instanceof Error && !(e instanceof ApiError) ? e.message : errorMessage(e));
    } finally {
      setBusy(false);
    }
  };

  const printPdf = () => {
    // The browser's "Save as PDF" uses document.title as the default file name.
    const previous = document.title;
    document.title = props.title.trim() || "document";
    window.addEventListener("afterprint", () => (document.title = previous), { once: true });
    window.print();
  };

  return (
    <div className="menu" ref={ref}>
      <button className="btn" onClick={() => setOpen((o) => !o)} disabled={busy} aria-haspopup="menu" aria-expanded={open}>
        {busy ? "Exporting…" : "Export ▾"}
      </button>
      {open && (
        <div className="menu-list" role="menu">
          <button role="menuitem" onClick={() => run(() => downloadMarkdown(props.docId))}>Markdown (.md)</button>
          <button role="menuitem" onClick={() => run(printPdf)}>PDF (print dialog)</button>
        </div>
      )}
      {error && <div className="menu-error" role="alert">Export failed: {error}</div>}
    </div>
  );
}

function SaveIndicator(props: { status: SaveStatus; error: string | null; onRetry: () => void; hidden: boolean }) {
  if (props.hidden) return null;
  const { status } = props;
  if (status === "error") {
    return (
      <span className="save-status save-error" role="status">
        Couldn't save{props.error ? `: ${props.error}` : ""}{" "}
        <button className="link-btn" onClick={props.onRetry}>Retry</button>
      </span>
    );
  }
  const label = status === "pending" || status === "saving" ? "Saving…" : status === "saved" ? "Saved" : "";
  return <span className={`save-status save-${status}`} role="status">{label}</span>;
}

function Toolbar({ editor }: { editor: Editor | null }) {
  if (!editor) return null;
  const btn = (label: React.ReactNode, title: string, active: boolean, run: () => void) => (
    <button
      type="button"
      className={`tb-btn ${active ? "active" : ""}`}
      aria-pressed={active}
      title={title}
      onMouseDown={(e) => e.preventDefault()} // keep editor selection
      onClick={run}
    >
      {label}
    </button>
  );
  const c = () => editor.chain().focus();
  return (
    <div className="toolbar" role="toolbar" aria-label="Formatting">
      {btn(<b>B</b>, "Bold (⌘B)", editor.isActive("bold"), () => c().toggleBold().run())}
      {btn(<i>I</i>, "Italic (⌘I)", editor.isActive("italic"), () => c().toggleItalic().run())}
      {btn(<u>U</u>, "Underline (⌘U)", editor.isActive("underline"), () => c().toggleUnderline().run())}
      <span className="tb-sep" />
      {/* Normal text: turns selected headings / list items back into plain paragraphs */}
      {btn(
        "Text",
        "Normal text",
        editor.isActive("paragraph") && !editor.isActive("bulletList") && !editor.isActive("orderedList"),
        () => c().clearNodes().run(),
      )}
      {([1, 2, 3] as const).map((level) =>
        <span key={level}>
          {btn(`H${level}`, `Heading ${level}`, editor.isActive("heading", { level }), () =>
            c().toggleHeading({ level }).run())}
        </span>,
      )}
      <span className="tb-sep" />
      {btn("• List", "Bulleted list", editor.isActive("bulletList"), () => c().toggleBulletList().run())}
      {btn("1. List", "Numbered list", editor.isActive("orderedList"), () => c().toggleOrderedList().run())}
    </div>
  );
}
