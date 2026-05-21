import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";

import CopyButtons from "../components/CopyButtons.jsx";
import {
  apiBaseUrl,
  articlesApi,
  downloadBlob,
  errorMessage,
  eyecatchApi,
  wpSitesApi,
} from "../services/api.js";

function formatDate(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("ja-JP", { dateStyle: "short", timeStyle: "short" });
}

export default function Articles() {
  const location = useLocation();
  const initialHighlight = location.state?.highlightId ?? null;

  const [items, setItems] = useState([]);
  const [sites, setSites] = useState([]);
  const [images, setImages] = useState([]);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const [expandedId, setExpandedId] = useState(initialHighlight);
  const [detail, setDetail] = useState(null);
  const [actionBusyId, setActionBusyId] = useState(null);
  const [exporting, setExporting] = useState(false);
  const [publishModal, setPublishModal] = useState(null); // { articleId, wp_site_id, eyecatch_mode, eyecatch_image_id }

  const refresh = () => {
    setLoading(true);
    Promise.all([
      articlesApi.list({ limit: 100 }),
      wpSitesApi.list(),
      eyecatchApi.list().catch(() => []),
    ])
      .then(([arts, ws, imgs]) => {
        setItems(arts);
        setSites(ws);
        setImages(imgs);
      })
      .catch((e) => setError(errorMessage(e)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    refresh();
  }, []);

  const onToggle = async (id) => {
    if (expandedId === id) {
      setExpandedId(null);
      setDetail(null);
      return;
    }
    setExpandedId(id);
    setDetail(null);
    try {
      const d = await articlesApi.get(id);
      setDetail(d);
    } catch (e) {
      setError(errorMessage(e));
    }
  };

  const openPublish = (id) => {
    const defaultSite = sites.find((s) => s.is_default) || sites[0];
    setPublishModal({
      articleId: id,
      wp_site_id: defaultSite?.id ?? null,
      eyecatch_mode: images.length > 0 ? "random" : "none",
      eyecatch_image_id: null,
    });
  };

  const submitPublish = async () => {
    if (!publishModal) return;
    if (
      publishModal.eyecatch_mode === "manual" &&
      !publishModal.eyecatch_image_id
    ) {
      setError("画像を選択してください");
      return;
    }
    const id = publishModal.articleId;
    setActionBusyId(id);
    setError(null);
    try {
      await articlesApi.publish(id, {
        wp_site_id: publishModal.wp_site_id,
        eyecatch_mode: publishModal.eyecatch_mode,
        eyecatch_image_id: publishModal.eyecatch_image_id,
      });
      setPublishModal(null);
      refresh();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setActionBusyId(null);
    }
  };

  const onDelete = async (id) => {
    if (!confirm("この記事を削除します。よろしいですか?")) return;
    setActionBusyId(id);
    setError(null);
    try {
      await articlesApi.remove(id);
      if (expandedId === id) {
        setExpandedId(null);
        setDetail(null);
      }
      refresh();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setActionBusyId(null);
    }
  };

  const onExport = async () => {
    setExporting(true);
    setError(null);
    try {
      const blob = await articlesApi.exportCsv();
      downloadBlob(blob, "quickpost_articles.csv");
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setExporting(false);
    }
  };

  const siteName = (id) => sites.find((s) => s.id === id)?.name ?? null;

  return (
    <>
      <div className="page-header">
        <h1>記事一覧</h1>
        <div style={{ display: "flex", gap: 8 }}>
          <button
            className="btn btn--secondary"
            onClick={onExport}
            disabled={exporting || items.length === 0}
          >
            {exporting ? "出力中…" : "CSV エクスポート"}
          </button>
          <button className="btn btn--secondary" onClick={refresh} disabled={loading}>
            再読み込み
          </button>
        </div>
      </div>

      {error && <div className="form-error">{error}</div>}

      {loading ? (
        <div className="card">読み込み中…</div>
      ) : items.length === 0 ? (
        <div className="card">まだ記事がありません。</div>
      ) : (
        <div className="list">
          {items.map((a) => (
            <div key={a.id}>
              <div
                className="list-row"
                style={initialHighlight === a.id ? { borderColor: "var(--primary)" } : null}
              >
                <div className="list-row__main">
                  <div className="list-row__title">{a.title}</div>
                  <div className="list-row__meta">
                    <span className={`badge badge--${a.status}`}>{a.status}</span>
                    {"  "}作成: {formatDate(a.created_at)} / 期限: {formatDate(a.expires_at)}
                    {a.genre && <> {" / "}ジャンル: {a.genre}</>}
                    {a.wordpress_post_id != null && <>{" / WP#"}{a.wordpress_post_id}</>}
                    {siteName(a.wp_site_id) && <> {" / "}site: {siteName(a.wp_site_id)}</>}
                  </div>
                </div>
                <div className="list-row__actions">
                  <CopyButtons articleId={a.id} />
                  <button className="btn btn--secondary" onClick={() => onToggle(a.id)}>
                    {expandedId === a.id ? "閉じる" : "詳細"}
                  </button>
                  {a.status !== "published" && (
                    <button
                      className="btn btn--primary"
                      onClick={() => openPublish(a.id)}
                      disabled={actionBusyId === a.id || sites.length === 0}
                      title={sites.length === 0 ? "先に WP サイトを登録してください" : ""}
                    >
                      {actionBusyId === a.id ? "..." : "WP公開"}
                    </button>
                  )}
                  <button
                    className="btn btn--danger"
                    onClick={() => onDelete(a.id)}
                    disabled={actionBusyId === a.id}
                  >
                    削除
                  </button>
                </div>
              </div>
              {expandedId === a.id && (
                <div className="article-detail">
                  {detail ? (
                    <>
                      <div style={{ marginBottom: 8 }}>
                        <CopyButtons articleId={a.id} />
                      </div>
                      {detail.meta_description && (
                        <p style={{ color: "var(--text-muted)", marginTop: 0 }}>
                          <strong>meta:</strong> {detail.meta_description}
                        </p>
                      )}
                      {detail.keywords && (
                        <p style={{ color: "var(--text-muted)" }}>
                          <strong>keywords:</strong> {detail.keywords}
                        </p>
                      )}
                      <pre>{detail.content}</pre>
                      {detail.wordpress_url && (
                        <p>
                          <a href={detail.wordpress_url} target="_blank" rel="noreferrer">
                            WordPress で開く →
                          </a>
                        </p>
                      )}
                    </>
                  ) : (
                    <p style={{ color: "var(--text-muted)", margin: 0 }}>読み込み中…</p>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {publishModal && (
        <div className="modal-backdrop" onClick={() => setPublishModal(null)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h2>WordPress に投稿</h2>

            {sites.length > 1 && (
              <div className="form-field">
                <label>投稿先サイト</label>
                <select
                  value={publishModal.wp_site_id ?? ""}
                  onChange={(e) =>
                    setPublishModal({
                      ...publishModal,
                      wp_site_id: e.target.value ? Number(e.target.value) : null,
                    })
                  }
                >
                  {sites.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                      {s.is_default ? " (既定)" : ""}
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div className="form-field">
              <label>アイキャッチ画像</label>
              <div className="eyecatch-mode-options">
                <label className="checkbox-line">
                  <input
                    type="radio"
                    name="eyecatch_mode"
                    value="random"
                    checked={publishModal.eyecatch_mode === "random"}
                    disabled={images.length === 0}
                    onChange={() =>
                      setPublishModal({
                        ...publishModal,
                        eyecatch_mode: "random",
                        eyecatch_image_id: null,
                      })
                    }
                  />
                  <span>
                    <strong>登録済み画像からランダム自動選択</strong>
                    <span className="muted-note" style={{ margin: 0 }}>
                      登録 {images.length} 枚から無作為に 1 枚
                    </span>
                  </span>
                </label>
                <label className="checkbox-line">
                  <input
                    type="radio"
                    name="eyecatch_mode"
                    value="manual"
                    checked={publishModal.eyecatch_mode === "manual"}
                    disabled={images.length === 0}
                    onChange={() =>
                      setPublishModal({
                        ...publishModal,
                        eyecatch_mode: "manual",
                        eyecatch_image_id:
                          publishModal.eyecatch_image_id || images[0]?.id || null,
                      })
                    }
                  />
                  <span>
                    <strong>登録済み画像から手動選択</strong>
                  </span>
                </label>
                <label className="checkbox-line">
                  <input
                    type="radio"
                    name="eyecatch_mode"
                    value="none"
                    checked={publishModal.eyecatch_mode === "none"}
                    onChange={() =>
                      setPublishModal({
                        ...publishModal,
                        eyecatch_mode: "none",
                        eyecatch_image_id: null,
                      })
                    }
                  />
                  <span>
                    <strong>画像なし</strong>
                  </span>
                </label>
              </div>
              {publishModal.eyecatch_mode === "manual" && images.length > 0 && (
                <div className="eyecatch-picker">
                  {images.map((img) => (
                    <button
                      key={img.id}
                      type="button"
                      className={
                        "eyecatch-picker__tile" +
                        (publishModal.eyecatch_image_id === img.id ? " is-selected" : "")
                      }
                      onClick={() =>
                        setPublishModal({ ...publishModal, eyecatch_image_id: img.id })
                      }
                    >
                      <img src={`${apiBaseUrl}${img.url}`} alt={img.original_name} />
                    </button>
                  ))}
                </div>
              )}
              {images.length === 0 && (
                <p className="muted-note">
                  画像が未登録です。設定画面の「アイキャッチ画像」タブから登録できます。
                </p>
              )}
            </div>

            <div style={{ display: "flex", gap: 8, justifyContent: "flex-end" }}>
              <button
                type="button"
                className="btn btn--secondary"
                onClick={() => setPublishModal(null)}
                disabled={actionBusyId === publishModal.articleId}
              >
                キャンセル
              </button>
              <button
                type="button"
                className="btn btn--primary"
                onClick={submitPublish}
                disabled={actionBusyId === publishModal.articleId}
              >
                {actionBusyId === publishModal.articleId ? "投稿中…" : "投稿する"}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
