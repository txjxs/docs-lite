import { FormEvent, useEffect, useState } from "react";
import { api, Doc, errorMessage, Share } from "../api";
import { useUser } from "../user";

type ShareRole = Share["role"];

export default function ShareModal({ doc, onClose }: { doc: Doc; onClose: () => void }) {
  const { users } = useUser();
  const [shares, setShares] = useState<Share[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const candidates = users.filter((u) => u.id !== doc.owner_id);
  const [userId, setUserId] = useState<number | "">(candidates[0]?.id ?? "");
  const [role, setRole] = useState<ShareRole>("viewer");

  useEffect(() => {
    api.listShares(doc.id).then(setShares).catch((e) => setError(errorMessage(e)));
  }, [doc.id]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const run = async (fn: () => Promise<Share[] | void>) => {
    setBusy(true);
    setError(null);
    try {
      const result = await fn();
      if (result) setShares(result);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  };

  const add = (e: FormEvent) => {
    e.preventDefault();
    if (userId === "") return;
    run(() => api.share(doc.id, userId, role));
  };
  const changeRole = (uid: number, r: ShareRole) => run(() => api.share(doc.id, uid, r));
  const revoke = (uid: number) =>
    run(async () => {
      await api.revoke(doc.id, uid);
      setShares((s) => s?.filter((x) => x.user_id !== uid) ?? null);
    });

  const existing = new Set(shares?.map((s) => s.user_id));

  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal" role="dialog" aria-modal="true" aria-labelledby="share-title">
        <div className="modal-head">
          <h2 id="share-title">Share “{doc.title}”</h2>
          <button className="btn-icon" onClick={onClose} aria-label="Close">✕</button>
        </div>

        <form className="share-form" onSubmit={add}>
          <select value={userId} onChange={(e) => setUserId(Number(e.target.value))} aria-label="User">
            {candidates.map((u) => (
              <option key={u.id} value={u.id}>
                {u.name} ({u.email}){existing.has(u.id) ? " — has access" : ""}
              </option>
            ))}
          </select>
          <select value={role} onChange={(e) => setRole(e.target.value as ShareRole)} aria-label="Role">
            <option value="viewer">Viewer (read only)</option>
            <option value="editor">Editor (can edit)</option>
          </select>
          <button className="btn btn-primary" disabled={busy || userId === ""}>
            {userId !== "" && existing.has(userId) ? "Update" : "Share"}
          </button>
        </form>

        {error && <div className="alert" role="alert">{error}</div>}

        <h3>People with access</h3>
        <ul className="share-list">
          <li>
            <span className="avatar small" aria-hidden>{doc.owner_name[0]}</span>
            <span className="share-name">{doc.owner_name}</span>
            <span className="muted">Owner</span>
          </li>
          {shares === null && !error && <li className="muted">Loading…</li>}
          {shares?.map((s) => (
            <li key={s.user_id}>
              <span className="avatar small" aria-hidden>{s.name[0]}</span>
              <span className="share-name">
                {s.name} <span className="muted">{s.email}</span>
              </span>
              <select
                value={s.role}
                disabled={busy}
                onChange={(e) => changeRole(s.user_id, e.target.value as ShareRole)}
                aria-label={`Role for ${s.name}`}
              >
                <option value="viewer">Viewer</option>
                <option value="editor">Editor</option>
              </select>
              <button className="link-btn danger" disabled={busy} onClick={() => revoke(s.user_id)}>
                Remove
              </button>
            </li>
          ))}
          {shares?.length === 0 && <li className="muted">Not shared with anyone yet.</li>}
        </ul>
      </div>
    </div>
  );
}
