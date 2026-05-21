import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { articlesApi, errorMessage } from "../services/api.js";

const PLAN_LABEL = { free: "無料", standard: "スタンダード", pro: "プロ" };

function formatDate(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("ja-JP", { dateStyle: "short", timeStyle: "short" });
}

export default function Dashboard() {
  const [quota, setQuota] = useState(null);
  const [recent, setRecent] = useState([]);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const [params] = useSearchParams();
  const checkoutSuccess = params.get("checkout") === "success";

  useEffect(() => {
    Promise.all([articlesApi.quota(), articlesApi.list({ limit: 5, offset: 0 })])
      .then(([q, list]) => {
        setQuota(q);
        setRecent(list);
      })
      .catch((e) => setError(errorMessage(e)))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="card">読み込み中…</div>;

  const inTrial = quota?.is_in_trial;
  const trialDays = quota?.trial_days_remaining;
  const endingSoon = quota?.is_trial_ending_soon;

  return (
    <>
      <div className="page-header">
        <h1>ダッシュボード</h1>
        <Link to="/generate" className="btn btn--primary">記事を生成する</Link>
      </div>

      {checkoutSuccess && (
        <div
          className="card"
          style={{
            background: "#e8f7ee",
            border: "1px solid #6cce8b",
            color: "#175a2c",
            marginBottom: 16,
          }}
        >
          ✅ ご登録ありがとうございます。プランの反映には数秒〜1 分ほどかかる場合があります。
        </div>
      )}

      {inTrial && (
        <div
          className="card"
          style={{
            background: endingSoon ? "#fff4e0" : "#eef1ff",
            border: `1px solid ${endingSoon ? "#f0b54a" : "#a8b2ff"}`,
            color: endingSoon ? "#7c2d12" : "inherit",
            marginBottom: 16,
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: 12,
            flexWrap: "wrap",
          }}
        >
          <div>
            <strong>
              {endingSoon
                ? `⚠ まもなくトライアル終了です（残り ${trialDays} 日）`
                : `🎉 トライアル期間：残り ${trialDays} 日 / 全機能をお試しください`}
            </strong>
            <div
              style={{
                color: endingSoon ? "#9a3412" : "var(--text-muted)",
                marginTop: 4,
              }}
            >
              {endingSoon
                ? "継続するにはプランを選択してください。終了後は無料プラン（月 5 記事）に自動移行します。"
                : "Pro と同じ全機能・月 20 記事まで、カード登録なしでお試しいただけます。"}
            </div>
          </div>
          <Link to="/pricing" className="btn btn--primary">
            プランを選択
          </Link>
        </div>
      )}

      {error && <div className="form-error">{error}</div>}

      {quota && (
        <div className="card-grid" style={{ marginBottom: 16 }}>
          <div className="card stat-card">
            <div className="label">現在のプラン</div>
            <div className="value">
              {PLAN_LABEL[quota.effective_plan || quota.plan] ||
                (quota.effective_plan || quota.plan)}
              {quota.is_in_trial && (
                <span
                  style={{
                    fontSize: "0.85rem",
                    marginLeft: 8,
                    color: "var(--accent)",
                  }}
                >
                  (トライアル中)
                </span>
              )}
            </div>
            <div className="sub">
              保存期間: {quota.retention_days ? `${quota.retention_days}日` : "無制限"}
            </div>
          </div>
          <div className="card stat-card">
            <div className="label">今月の利用</div>
            <div className="value">
              {quota.used} <span style={{ fontSize: "1rem", color: "var(--text-muted)" }}>/ {quota.limit}</span>
            </div>
            <div className="sub">残り {quota.remaining} 本</div>
          </div>
          <div className="card stat-card">
            <div className="label">直近の生成</div>
            <div className="value">{recent.length}</div>
            <div className="sub">最新 5 件</div>
          </div>
        </div>
      )}

      <div className="card">
        <h2>最近の記事</h2>
        {recent.length === 0 ? (
          <p style={{ color: "var(--text-muted)", margin: 0 }}>
            まだ記事がありません。<Link to="/generate">記事生成</Link> から始めましょう。
          </p>
        ) : (
          <div className="list">
            {recent.map((a) => (
              <div className="list-row" key={a.id}>
                <div className="list-row__main">
                  <div className="list-row__title">{a.title}</div>
                  <div className="list-row__meta">
                    <span className={`badge badge--${a.status}`}>{a.status}</span>
                    {"  "}作成: {formatDate(a.created_at)} / 期限: {formatDate(a.expires_at)}
                  </div>
                </div>
                <div className="list-row__actions">
                  <Link className="btn btn--secondary" to="/articles">一覧で見る</Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </>
  );
}
