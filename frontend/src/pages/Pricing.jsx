import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import Logo from "../components/Logo.jsx";
import { useAuth } from "../contexts/AuthContext.jsx";
import { billingApi, errorMessage } from "../services/api.js";

const PLANS = [
  {
    id: "free",
    name: "Free",
    price: "¥0",
    unit: "月",
    perks: ["月 5 記事まで生成", "WordPress 連携", "30 日保存"],
    cta: "無料ではじめる",
    ctaTo: "/login",
    canCheckout: false,
  },
  {
    id: "standard",
    name: "Standard",
    price: "¥980",
    unit: "月",
    perks: ["月 50 記事", "90 日保存", "アフィリ自動挿入"],
    cta: "今すぐ始める",
    recommended: true,
    canCheckout: true,
  },
  {
    id: "pro",
    name: "Pro",
    price: "¥2,980",
    unit: "月",
    perks: [
      "月 200 記事",
      "保存無制限",
      "1 日 1 回 自動生成・投稿",
      "全機能を 1 ヶ月無料体験中",
    ],
    cta: "今すぐ始める",
    canCheckout: true,
  },
];

export default function Pricing() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [busy, setBusy] = useState(null);
  const [error, setError] = useState(
    params.get("checkout") === "cancel"
      ? "決済はキャンセルされました。別のプランをお選びいただけます。"
      : null
  );

  const handleCheckout = async (planId) => {
    setError(null);
    if (!user) {
      navigate(`/login?next=/pricing`);
      return;
    }
    setBusy(planId);
    try {
      const { url } = await billingApi.createCheckoutSession(planId);
      window.location.href = url;
    } catch (e) {
      setError(errorMessage(e, "Checkout の開始に失敗しました"));
      setBusy(null);
    }
  };

  return (
    <div className="lp">
      <header className="lp-nav">
        <Link to="/" aria-label="トップへ">
          <Logo />
        </Link>
        <nav className="lp-nav__links">
          <Link to="/">トップ</Link>
          {user ? (
            <Link to="/dashboard" className="btn btn--primary">
              ダッシュボード
            </Link>
          ) : (
            <Link to="/login" className="btn btn--primary">
              ログイン
            </Link>
          )}
        </nav>
      </header>

      <section className="lp-section">
        <h2 style={{ textAlign: "center" }}>料金プラン</h2>
        <p style={{ textAlign: "center", color: "var(--text-muted)" }}>
          新規登録から <strong>1 ヶ月間プロプランの全機能を無料</strong> でお試しいただけます。<br />
          終了後は Free プランに移行するので、課金が自動的に発生することはありません。
        </p>

        {error && (
          <div
            className="form-error"
            style={{ maxWidth: 720, margin: "16px auto" }}
          >
            {error}
          </div>
        )}

        <div className="lp-pricing">
          {PLANS.map((p) => (
            <div
              key={p.id}
              className={`lp-plan${p.recommended ? " is-recommended" : ""}`}
            >
              {p.recommended && <span className="lp-plan__ribbon">おすすめ</span>}
              <h3>{p.name}</h3>
              <div className="lp-plan__price">
                <strong>{p.price}</strong>
                <span> / {p.unit}</span>
              </div>
              <ul>
                {p.perks.map((x) => (
                  <li key={x}>✓ {x}</li>
                ))}
              </ul>
              {p.canCheckout ? (
                <button
                  className={`btn ${
                    p.recommended ? "btn--primary" : "btn--secondary"
                  }`}
                  onClick={() => handleCheckout(p.id)}
                  disabled={busy !== null}
                >
                  {busy === p.id ? "リダイレクト中…" : p.cta}
                </button>
              ) : (
                <Link
                  to={p.ctaTo}
                  className="btn btn--secondary"
                >
                  {p.cta}
                </Link>
              )}
            </div>
          ))}
        </div>

        <p
          style={{
            textAlign: "center",
            color: "var(--text-muted)",
            marginTop: 24,
            fontSize: "0.95em",
          }}
        >
          いつでも解約できます。クレジットカード決済は Stripe を利用し、当社では番号を保存しません。
        </p>
      </section>

      <footer className="lp-footer">
        <Logo />
        <nav className="lp-footer__links">
          <Link to="/legal">特定商取引法に基づく表記</Link>
          <Link to="/privacy">プライバシーポリシー</Link>
        </nav>
        <span>© {new Date().getFullYear()} Quickpost</span>
      </footer>
    </div>
  );
}
