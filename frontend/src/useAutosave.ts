import { useCallback, useEffect, useRef, useState } from "react";
import { api, errorMessage } from "./api";

export type SaveStatus = "idle" | "pending" | "saving" | "saved" | "error";
type Patch = { title?: string; content_html?: string };

const DEBOUNCE_MS = 800;

/**
 * Debounced autosave. Changes are merged into one pending PATCH; at most one request is in flight.
 * Edits made while a save is running are sent right after it finishes. On failure the unsent
 * changes are kept (newer edits win) and retried on the next edit or via retry().
 */
export function useAutosave(docId: number) {
  const pending = useRef<Patch>({});
  const inFlight = useRef(false);
  const timer = useRef<number | undefined>(undefined);
  const [status, setStatus] = useState<SaveStatus>("idle");
  const [error, setError] = useState<string | null>(null);

  const hasPending = () => Object.keys(pending.current).length > 0;

  const flush = useCallback(async () => {
    window.clearTimeout(timer.current);
    if (inFlight.current || !hasPending()) return;
    const patch = pending.current;
    pending.current = {};
    inFlight.current = true;
    setStatus("saving");
    try {
      await api.updateDoc(docId, patch);
      inFlight.current = false;
      if (hasPending()) {
        void flush(); // edits arrived mid-request
      } else {
        setStatus("saved");
        setError(null);
      }
    } catch (e) {
      inFlight.current = false;
      pending.current = { ...patch, ...pending.current };
      setStatus("error");
      setError(errorMessage(e));
    }
  }, [docId]);

  const queue = useCallback(
    (patch: Patch) => {
      pending.current = { ...pending.current, ...patch };
      setStatus((s) => (s === "saving" ? s : "pending"));
      window.clearTimeout(timer.current);
      timer.current = window.setTimeout(() => void flush(), DEBOUNCE_MS);
    },
    [flush],
  );

  // Warn before closing the tab with unsaved changes; save immediately when leaving the page in-app.
  useEffect(() => {
    const onBeforeUnload = (e: BeforeUnloadEvent) => {
      if (hasPending() || inFlight.current) {
        e.preventDefault();
        e.returnValue = "";
      }
    };
    window.addEventListener("beforeunload", onBeforeUnload);
    return () => {
      window.removeEventListener("beforeunload", onBeforeUnload);
      void flush();
    };
  }, [flush]);

  /** Save anything pending now and wait until nothing is unsaved (used before export). */
  const saveNow = useCallback(async () => {
    for (let i = 0; i < 50 && (hasPending() || inFlight.current); i++) {
      if (!inFlight.current) await flush();
      else await new Promise((r) => setTimeout(r, 100));
    }
    if (hasPending()) throw new Error("Couldn't save your latest changes");
  }, [flush]);

  return { status, error, queue, retry: flush, saveNow };
}
