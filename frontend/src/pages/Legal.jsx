import { Link } from "react-router-dom";

import Logo from "../components/Logo.jsx";

export default function Legal() {
  return (
    <div className="legal-shell">
      <header className="legal-nav">
        <Link to="/" aria-label="トップへ">
          <Logo />
        </Link>
        <nav>
          <Link to="/">トップ</Link>
          <Link to="/privacy">プライバシーポリシー</Link>
          <Link to="/login" className="btn btn--primary">
            ログイン
          </Link>
        </nav>
      </header>

      <main className="legal-content">
        <h1>特定商取引法に基づく表記</h1>
        <p className="muted-note">最終更新日: 2026 年 5 月 21 日</p>

        <table className="legal-table">
          <tbody>
            <tr>
              <th>事業者名</th>
              <td>（運営者名を記載してください）</td>
            </tr>
            <tr>
              <th>運営責任者</th>
              <td>（代表者名を記載してください）</td>
            </tr>
            <tr>
              <th>所在地</th>
              <td>
                ご請求があった場合、遅滞なく開示いたします。
                <br />
                <small>
                  （※ 個人事業の場合は、購入希望者からの請求があれば、遅滞なく住所・電話番号を提供することで表示を省略できます）
                </small>
              </td>
            </tr>
            <tr>
              <th>連絡先</th>
              <td>
                Email: <a href="mailto:support@example.com">support@example.com</a>
                <br />
                電話番号: ご請求があった場合、遅滞なく開示いたします。
              </td>
            </tr>
            <tr>
              <th>販売価格</th>
              <td>
                各プランの月額料金（税込）は以下の通りです。
                <ul>
                  <li>Free プラン: 無料</li>
                  <li>Standard プラン: 月額 980 円</li>
                  <li>Pro プラン: 月額 2,980 円</li>
                </ul>
              </td>
            </tr>
            <tr>
              <th>商品代金以外の必要料金</th>
              <td>インターネット接続料金・通信料金等はお客様のご負担となります。</td>
            </tr>
            <tr>
              <th>お支払い方法</th>
              <td>クレジットカード決済（Stripe を利用）</td>
            </tr>
            <tr>
              <th>お支払い時期</th>
              <td>お申し込み時にご登録のクレジットカードへ毎月自動課金されます。</td>
            </tr>
            <tr>
              <th>サービス提供時期</th>
              <td>決済完了後、即時ご利用いただけます。</td>
            </tr>
            <tr>
              <th>解約方法</th>
              <td>
                マイページの「アカウント」タブ内「サブスクリプション解約」ボタンよりいつでも解約できます。
                <ul>
                  <li>
                    <strong>期末まで有効:</strong> 次回更新日まで現在のプランを利用でき、それ以降は自動で Free プランに移行します。
                  </li>
                  <li>
                    <strong>即時停止:</strong> その場で有料機能の利用を停止し、Free プランへ移行します。
                  </li>
                </ul>
              </td>
            </tr>
            <tr>
              <th>返金ポリシー</th>
              <td>
                サービスの性質上、決済後のお客様都合によるご返金は原則として承っておりません。
                ただし、当社の故意・重大な過失によりサービスをご利用いただけなかった場合には、個別にご対応いたします。
                ご請求は <a href="mailto:support@example.com">support@example.com</a> までご連絡ください。
              </td>
            </tr>
            <tr>
              <th>動作環境</th>
              <td>
                最新版の Google Chrome / Safari / Firefox / Microsoft Edge の利用を推奨します。
              </td>
            </tr>
          </tbody>
        </table>

        <p className="muted-note" style={{ marginTop: 32 }}>
          ※ 本テンプレートは記入例です。正式公開前に必ず実際の事業者情報・連絡先・所在地に書き換えてください。
        </p>
      </main>

      <footer className="lp-footer">
        <Logo />
        <span>© {new Date().getFullYear()} Quickpost</span>
      </footer>
    </div>
  );
}
