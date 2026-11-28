import { useUser } from "../user";

export default function UserSwitcher() {
  const { users, current, setCurrent } = useUser();
  return (
    <label className="user-switcher">
      <span className="avatar" aria-hidden>{current?.name[0] ?? "?"}</span>
      <span className="sr-only">Signed in as</span>
      <select value={current?.id ?? ""} onChange={(e) => setCurrent(Number(e.target.value))}>
        {users.map((u) => (
          <option key={u.id} value={u.id}>
            {u.name} ({u.email})
          </option>
        ))}
      </select>
    </label>
  );
}
