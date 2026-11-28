// Thin fetch wrapper: adds X-User-Id, parses the backend's {"error": {...}} shape.

export type Role = "owner" | "editor" | "viewer";

export interface User {
  id: number;
  name: string;
  email: string;
}

export interface DocSummary {
  id: number;
  title: string;
  owner_id: number;
  owner_name: string;
  role: Role;
  created_at: string;
  updated_at: string;
}

export interface Doc extends DocSummary {
  content_html: string;
}

export interface DocList {
  owned: DocSummary[];
  shared: DocSummary[];
}

export interface Share {
  user_id: number;
  name: string;
  email: string;
  role: "viewer" | "editor";
}

export interface Comment {
  id: number;
  doc_id: number;
  author_id: number;
  author_name: string;
  body: string;
  created_at: string;
}

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details?: { field: string; message: string }[],
  ) {
    super(message);
  }
}

const USER_KEY = "docs-lite:user-id";

export function getStoredUserId(): number | null {
  const v = localStorage.getItem(USER_KEY);
  return v && /^\d+$/.test(v) ? Number(v) : null;
}

export function setStoredUserId(id: number) {
  localStorage.setItem(USER_KEY, String(id));
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = {};
  const uid = getStoredUserId();
  if (uid !== null) headers["X-User-Id"] = String(uid);

  let payload: BodyInit | undefined;
  if (body instanceof FormData) {
    payload = body;
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }

  let res: Response;
  try {
    res = await fetch(`/api${path}`, { method, headers, body: payload });
  } catch {
    throw new ApiError(0, "network_error", "Can't reach the server. Check your connection.");
  }

  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const err = data?.error;
    const fallback = res.status >= 500 ? "Server error, please try again." : `Request failed (${res.status})`;
    throw new ApiError(res.status, err?.code ?? "error", err?.message ?? fallback, err?.details);
  }
  return data as T;
}

export const api = {
  users: () => request<User[]>("GET", "/users"),
  listDocs: () => request<DocList>("GET", "/docs"),
  createDoc: (title?: string) => request<Doc>("POST", "/docs", title ? { title } : {}),
  getDoc: (id: number) => request<Doc>("GET", `/docs/${id}`),
  updateDoc: (id: number, patch: { title?: string; content_html?: string }) =>
    request<Doc>("PATCH", `/docs/${id}`, patch),
  deleteDoc: (id: number) => request<void>("DELETE", `/docs/${id}`),
  listShares: (id: number) => request<Share[]>("GET", `/docs/${id}/shares`),
  share: (id: number, user_id: number, role: Share["role"]) =>
    request<Share[]>("POST", `/docs/${id}/shares`, { user_id, role }),
  revoke: (id: number, user_id: number) => request<void>("DELETE", `/docs/${id}/shares/${user_id}`),
  listComments: (id: number) => request<Comment[]>("GET", `/docs/${id}/comments`),
  addComment: (id: number, body: string) => request<Comment>("POST", `/docs/${id}/comments`, { body }),
  deleteComment: (id: number, commentId: number) => request<void>("DELETE", `/docs/${id}/comments/${commentId}`),
  importFile: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<Doc>("POST", "/import", fd);
  },
};

export function errorMessage(e: unknown): string {
  if (e instanceof ApiError) {
    const d = e.details?.[0];
    return d ? `${d.field ? d.field + ": " : ""}${d.message}` : e.message;
  }
  return "Something went wrong.";
}

/** Download a document as Markdown (needs the X-User-Id header, so it can't be a plain link). */
export async function downloadMarkdown(id: number): Promise<void> {
  const uid = getStoredUserId();
  let res: Response;
  try {
    res = await fetch(`/api/docs/${id}/export.md`, { headers: uid !== null ? { "X-User-Id": String(uid) } : {} });
  } catch {
    throw new ApiError(0, "network_error", "Can't reach the server. Check your connection.");
  }
  if (!res.ok) {
    const err = (await res.json().catch(() => null))?.error;
    throw new ApiError(res.status, err?.code ?? "error", err?.message ?? `Export failed (${res.status})`);
  }
  const cd = res.headers.get("Content-Disposition") ?? "";
  const utf8 = /filename\*=UTF-8''([^;]+)/i.exec(cd)?.[1];
  const plain = /filename="([^"]+)"/i.exec(cd)?.[1];
  const filename = utf8 ? decodeURIComponent(utf8) : plain ?? "document.md";

  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
