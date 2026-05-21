import { useEffect, useState } from "react";

import { useAuth } from "../contexts/AuthContext.jsx";
import { adminApi, downloadBlob, errorMessage } from "../services/api.js";

function formatDate(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("ja-JP", { dateStyle: "short", timeStyle: "short" });
}

export default function Admin() {
  const { user: me } = useAuth();
  const [users, setUsers] = useState([]);
  const [stats, setStats] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);
  const [exporting, setExporting] = useState(false);

  const refresh = () => {
    setLoading(true);
    Promise.all([adminApi.listUsers({ limit: 100 }), adminApi.stats()])
      .then(([us, st]) => {
        setUsers(us);
        setStats(st);
      })
      .catch((e) => setError(errorMessage(e)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    refresh();
  }, []);

  const onPatch = async (id, patch) => {
    setBusyId(id);
    setError(null);
    try {
      const updated = await adminApi.updateUser(id, patch);
      setUsers((u) => u.map((x) => (x.id === id ? updated : x)));
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusyId(null);
    }
  };

  if (loading) return <div className="card">読み込み中…</div>;

  return (
    <>
      <div className="page-header">
        <h1>管理</h1>
        <div style={{ display: "flex", gap: 8 }}>
          <button
            className="btn btn--secondary"
            onClick={async () => {
              setExporting(true);
              setError(null);
              try {
                const blob = await adminApi.exportCsv();
                downloadBlob(blob, "quickpost_articles_admin.csv");
              } catch (e) {
                setError(errorMessage(e));
              } finally {
                setExporting(false);
              }
            }}
            disabled={exporting}
          >
            {exporting ? "出力中…" : "全記事 CSV エクスポート"}
          </button>
          <button className="btn btn--secondary" onClick={refresh}>再読み込み</button>
        </div>
      </div>

      {error && <div className="form-error">{error}</div>}

      {stats && (
        <div className="card-grid" style={{ marginBottom: 16 }}>
          <div className="card stat-card">
            <div className="label">総ユーザー数</div>
            <div className="value">{stats.total_users}</div>
          </div>
          <div className="card stat-card">
            <div className="label">総記事数</div>
            <div className="value">{stats.total_articles}</div>
          </div>
          <div className="card stat-card">
            <div className="label">プラン内訳</div>
            <div style={{ fontSize: "0.95rem", lineHeight: 1.8 }}>
              無料: {stats.users_by_plan.free}<br />
              スタンダード: {stats.users_by_plan.standard}<br />
              プロ: {stats.users_by_plan.pro}
            </div>
          </div>
        </div>
      )}

      <div className="card">
        <h2>ユーザー一覧</h2>
        <div style={{ overflowX: "auto" }}>
          <table className="admin-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Email</th>
                <th>プラン</th>
                <th>有効</th>
                <th>管理者</th>
                <th>登録日</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => {
                const isMe = u.id === me?.id;
                return (
                  <tr key={u.id}>
                    <td>{u.id}</td>
                    <td>{u.email}{isMe && " (自分)"}</td>
                    <td>
                      <select
                        value={u.plan}
                        disabled={busyId === u.id}
                        onChange={(e) => onPatch(u.id, { plan: e.target.value })}
                      >
                        <option value="free">無料</option>
                        <option value="standard">スタンダード</option>
                        <option value="pro">プロ</option>
                      </select>
                    </td>
                    <td>
                      <input
                        type="checkbox"
                        checked={u.is_active}
                        disabled={busyId === u.id}
                        onChange={(e) => onPatch(u.id, { is_active: e.target.checked })}
                      />
                    </td>
                    <td>
                      <input
                        type="checkbox"
                        checked={u.is_admin}
                        disabled={busyId === u.id || isMe}
                        title={isMe ? "自分の管理者権限は外せません" : ""}
                        onChange={(e) => onPatch(u.id, { is_admin: e.target.checked })}
                      />
                    </td>
                    <td>{formatDate(u.created_at)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
