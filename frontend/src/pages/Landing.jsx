import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import Logo from "../components/Logo.jsx";
import { useAuth } from "../contexts/AuthContext.jsx";

const STEPS = [
  {
    no: "STEP 1",
    title: "テーマとキーワードを入力",
    body: "所要 10 秒。書きたいテーマと狙うキーワードを入れるだけ。",
  },
  {
    no: "STEP 2",
    title: "AI が記事・SEO・アフィリエイトを自動生成",
    body: "Claude が SEO 構造の本文を作成。アフィリンクも自動挿入。",
  },
  {
    no: "STEP 3",
    title: "WordPress にワンクリックで投稿完了",
    body: "アイキャッチ付きで、登録した WordPress にそのまま公開。",
  },
];

const FEATURES = [
  {
    icon: "🤖",
    title: "AI 記事自動生成",
    body: "14 種類のペルソナに対応。文体・読者層に合わせて Claude が記事を書きます。",
  },
  {
    icon: "🌐",
    title: "WordPress 直接投稿",
    body: "登録した WordPress サイトへ、ワンクリックで下書き / 公開できます。",
  },
  {
    icon: "🔗",
    title: "アフィリエイト自動挿入",
    body: "登録しておいたアフィリ広告を、文脈に合わせて記事中に自動配置。",
  },
  {
    icon: "🎯",
    title: "SEO・AEO 対策",
    body: "見出し構成・FAQ 構造・キーワード密度を最適化。AI 検索にも強い設計。",
  },
];

const PLANS = [
  {
    name: "Free",
    price: "¥0",
    unit: "月",
    perks: ["月 5 記事まで生成", "基本機能のみ"],
    cta: "まず試してみる",
  },
  {
    name: "Standard",
    price: "¥980",
    unit: "月",
    perks: [
      "月 50 記事まで生成",
      "保存期間 90 日",
      "アフィリエイト自動挿入",
    ],
    cta: "Standard を選ぶ",
    recommended: true,
  },
  {
    name: "Pro",
    price: "¥2,980",
    unit: "月",
    perks: [
      "月 200 記事まで生成",
      "保存無制限",
      "毎日 1 回 自動生成・投稿",
    ],
    cta: "Pro を選ぶ",
  },
];

const FAQ = [
  {
    q: "クレジットカードは必要ですか？",
    a: "初回 1 ヶ月は完全に不要です。メールアドレスだけで登録でき、トライアル中に課金が発生することはありません。",
  },
  {
    q: "1 ヶ月後はどうなりますか？",
    a: "月 5 記事まで使える無料プランに自動移行します。続けて多く書きたい場合は、その時にプランを選んで課金してください。",
  },
  {
    q: "WordPress がなくても使えますか？",
    a: "はい、記事生成だけのご利用も可能です。生成された記事は Markdown / HTML としてコピーして他媒体に貼り付けできます。",
  },
  {
    q: "解約はできますか？",
    a: "いつでも可能です。日割り精算には対応しておらず、解約後は次の更新日まで現プランが有効です。",
  },
  {
    q: "記事の品質はどうですか？",
    a: "Claude AI が生成します。14 種類のペルソナ・SEO / AEO ブースト・文字数や口調の設定で、記事の品質を細かく調整できます。",
  },
];

function FaqItem({ q, a }) {
  const [open, setOpen] = useState(false);
  return (
    <div className={`lp-faq__item${open ? " is-open" : ""}`}>
      <button
        type="button"
        className="lp-faq__q"
        onClick={() => setOpen((v) => !v)}
      >
        <span>{q}</span>
        <span className="lp-faq__caret">{open ? "−" : "+"}</span>
      </button>
      {open && <div className="lp-faq__a">{a}</div>}
    </div>
  );
}

export default function Landing() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const onCta = () => {
    if (user) navigate("/dashboard");
    else navigate("/login");
  };

  return (
    <div className="lp">
      <header className="lp-nav">
        <Logo />
        <nav className="lp-nav__links">
          <a href="#steps">使い方</a>
          <a href="#features">機能</a>
          <a href="#pricing">料金</a>
          <a href="#faq">FAQ</a>
          {user ? (
            <Link to="/dashboard" className="btn btn--primary">
              ダッシュボード
            </Link>
          ) : (
            <>
              <Link to="/login">ログイン</Link>
              <Link to="/login" className="btn btn--primary">
                無料ではじめる
              </Link>
            </>
          )}
        </nav>
      </header>

      <section className="lp-hero">
        <div className="lp-hero__inner">
          <span className="lp-hero__badge">
            🎉 初回登録で 20 記事 ＋ 全機能を 1 ヶ月無料
          </span>
          <h1>
            AI が記事を書いて、
            <br />
            <span className="lp-grad">WordPress に投稿まで。</span>
          </h1>
          <p>
            キーワードを入れるだけ。SEO 対策・アフィリエイト挿入・自動投稿まで全部おまかせ。
          </p>
          <div className="lp-hero__cta">
            <button className="btn btn--primary btn--lg" onClick={onCta}>
              {user ? "ダッシュボードへ" : "まず無料で試してみる"}
            </button>
          </div>
          <div className="lp-hero__notes lp-hero__notes--strong">
            <span>💳 クレジットカード不要</span>
            <span>⏱ 登録 1 分</span>
            <span>✋ いつでも解約 OK</span>
          </div>
        </div>
      </section>

      <section id="steps" className="lp-section">
        <h2>たった 3 ステップ</h2>
        <div className="lp-steps">
          {STEPS.map((s, i) => (
            <div className="lp-step" key={s.no}>
              <div className="lp-step__no">{s.no}</div>
              <h3>{s.title}</h3>
              <p>{s.body}</p>
              {i < STEPS.length - 1 && <div className="lp-step__arrow">→</div>}
            </div>
          ))}
        </div>
      </section>

      <section id="features" className="lp-section lp-section--alt">
        <h2>Quickpost ができること</h2>
        <div className="lp-features lp-features--4">
          {FEATURES.map((f) => (
            <div className="lp-feature" key={f.title}>
              <div className="lp-feature__icon">{f.icon}</div>
              <h3>{f.title}</h3>
              <p>{f.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="pricing" className="lp-section">
        <div className="lp-trial-banner">
          <strong>🎁 登録するだけで 1 ヶ月分（¥2,980 相当）がまるごと無料</strong>
          <span>
            最初の 30 日間は Pro と同じ全機能・20 記事を、カード登録なしでお試しいただけます。
          </span>
        </div>
        <h2>シンプルな 3 プラン</h2>
        <div className="lp-pricing">
          {PLANS.map((p) => (
            <div
              key={p.name}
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
              <button
                className={`btn ${p.recommended ? "btn--primary" : "btn--secondary"}`}
                onClick={onCta}
              >
                {p.cta}
              </button>
            </div>
          ))}
        </div>
      </section>

      <section id="faq" className="lp-section lp-section--alt">
        <h2>よくあるご質問</h2>
        <div className="lp-faq">
          {FAQ.map((item) => (
            <FaqItem key={item.q} q={item.q} a={item.a} />
          ))}
        </div>
      </section>

      <section className="lp-section lp-cta-band">
        <h2>今すぐ無料で始める</h2>
        <p>クレジットカード不要・登録 1 分・いつでも解約可能</p>
        <button className="btn btn--primary btn--lg" onClick={onCta}>
          {user ? "ダッシュボードへ" : "🎉 無料で試してみる"}
        </button>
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
