import { ChangeEvent, useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, DocList, DocSummary, errorMessage } from "../api";
import RoleBadge from "../components/RoleBadge";
import { timeAgo } from "../time";

const ACCEPT = [".txt", ".md", ".docx"];
const MAX_BYTES = 2 * 1024 * 1024;

export default function Dashboard() {
  const navigate = useNavigate();
  const [docs, setDocs] = useState<DocList | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [busy, setBusy] = useState<null | "create" | "import">(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);

  const load = () => {
    setLoadError(null);
    api.listDocs().then(setDocs).catch((e) => setLoadError(errorMessage(e)));
  };
  useEffect(load, []);

  const createDoc = async () => {
    setBusy("create");
    setActionError(null);
    try {
      const doc = await api.createDoc();
      navigate(`/d/${doc.id}`);
    } catch (e) {
      setActionError(errorMessage(e));
      setBusy(null);
    }
  };

  const onFile = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = ""; // allow re-selecting the same file
    if (!file) return;
    setActionError(null);
    // Quick client-side checks for instant feedback; the server re-validates everything.
    const ext = file.name.includes(".") ? file.name.slice(file.name.lastIndexOf(".")).toLowerCase() : "";
    if (!ACCEPT.includes(ext)) return setActionError(`"${file.name}" isn't supported. Use .txt, .md or .docx.`);
    if (file.size > MAX_BYTES) return setActionError(`"${file.name}" is larger than the 2 MB limit.`);
    if (file.size === 0) return setActionError(`"${file.name}" is empty.`);
    setBusy("import");
    try {
      const doc = await api.importFile(file);
      navigate(`/d/${doc.id}`);
    } catch (err) {
      setActionError(`Import failed: ${errorMessage(err)}`);
      setBusy(null);
    }
  };

  const deleteDoc = async (doc: DocSummary) => {
    if (!confirm(`Delete "${doc.title}"? This can't be undone.`)) return;
    setActionError(null);
    try {
      await api.deleteDoc(doc.id);
      setDocs((d) => d && { ...d, owned: d.owned.filter((x) => x.id !== doc.id) });
    } catch (e) {
      setActionError(errorMessage(e));
    }
  };

  return (
    <div className="dashboard">
      <div className="toolbar-row">
        <h1>Documents</h1>
        <div className="actions">
          <div className="import">
            <button className="btn" onClick={() => fileInput.current?.click()} disabled={busy !== null}>
              {busy === "import" ? "Importing…" : "Import file"}
            </button>
            <input ref={fileInput} type="file" accept={ACCEPT.join(",")} hidden onChange={onFile} />
          </div>
          <button className="btn btn-primary" onClick={createDoc} disabled={busy !== null}>
            {busy === "create" ? "Creating…" : "+ New document"}
          </button>
        </div>
      </div>
      <p className="hint">Import supports <strong>.txt</strong>, <strong>.md</strong> and <strong>.docx</strong> files up to <strong>2 MB</strong>. Each import becomes a new document.</p>
      {actionError && <div className="alert" role="alert">{actionError}</div>}

      {loadError ? (
        <div className="center-state">
          <p className="error-text">Couldn't load documents: {loadError}</p>
          <button className="btn" onClick={load}>Retry</button>
        </div>
      ) : !docs ? (
        <div className="center-state muted">Loading documents…</div>
      ) : (
        <>
          <Section title="My documents" empty="No documents yet. Create one or import a file.">
            {docs.owned.map((d) => (
              <DocRow key={d.id} doc={d} onDelete={() => deleteDoc(d)} />
            ))}
          </Section>
          <Section title="Shared with me" empty="Nothing has been shared with you yet.">
            {docs.shared.map((d) => (
              <DocRow key={d.id} doc={d} />
            ))}
          </Section>
        </>
      )}
    </div>
  );
}

function Section({ title, empty, children }: { title: string; empty: string; children: React.ReactNode[] }) {
  return (
    <section className="doc-section">
      <h2>
        {title} <span className="count">{children.length}</span>
      </h2>
      {children.length ? <ul className="doc-list">{children}</ul> : <p className="empty">{empty}</p>}
    </section>
  );
}

function DocRow({ doc, onDelete }: { doc: DocSummary; onDelete?: () => void }) {
  return (
    <li className="doc-row">
      <Link to={`/d/${doc.id}`} className="doc-link">
        <span className="doc-icon" aria-hidden>▤</span>
        <span className="doc-title">{doc.title}</span>
      </Link>
      <span className="doc-meta">
        {doc.role !== "owner" && <span className="muted">by {doc.owner_name} · </span>}
        <span className="muted" title={doc.updated_at}>edited {timeAgo(doc.updated_at)}</span>
      </span>
      <RoleBadge role={doc.role} />
      {onDelete ? (
        <button className="btn-icon" onClick={onDelete} aria-label={`Delete ${doc.title}`} title="Delete">
          ✕
        </button>
      ) : (
        <span className="btn-icon-spacer" />
      )}
    </li>
  );
}
