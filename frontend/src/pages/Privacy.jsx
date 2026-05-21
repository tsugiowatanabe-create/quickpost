import { Link } from "react-router-dom";

import Logo from "../components/Logo.jsx";

export default function Privacy() {
  return (
    <div className="legal-shell">
      <header className="legal-nav">
        <Link to="/" aria-label="トップへ">
          <Logo />
        </Link>
        <nav>
          <Link to="/">トップ</Link>
          <Link to="/legal">特商法に基づく表記</Link>
          <Link to="/login" className="btn btn--primary">
            ログイン
          </Link>
        </nav>
      </header>

      <main className="legal-content">
        <h1>プライバシーポリシー</h1>
        <p className="muted-note">最終更新日: 2026 年 5 月 21 日</p>

        <p>
          Quickpost（以下「当サービス」といいます）は、当サービスをご利用いただくお客様（以下「ユーザー」といいます）の個人情報の重要性を認識し、個人情報の保護に関する法律およびその他関係法令を遵守し、適切に取り扱います。
        </p>

        <h2>1. 取得する情報</h2>
        <p>当サービスは、サービス提供のため以下の情報を取得することがあります。</p>
        <ul>
          <li>メールアドレス、パスワード（暗号化して保存）</li>
          <li>登録された WordPress サイトの URL・ユーザー名・アプリケーションパスワード（暗号化して保存）</li>
          <li>生成された記事のテーマ・本文・キーワード・設定情報</li>
          <li>クレジットカード情報（決済代行事業者 Stripe 経由。当サービスはカード番号を保持しません）</li>
          <li>サービスのアクセスログ、操作ログ、IP アドレス、ブラウザ情報</li>
        </ul>

        <h2>2. 利用目的</h2>
        <p>取得した情報は、以下の目的の範囲内で利用します。</p>
        <ul>
          <li>本人認証およびアカウントの管理</li>
          <li>AI 記事生成・WordPress 投稿などサービス機能の提供</li>
          <li>料金の請求および決済処理</li>
          <li>サービス改善のための分析、利用状況の集計</li>
          <li>規約違反・不正利用への対応</li>
          <li>お問い合わせへの返信・重要なお知らせの送信</li>
        </ul>

        <h2>3. 第三者提供について</h2>
        <p>
          法令に基づく場合を除き、ユーザーの個人情報を第三者に提供することはありません。
          ただし、以下の業務委託先に対し、業務遂行に必要な範囲で情報を提供することがあります。
        </p>
        <ul>
          <li>決済代行：Stripe, Inc.</li>
          <li>AI 文章生成：Anthropic PBC（Claude API）</li>
          <li>クラウドインフラ・データベース提供事業者</li>
        </ul>

        <h2>4. 安全管理</h2>
        <p>
          当サービスは、個人情報の漏えい、滅失または毀損の防止その他の個人情報の安全管理のために必要かつ適切な措置を講じます。
          パスワード等の秘匿情報は暗号化して保存し、通信は TLS により暗号化します。
        </p>

        <h2>5. Cookie について</h2>
        <p>
          当サービスでは、ログイン状態の維持などのために Cookie および類似技術を利用することがあります。
          ブラウザの設定により Cookie を無効化することができますが、その場合一部機能をご利用いただけない場合があります。
        </p>

        <h2>6. 開示・訂正・削除等の請求</h2>
        <p>
          ユーザーは、当サービスが保有する自己の個人情報について、開示・訂正・追加・削除・利用停止を請求することができます。
          マイページの「アカウント削除」ボタンよりアカウントを削除すると、ユーザー情報および生成記事を含む関連データはすべて削除されます。
        </p>

        <h2>7. お問い合わせ窓口</h2>
        <p>
          本ポリシーに関するお問い合わせは、以下までお願いいたします。
          <br />
          Email: <a href="mailto:support@example.com">support@example.com</a>
        </p>

        <h2>8. 改定</h2>
        <p>
          当サービスは、法令の改正やサービス内容の変更等に応じて、本ポリシーを随時改定することがあります。
          重要な変更がある場合は、サービス内またはメールにてご案内します。
        </p>

        <p className="muted-note" style={{ marginTop: 32 }}>
          ※ 本テンプレートは記入例です。正式公開前に必ず実際の事業者・連絡先・取扱い内容に書き換えてください。
        </p>
      </main>

      <footer className="lp-footer">
        <Logo />
        <span>© {new Date().getFullYear()} Quickpost</span>
      </footer>
    </div>
  );
}
