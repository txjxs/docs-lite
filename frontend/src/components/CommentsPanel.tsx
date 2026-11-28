import { FormEvent, useEffect, useState } from "react";
import { api, Comment, Doc, errorMessage } from "../api";
import { timeAgo } from "../time";
import { useUser } from "../user";

const MAX = 2000;

/** Document-level comments. Everyone with access can read and add; author or doc owner can delete. */
export default function CommentsPanel({ doc, onCount }: { doc: Doc; onCount: (n: number) => void }) {
  const { current } = useUser();
  const [comments, setComments] = useState<Comment[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoadError(null);
    api.listComments(doc.id).then(setComments).catch((e) => setLoadError(errorMessage(e)));
  };
  useEffect(load, [doc.id]);
  useEffect(() => onCount(comments?.length ?? 0), [comments, onCount]);

  const submit = async (e?: FormEvent) => {
    e?.preventDefault();
    if (!draft.trim() || busy) return;
    setBusy(true);
    setError(null);
    try {
      const c = await api.addComment(doc.id, draft);
      setComments((list) => [...(list ?? []), c]);
      setDraft("");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const remove = async (c: Comment) => {
    if (!confirm("Delete this comment?")) return;
    setError(null);
    try {
      await api.deleteComment(doc.id, c.id);
      setComments((list) => list?.filter((x) => x.id !== c.id) ?? null);
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const canDelete = (c: Comment) => c.author_id === current?.id || doc.role === "owner";

  return (
    <aside className="comments" aria-label="Comments">
      <div className="comments-head">
        <h2>Comments</h2>
        <button className="link-btn" onClick={load} title="Load new comments">Refresh</button>
      </div>

      {loadError ? (
        <p className="error-text small">Couldn't load comments: {loadError}</p>
      ) : comments === null ? (
        <p className="muted small">Loading…</p>
      ) : comments.length === 0 ? (
        <p className="muted small">No comments yet.</p>
      ) : (
        <ul className="comment-list">
          {comments.map((c) => (
            <li key={c.id} className="comment">
              <div className="comment-meta">
                <span className="avatar small" aria-hidden>{c.author_name[0]}</span>
                <strong>{c.author_name}</strong>
                <span className="muted" title={c.created_at}>{timeAgo(c.created_at)}</span>
                {canDelete(c) && (
                  <button className="link-btn danger comment-del" onClick={() => remove(c)} aria-label="Delete comment">
                    Delete
                  </button>
                )}
              </div>
              {/* plain text: React escapes it, newlines kept via CSS */}
              <p className="comment-body">{c.body}</p>
            </li>
          ))}
        </ul>
      )}

      <form className="comment-form" onSubmit={submit}>
        <textarea
          value={draft}
          maxLength={MAX}
          rows={3}
          placeholder="Add a comment…"
          aria-label="New comment"
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) submit();
          }}
        />
        {error && <p className="error-text small" role="alert">{error}</p>}
        <div className="comment-form-row">
          <span className="muted small">{draft.length > MAX - 200 ? `${MAX - draft.length} left` : "⌘/Ctrl + Enter to post"}</span>
          <button className="btn btn-primary" disabled={busy || !draft.trim()}>{busy ? "Posting…" : "Comment"}</button>
        </div>
      </form>
    </aside>
  );
}
