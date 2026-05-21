import { useState } from "react";
import { useLocation, useNavigate, useSearchParams } from "react-router-dom";

import { useAuth } from "../contexts/AuthContext.jsx";
import Logo from "../components/Logo.jsx";

export default function Login() {
  const { login, register } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [params] = useSearchParams();

  const [mode, setMode] = useState("login"); // 'login' | 'register'
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const isRegister = mode === "register";
  const redirectTo =
    params.get("next") || location.state?.from?.pathname || "/dashboard";

  const onSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      if (isRegister) {
        await register(email, password);
      } else {
        await login(email, password);
      }
      navigate(redirectTo, { replace: true });
    } catch (err) {
      const detail = err?.response?.data?.detail;
      setError(
        typeof detail === "string"
          ? detail
          : isRegister
          ? "登録に失敗しました"
          : "メールアドレスまたはパスワードが正しくありません"
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-shell">
      <div className="auth-card">
        <div className="auth-logo">
          <Logo size="lg" />
        </div>
        <h1>{isRegister ? "アカウント登録" : "ログイン"}</h1>
        <p className="auth-sub">
          {isRegister
            ? "メールアドレスとパスワードで登録します (パスワードは8文字以上)。"
            : "登録したメールアドレスでログインしてください。"}
        </p>

        {error && <div className="form-error">{error}</div>}

        <form onSubmit={onSubmit} noValidate>
          <div className="form-field">
            <label htmlFor="email">メールアドレス</label>
            <input
              id="email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="password">パスワード</label>
            <input
              id="password"
              type="password"
              autoComplete={isRegister ? "new-password" : "current-password"}
              required
              minLength={isRegister ? 8 : 1}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>

          <button type="submit" className="btn btn--primary" disabled={busy}>
            {busy ? "送信中…" : isRegister ? "登録する" : "ログイン"}
          </button>
        </form>

        <div className="auth-switch">
          {isRegister ? "すでにアカウントをお持ちですか？" : "アカウントをお持ちでない方は"}
          <button
            type="button"
            className="btn--link"
            style={{ marginLeft: 8 }}
            onClick={() => {
              setMode(isRegister ? "login" : "register");
              setError(null);
            }}
          >
            {isRegister ? "ログインへ" : "新規登録へ"}
          </button>
        </div>
      </div>
    </div>
  );
}
