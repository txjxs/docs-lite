import { Link, Route, Routes } from "react-router-dom";
import UserSwitcher from "./components/UserSwitcher";
import Dashboard from "./pages/Dashboard";
import EditorPage from "./pages/EditorPage";
import { useUser } from "./user";

export default function App() {
  const { current } = useUser();
  return (
    <div className="app">
      <header className="topbar">
        <Link to="/" className="brand">
          <span className="brand-mark" aria-hidden>▤</span> Docs-lite
        </Link>
        <UserSwitcher />
      </header>
      <main className="content">
        {/* key on user: switching user remounts pages so nothing from the previous user leaks */}
        <Routes>
          <Route path="/" element={<Dashboard key={current?.id} />} />
          <Route path="/d/:id" element={<EditorPage key={current?.id} />} />
          <Route path="*" element={<div className="center-state">Page not found. <Link to="/">Go home</Link></div>} />
        </Routes>
      </main>
    </div>
  );
}
