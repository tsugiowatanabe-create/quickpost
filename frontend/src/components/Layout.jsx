import { NavLink, Outlet, useNavigate } from "react-router-dom";

import { useAuth } from "../contexts/AuthContext.jsx";
import Logo from "./Logo.jsx";

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login", { replace: true });
  };

  const link = ({ isActive }) => ({
    color: isActive ? "var(--primary)" : "var(--text)",
    fontWeight: isActive ? 600 : 400,
  });

  return (
    <>
      <header className="app-header">
        <div className="app-header__brand">
          <Logo />
        </div>
        <nav className="app-header__nav">
          <NavLink to="/dashboard" style={link}>ダッシュボード</NavLink>
          <NavLink to="/generate" style={link}>記事生成</NavLink>
          <NavLink to="/articles" style={link}>記事一覧</NavLink>
          <NavLink to="/calendar" style={link}>カレンダー</NavLink>
          <NavLink to="/settings" style={link}>設定</NavLink>
          <NavLink to="/faq" style={link}>FAQ</NavLink>
          {user?.is_admin && <NavLink to="/admin" style={link}>管理</NavLink>}
        </nav>
        <div className="app-header__user">
          <span>{user?.email}</span>
          <button className="btn--link" onClick={handleLogout}>ログアウト</button>
        </div>
      </header>
      <main className="app-main">
        <Outlet />
      </main>
    </>
  );
}
