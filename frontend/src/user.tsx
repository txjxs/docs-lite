import { createContext, ReactNode, useContext, useEffect, useState } from "react";
import { api, errorMessage, getStoredUserId, setStoredUserId, User } from "./api";

interface UserCtx {
  users: User[];
  current: User | null;
  setCurrent: (id: number) => void;
}

const Ctx = createContext<UserCtx | null>(null);

export function UserProvider({ children }: { children: ReactNode }) {
  const [users, setUsers] = useState<User[] | null>(null);
  const [currentId, setCurrentId] = useState<number | null>(getStoredUserId());
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .users()
      .then((list) => {
        setUsers(list);
        // First visit, or a stored id that no longer exists -> default to the first user.
        if (!list.some((u) => u.id === getStoredUserId()) && list.length) {
          setStoredUserId(list[0].id);
          setCurrentId(list[0].id);
        }
      })
      .catch((e) => setError(errorMessage(e)));
  }, []);

  if (error) {
    return (
      <div className="center-state">
        <p className="error-text">Couldn't load users: {error}</p>
        <button className="btn" onClick={() => location.reload()}>Retry</button>
      </div>
    );
  }
  if (!users) return <div className="center-state muted">Loading… (the free server can take ~50s to wake up)</div>;

  const current = users.find((u) => u.id === currentId) ?? null;
  const setCurrent = (id: number) => {
    setStoredUserId(id);
    setCurrentId(id);
  };
  return <Ctx.Provider value={{ users, current, setCurrent }}>{children}</Ctx.Provider>;
}

export function useUser(): UserCtx {
  const v = useContext(Ctx);
  if (!v) throw new Error("useUser outside UserProvider");
  return v;
}
