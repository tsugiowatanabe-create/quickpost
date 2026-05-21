import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useAuth } from "../contexts/AuthContext.jsx";
import {
  accountApi,
  apiBaseUrl,
  errorMessage,
  eyecatchApi,
  settingsApi,
  tokenStore,
  wpSitesApi,
} from "../services/api.js";

const AFFILIATE_SLOT_COUNT = 10;
const WP_SITE_MAX = 5;
const EYECATCH_MAX = 5;
const EYECATCH_MAX_BYTES = 2 * 1024 * 1024;
const EYECATCH_TOTAL_MAX_BYTES = 10 * 1024 * 1024;
const PLACEMENT_LABELS = {
  header: "記事冒頭",
  inline: "本文中",
  footer: "記事末尾",
};

const TONE_OPTIONS = [
  { value: "desumasu", label: "ですます調" },
  { value: "dearu", label: "である調" },
  { value: "gal", label: "ギャル風" },
  { value: "male_student", label: "男子大学生風" },
  { value: "female_student", label: "女子大生風" },
  { value: "housewife", label: "主婦目線" },
  { value: "senior", label: "シニア向け" },
  { value: "genz", label: "Z世代" },
  { value: "business", label: "ビジネスパーソン" },
  { value: "science_male", label: "理系男子" },
  { value: "science_female", label: "理系女子" },
  { value: "outdoor", label: "アウトドア好き" },
  { value: "minimalist", label: "ミニマリスト" },
  { value: "mom", label: "子育てママ" },
];

const GENRE_OPTIONS = [
  "ライフスタイル",
  "ビジネス",
  "ガジェット",
  "投資・お金",
  "子育て",
  "健康・ダイエット",
  "美容",
  "料理・グルメ",
  "旅行",
  "ファッション",
  "エンタメ",
  "教育・学習",
  "テクノロジー",
  "副業",
];

const HOUR_OPTIONS = Array.from({ length: 24 }, (_, i) => i);

const emptyAffiliateSlot = () => ({ label: "", code: "", placement: "inline" });
const emptyLinkRule = () => ({ keyword: "", url: "" });

const padAffiliateSlots = (slots) => {
  const arr = Array.isArray(slots) ? [...slots] : [];
  while (arr.length < AFFILIATE_SLOT_COUNT) arr.push(emptyAffiliateSlot());
  return arr.slice(0, AFFILIATE_SLOT_COUNT);
};

const SECTIONS = [
  { id: "wordpress", label: "WordPress 連携" },
  { id: "defaults", label: "記事生成のデフォルト" },
  { id: "affiliate", label: "アフィリエイト" },
  { id: "templates", label: "定型文" },
  { id: "internal", label: "内部リンク" },
  { id: "eyecatch", label: "アイキャッチ画像" },
  { id: "account", label: "アカウント" },
];

const PLAN_LABEL_MAP = { free: "Free", standard: "Standard", pro: "Pro" };

function fmtDate(iso) {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleDateString("ja-JP", {
      year: "numeric",
      month: "long",
      day: "numeric",
    });
  } catch {
    return String(iso);
  }
}

function AccountPanel() {
  const { user, logout, refresh } = useAuth();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(null); // 'cancel-end' | 'cancel-now' | 'delete'
  const [error, setError] = useState(null);
  const [info, setInfo] = useState(null);
  const [showCancelDialog, setShowCancelDialog] = useState(false);
  const [cancelMode, setCancelMode] = useState("end_of_period");
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);
  const [deleteConfirmText, setDeleteConfirmText] = useState("");

  const hasSubscription = !!user?.has_stripe_subscription;
  const alreadyCanceling = !!user?.subscription_cancel_at_period_end;

  const submitCancel = async () => {
    setError(null);
    setInfo(null);
    setBusy(cancelMode === "immediate" ? "cancel-now" : "cancel-end");
    try {
      const r = await accountApi.cancelSubscription(cancelMode);
      await refresh();
      setShowCancelDialog(false);
      setInfo(
        r.mode === "immediate"
          ? "サブスクリプションを即時停止しました。Free プランに移行しています。"
          : `サブスクリプションは ${fmtDate(r.current_period_end)} まで有効です。期末に自動で Free プランへ移行します。`
      );
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(null);
    }
  };

  const submitDelete = async () => {
    setError(null);
    setInfo(null);
    setBusy("delete");
    try {
      await accountApi.deleteAccount();
      tokenStore.clear();
      logout();
      navigate("/", { replace: true });
    } catch (e) {
      setError(errorMessage(e));
      setBusy(null);
    }
  };

  return (
    <div className="card">
      <h2>アカウント</h2>
      <p className="muted-note">
        ご登録メールアドレス: <strong>{user?.email}</strong>
        <br />
        現在のプラン: <strong>{PLAN_LABEL_MAP[user?.plan] || user?.plan}</strong>
        {hasSubscription && (
          <>
            <br />
            次回更新日:{" "}
            <strong>{fmtDate(user?.subscription_current_period_end)}</strong>
            {alreadyCanceling && (
              <span className="badge badge--draft" style={{ marginLeft: 8 }}>
                解約予約済み
              </span>
            )}
          </>
        )}
      </p>

      {error && <div className="form-error">{error}</div>}
      {info && <div className="form-success">{info}</div>}

      <h3 className="muted-heading">サブスクリプション解約</h3>
      <p className="muted-note">
        いつでも解約できます。「期末まで有効」を選ぶと次回更新日まで現プランの機能を使い続けられ、それ以降は自動で Free プランに移行します。
        「即時停止」を選ぶとその場で有料機能の利用を停止します。
      </p>
      <div className="account-actions">
        <button
          type="button"
          className="btn btn--danger"
          disabled={!hasSubscription || !!busy || alreadyCanceling}
          onClick={() => {
            setCancelMode("end_of_period");
            setShowCancelDialog(true);
          }}
        >
          サブスクリプション解約
        </button>
        {!hasSubscription && (
          <span className="muted-note" style={{ alignSelf: "center" }}>
            有効なサブスクリプションがありません
          </span>
        )}
      </div>

      <h3 className="muted-heading" style={{ marginTop: 32 }}>
        アカウント削除
      </h3>
      <p className="muted-note">
        アカウントを削除すると、登録メールアドレス・生成済み記事・WordPress 連携情報・アイキャッチ画像など、
        <strong>すべてのデータが完全に削除され復元できません</strong>。
        サブスクリプションが有効な場合は同時に解約されます。
      </p>
      <div className="account-actions">
        <button
          type="button"
          className="btn btn--danger"
          disabled={!!busy}
          onClick={() => {
            setDeleteConfirmText("");
            setShowDeleteDialog(true);
          }}
        >
          アカウントを削除
        </button>
      </div>

      {showCancelDialog && (
        <div
          className="modal-backdrop"
          onClick={() => !busy && setShowCancelDialog(false)}
        >
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h2>サブスクリプション解約</h2>
            <p className="muted-note">解約方法を選択してください。</p>
            <label className="checkbox-line" style={{ marginBottom: 8 }}>
              <input
                type="radio"
                name="cancel_mode"
                value="end_of_period"
                checked={cancelMode === "end_of_period"}
                onChange={() => setCancelMode("end_of_period")}
              />
              <span>
                <strong>期末まで有効</strong>
                <span className="muted-note" style={{ margin: 0 }}>
                  次回更新日 ({fmtDate(user?.subscription_current_period_end)}) まで現在のプランを使い、その後 Free プランに移行します。
                </span>
              </span>
            </label>
            <label className="checkbox-line">
              <input
                type="radio"
                name="cancel_mode"
                value="immediate"
                checked={cancelMode === "immediate"}
                onChange={() => setCancelMode("immediate")}
              />
              <span>
                <strong>即時停止</strong>
                <span className="muted-note" style={{ margin: 0 }}>
                  いますぐ有料機能の利用を停止し、Free プランへ移行します。日割り返金はありません。
                </span>
              </span>
            </label>
            <div className="modal__actions">
              <button
                type="button"
                className="btn btn--secondary"
                onClick={() => setShowCancelDialog(false)}
                disabled={!!busy}
              >
                キャンセル
              </button>
              <button
                type="button"
                className="btn btn--danger"
                onClick={submitCancel}
                disabled={!!busy}
              >
                {busy ? "処理中…" : "解約する"}
              </button>
            </div>
          </div>
        </div>
      )}

      {showDeleteDialog && (
        <div
          className="modal-backdrop"
          onClick={() => !busy && setShowDeleteDialog(false)}
        >
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h2>アカウントを削除しますか？</h2>
            <p>
              この操作は<strong>取り消せません</strong>。
              アカウントに紐づくすべての記事・設定・連携情報を完全に削除します。
            </p>
            <div className="form-field">
              <label htmlFor="delete_confirm">
                確認のため <code>DELETE</code> と入力してください
              </label>
              <input
                id="delete_confirm"
                type="text"
                value={deleteConfirmText}
                onChange={(e) => setDeleteConfirmText(e.target.value)}
                autoComplete="off"
              />
            </div>
            <div className="modal__actions">
              <button
                type="button"
                className="btn btn--secondary"
                onClick={() => setShowDeleteDialog(false)}
                disabled={!!busy}
              >
                キャンセル
              </button>
              <button
                type="button"
                className="btn btn--danger"
                onClick={submitDelete}
                disabled={!!busy || deleteConfirmText !== "DELETE"}
              >
                {busy === "delete" ? "削除中…" : "完全に削除する"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function fmtBytes(n) {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / 1024 / 1024).toFixed(2)} MB`;
}

function WpSitesPanel() {
  const [sites, setSites] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [info, setInfo] = useState(null);
  const [busyId, setBusyId] = useState(null);
  const [editing, setEditing] = useState(null); // {__new} or existing site

  const refresh = () => {
    setLoading(true);
    wpSitesApi
      .list()
      .then(setSites)
      .catch((e) => setError(errorMessage(e)))
      .finally(() => setLoading(false));
  };
  useEffect(() => {
    refresh();
  }, []);

  const openAdd = () => {
    setEditing({
      __new: true,
      name: "",
      site_url: "",
      username: "",
      password: "",
      is_default: sites.length === 0,
    });
  };

  const openEdit = (s) => {
    setEditing({ ...s, password: "" });
  };

  const close = () => setEditing(null);

  const submit = async () => {
    setError(null);
    setInfo(null);
    if (!editing) return;
    setBusyId("save");
    try {
      const payload = {
        name: editing.name,
        site_url: editing.site_url,
        username: editing.username,
        is_default: !!editing.is_default,
      };
      if (editing.password) payload.password = editing.password;
      if (editing.__new) {
        if (!editing.password) {
          throw new Error("アプリケーションパスワードを入力してください");
        }
        await wpSitesApi.create(payload);
      } else {
        await wpSitesApi.update(editing.id, payload);
      }
      close();
      refresh();
      setInfo("保存しました");
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusyId(null);
    }
  };

  const remove = async (id) => {
    if (!confirm("このサイトを削除します。よろしいですか?")) return;
    setBusyId(id);
    setError(null);
    try {
      await wpSitesApi.remove(id);
      refresh();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusyId(null);
    }
  };

  const verify = async (id) => {
    setBusyId(`v-${id}`);
    setError(null);
    setInfo(null);
    try {
      const r = await wpSitesApi.verify(id);
      setInfo(r.ok ? "接続できました" : "接続できませんでした");
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="card">
      <h2>
        WordPress 連携{" "}
        <span className="muted-note">
          ({sites.length} / {WP_SITE_MAX} サイト)
        </span>
      </h2>
      <p className="muted-note">
        1 アカウントで最大 {WP_SITE_MAX} サイトまで登録できます。記事生成・予約投稿時に投稿先を選択できます。
      </p>

      {error && <div className="form-error">{error}</div>}
      {info && <div className="form-success">{info}</div>}

      {loading ? (
        <p className="muted-note">読み込み中…</p>
      ) : (
        <div className="list" style={{ marginBottom: 12 }}>
          {sites.length === 0 && (
            <p className="muted-note">まだサイトが登録されていません。</p>
          )}
          {sites.map((s) => (
            <div key={s.id} className="list-row">
              <div className="list-row__main">
                <div className="list-row__title">
                  {s.name}
                  {s.is_default && (
                    <span className="badge badge--published" style={{ marginLeft: 8 }}>
                      既定
                    </span>
                  )}
                </div>
                <div className="list-row__meta">
                  {s.site_url} / user: {s.username}
                </div>
              </div>
              <div className="list-row__actions">
                <button
                  type="button"
                  className="btn btn--secondary"
                  onClick={() => verify(s.id)}
                  disabled={busyId === `v-${s.id}`}
                >
                  {busyId === `v-${s.id}` ? "..." : "疎通確認"}
                </button>
                <button
                  type="button"
                  className="btn btn--secondary"
                  onClick={() => openEdit(s)}
                >
                  編集
                </button>
                <button
                  type="button"
                  className="btn btn--danger"
                  onClick={() => remove(s.id)}
                  disabled={busyId === s.id}
                >
                  削除
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <button
        type="button"
        className="btn btn--primary"
        onClick={openAdd}
        disabled={sites.length >= WP_SITE_MAX}
      >
        ＋ サイトを追加
      </button>

      {editing && (
        <div className="modal-backdrop" onClick={close}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h2>{editing.__new ? "サイトを追加" : "サイトを編集"}</h2>
            <div className="form-field">
              <label>サイト名 (管理用)</label>
              <input
                type="text"
                maxLength={100}
                value={editing.name}
                onChange={(e) => setEditing({ ...editing, name: e.target.value })}
                placeholder="例: メインブログ"
              />
            </div>
            <div className="form-field">
              <label>サイト URL</label>
              <input
                type="url"
                value={editing.site_url}
                onChange={(e) =>
                  setEditing({ ...editing, site_url: e.target.value })
                }
                placeholder="https://example.com"
              />
            </div>
            <div className="form-row">
              <div className="form-field">
                <label>ユーザー名</label>
                <input
                  type="text"
                  value={editing.username}
                  onChange={(e) =>
                    setEditing({ ...editing, username: e.target.value })
                  }
                />
              </div>
              <div className="form-field">
                <label>
                  アプリケーションパスワード
                  {!editing.__new && " (空欄なら据え置き)"}
                </label>
                <input
                  type="password"
                  autoComplete="new-password"
                  value={editing.password || ""}
                  onChange={(e) =>
                    setEditing({ ...editing, password: e.target.value })
                  }
                />
              </div>
            </div>
            <label className="checkbox-line">
              <input
                type="checkbox"
                checked={!!editing.is_default}
                onChange={(e) =>
                  setEditing({ ...editing, is_default: e.target.checked })
                }
              />
              <span>このサイトを既定にする</span>
            </label>
            <div style={{ display: "flex", gap: 8, justifyContent: "flex-end", marginTop: 12 }}>
              <button type="button" className="btn btn--secondary" onClick={close}>
                キャンセル
              </button>
              <button
                type="button"
                className="btn btn--primary"
                onClick={submit}
                disabled={busyId === "save"}
              >
                {busyId === "save" ? "保存中…" : "保存"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function EyecatchPanel() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null);
  const [info, setInfo] = useState(null);
  const [defaultMode, setDefaultMode] = useState("random");
  const [savingMode, setSavingMode] = useState(false);

  const refresh = () => {
    setLoading(true);
    Promise.all([eyecatchApi.list(), settingsApi.read()])
      .then(([list, s]) => {
        setItems(list);
        setDefaultMode(s.default_eyecatch_mode || "random");
      })
      .catch((e) => setError(errorMessage(e)))
      .finally(() => setLoading(false));
  };
  useEffect(() => {
    refresh();
  }, []);

  const saveDefaultMode = async (mode) => {
    setSavingMode(true);
    setError(null);
    setInfo(null);
    try {
      await settingsApi.update({ default_eyecatch_mode: mode });
      setDefaultMode(mode);
      setInfo("自動投稿時のアイキャッチ設定を保存しました");
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setSavingMode(false);
    }
  };

  const totalBytes = items.reduce((acc, i) => acc + i.byte_size, 0);

  const onSelect = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    if (file.size > EYECATCH_MAX_BYTES) {
      setError("1 枚あたり 2MB 以下にしてください");
      return;
    }
    if (totalBytes + file.size > EYECATCH_TOTAL_MAX_BYTES) {
      setError("合計 10MB を超えます");
      return;
    }
    setUploading(true);
    setError(null);
    try {
      await eyecatchApi.upload(file);
      refresh();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setUploading(false);
    }
  };

  const remove = async (id) => {
    if (!confirm("この画像を削除します。よろしいですか?")) return;
    setError(null);
    try {
      await eyecatchApi.remove(id);
      refresh();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  return (
    <div className="card">
      <h2>
        アイキャッチ画像{" "}
        <span className="muted-note">
          ({items.length} / {EYECATCH_MAX} 枚 / 使用 {fmtBytes(totalBytes)} / 上限 10 MB)
        </span>
      </h2>
      <p className="muted-note">
        最大 5 枚 (1 枚 2 MB 以下、合計 10 MB 以下) まで登録できます。
        WordPress 投稿時に「ランダム自動 / 手動選択 / 画像なし」の 3 択から選べます。
        画像が未登録の場合は画像なしで投稿します。
      </p>
      {error && <div className="form-error">{error}</div>}
      {info && <div className="form-success">{info}</div>}

      <div className="affiliate-mode-block" style={{ marginTop: 0 }}>
        <strong>自動投稿時の既定モード</strong>
        <p className="muted-note" style={{ marginTop: 4 }}>
          日次自動投稿・カレンダー予約投稿で使われるアイキャッチの選び方を設定します。
          (個別の WP 公開時は投稿ダイアログで毎回選択できます)
        </p>
        <div className="affiliate-mode-options">
          <label className="checkbox-line">
            <input
              type="radio"
              name="default_eyecatch_mode"
              value="random"
              checked={defaultMode === "random"}
              disabled={savingMode}
              onChange={() => saveDefaultMode("random")}
            />
            <span>
              <strong>ランダム自動選択</strong>
              <span className="muted-note" style={{ margin: 0 }}>
                登録画像から無作為に 1 枚
              </span>
            </span>
          </label>
          <label className="checkbox-line">
            <input
              type="radio"
              name="default_eyecatch_mode"
              value="none"
              checked={defaultMode === "none"}
              disabled={savingMode}
              onChange={() => saveDefaultMode("none")}
            />
            <span>
              <strong>画像なし</strong>
            </span>
          </label>
        </div>
      </div>

      <label className="btn btn--primary" style={{ display: "inline-flex" }}>
        {uploading ? "アップロード中…" : "＋ 画像を追加"}
        <input
          type="file"
          accept="image/png,image/jpeg,image/webp,image/gif"
          onChange={onSelect}
          disabled={uploading || items.length >= EYECATCH_MAX}
          style={{ display: "none" }}
        />
      </label>

      {loading ? (
        <p className="muted-note" style={{ marginTop: 12 }}>読み込み中…</p>
      ) : (
        <div className="eyecatch-grid">
          {items.map((img) => (
            <div key={img.id} className="eyecatch-tile">
              <img src={`${apiBaseUrl}${img.url}`} alt={img.original_name} />
              <div className="eyecatch-tile__meta">
                <div title={img.original_name}>{img.original_name}</div>
                <small>{fmtBytes(img.byte_size)}</small>
              </div>
              <button
                type="button"
                className="btn btn--danger"
                onClick={() => remove(img.id)}
              >
                削除
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function Settings() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [activeSection, setActiveSection] = useState("wordpress");
  const [convertingHeader, setConvertingHeader] = useState(false);
  const [convertingFooter, setConvertingFooter] = useState(false);

  const [form, setForm] = useState({
    default_tone: "desumasu",
    default_word_count: 1500,
    default_language: "ja",
    auto_publish: false,
    news_trends_enabled: false,
    affiliate_slots: padAffiliateSlots([]),
    affiliate_insert_mode: "related",
    affiliate_insert_probability: 100,
    header_template: "",
    footer_template: "",
    internal_link_enabled: false,
    internal_link_max: 3,
    internal_link_rules: [],
    fixed_prompt_instructions: "",
    random_genres: [],
    random_tones: [],
    auto_post_hour: 3,
    default_auto_publish: false,
    default_use_trending: false,
    avoid_duplicate_topics: true,
  });

  useEffect(() => {
    settingsApi
      .read()
      .then((s) => {
        setData(s);
        setForm({
          default_tone: s.default_tone,
          default_word_count: s.default_word_count,
          default_language: s.default_language,
          auto_publish: s.auto_publish,
          news_trends_enabled: !!s.news_trends_enabled,
          affiliate_slots: padAffiliateSlots(s.affiliate_slots),
          affiliate_insert_mode: s.affiliate_insert_mode || "related",
          affiliate_insert_probability: s.affiliate_insert_probability ?? 100,
          header_template: s.header_template || "",
          footer_template: s.footer_template || "",
          internal_link_enabled: !!s.internal_link_enabled,
          internal_link_max: s.internal_link_max ?? 3,
          internal_link_rules: Array.isArray(s.internal_link_rules)
            ? s.internal_link_rules
            : [],
          fixed_prompt_instructions: s.fixed_prompt_instructions || "",
          random_genres: Array.isArray(s.random_genres) ? s.random_genres : [],
          random_tones: Array.isArray(s.random_tones) ? s.random_tones : [],
          auto_post_hour:
            typeof s.auto_post_hour === "number" ? s.auto_post_hour : 3,
          default_auto_publish: !!s.default_auto_publish,
          default_use_trending: !!s.default_use_trending,
          avoid_duplicate_topics:
            s.avoid_duplicate_topics === undefined
              ? true
              : !!s.avoid_duplicate_topics,
        });
      })
      .catch((e) => setError(errorMessage(e)))
      .finally(() => setLoading(false));
  }, []);

  const setField = (key, value) => setForm((prev) => ({ ...prev, [key]: value }));
  const onChange = (key) => (e) => {
    const v = e.target.type === "checkbox" ? e.target.checked : e.target.value;
    setField(key, v);
  };

  const updateAffiliate = (index, key, value) => {
    setForm((prev) => {
      const next = prev.affiliate_slots.map((slot, i) =>
        i === index ? { ...slot, [key]: value } : slot
      );
      return { ...prev, affiliate_slots: next };
    });
  };
  const clearAffiliate = (index) => {
    setForm((prev) => ({
      ...prev,
      affiliate_slots: prev.affiliate_slots.map((slot, i) =>
        i === index ? emptyAffiliateSlot() : slot
      ),
    }));
  };
  const updateLinkRule = (index, key, value) => {
    setForm((prev) => {
      const next = prev.internal_link_rules.map((rule, i) =>
        i === index ? { ...rule, [key]: value } : rule
      );
      return { ...prev, internal_link_rules: next };
    });
  };
  const addLinkRule = () => {
    setForm((prev) => {
      if (prev.internal_link_rules.length >= 50) return prev;
      return {
        ...prev,
        internal_link_rules: [...prev.internal_link_rules, emptyLinkRule()],
      };
    });
  };
  const removeLinkRule = (index) => {
    setForm((prev) => ({
      ...prev,
      internal_link_rules: prev.internal_link_rules.filter((_, i) => i !== index),
    }));
  };

  const toggleArrayValue = (key, value) => {
    setForm((prev) => {
      const set = new Set(prev[key] || []);
      if (set.has(value)) set.delete(value);
      else set.add(value);
      return { ...prev, [key]: Array.from(set) };
    });
  };

  const filledAffiliates = useMemo(
    () =>
      form.affiliate_slots.filter(
        (slot) => (slot.label && slot.label.trim()) || (slot.code && slot.code.trim())
      ),
    [form.affiliate_slots]
  );

  const convertHeaderToHtml = async () => {
    if (!form.header_template.trim()) return;
    setConvertingHeader(true);
    setError(null);
    setSuccess(null);
    try {
      const r = await settingsApi.convertTemplateToHtml(form.header_template);
      setField("header_template", r.html || form.header_template);
      setSuccess("ヘッダー定型文を HTML に変換しました");
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setConvertingHeader(false);
    }
  };
  const convertFooterToHtml = async () => {
    if (!form.footer_template.trim()) return;
    setConvertingFooter(true);
    setError(null);
    setSuccess(null);
    try {
      const r = await settingsApi.convertTemplateToHtml(form.footer_template);
      setField("footer_template", r.html || form.footer_template);
      setSuccess("フッター定型文を HTML に変換しました");
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setConvertingFooter(false);
    }
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setSaving(true);
    try {
      const cleanRules = form.internal_link_rules
        .map((r) => ({ keyword: (r.keyword || "").trim(), url: (r.url || "").trim() }))
        .filter((r) => r.keyword && r.url);
      const cleanAffiliates = form.affiliate_slots
        .map((s) => ({
          label: (s.label || "").trim(),
          code: (s.code || "").trim(),
          placement: s.placement || "inline",
        }))
        .filter((s) => s.label || s.code);

      const payload = {
        default_tone: form.default_tone,
        default_word_count: Number(form.default_word_count),
        default_language: form.default_language,
        auto_publish: form.default_auto_publish,
        news_trends_enabled: form.default_use_trending,
        affiliate_slots: cleanAffiliates,
        affiliate_insert_mode: form.affiliate_insert_mode,
        affiliate_insert_probability: Number(form.affiliate_insert_probability),
        header_template: form.header_template,
        footer_template: form.footer_template,
        internal_link_enabled: form.internal_link_enabled,
        internal_link_max: Number(form.internal_link_max),
        internal_link_rules: cleanRules,
        fixed_prompt_instructions: form.fixed_prompt_instructions,
        random_genres: form.random_genres,
        random_tones: form.random_tones,
        auto_post_hour: Number(form.auto_post_hour),
        default_auto_publish: form.default_auto_publish,
        default_use_trending: form.default_use_trending,
        avoid_duplicate_topics: form.avoid_duplicate_topics,
      };
      const s = await settingsApi.update(payload);
      setData(s);
      setForm((prev) => ({
        ...prev,
        affiliate_slots: padAffiliateSlots(s.affiliate_slots),
        internal_link_rules: Array.isArray(s.internal_link_rules)
          ? s.internal_link_rules
          : [],
      }));
      setSuccess("設定を保存しました");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <div className="card">読み込み中…</div>;

  const showSaveButton =
    activeSection !== "wordpress" &&
    activeSection !== "eyecatch" &&
    activeSection !== "account";

  return (
    <>
      <div className="page-header">
        <h1>設定</h1>
      </div>

      {error && <div className="form-error">{error}</div>}
      {success && <div className="form-success">{success}</div>}

      <div className="settings-tabs">
        {SECTIONS.map((s) => (
          <button
            key={s.id}
            type="button"
            className={`settings-tab${activeSection === s.id ? " is-active" : ""}`}
            onClick={() => setActiveSection(s.id)}
          >
            {s.label}
          </button>
        ))}
      </div>

      {activeSection === "wordpress" && <WpSitesPanel />}
      {activeSection === "eyecatch" && <EyecatchPanel />}
      {activeSection === "account" && <AccountPanel />}

      {showSaveButton && (
        <form onSubmit={onSubmit}>
          {activeSection === "defaults" && (
            <>
              <div className="card">
                <h2>記事生成のデフォルト</h2>
                <div className="form-row">
                  <div className="form-field">
                    <label htmlFor="default_tone">トーン</label>
                    <select
                      id="default_tone"
                      value={form.default_tone}
                      onChange={onChange("default_tone")}
                    >
                      {TONE_OPTIONS.map((o) => (
                        <option key={o.value} value={o.value}>
                          {o.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="form-field">
                    <label htmlFor="default_word_count">文字数</label>
                    <input
                      id="default_word_count"
                      type="number"
                      min={200}
                      max={10000}
                      step={100}
                      value={form.default_word_count}
                      onChange={onChange("default_word_count")}
                    />
                  </div>
                </div>
                <div className="form-row">
                  <div className="form-field">
                    <label htmlFor="default_language">言語</label>
                    <select
                      id="default_language"
                      value={form.default_language}
                      onChange={onChange("default_language")}
                    >
                      <option value="ja">日本語</option>
                      <option value="en">英語</option>
                    </select>
                  </div>
                </div>
              </div>

              <div className="card">
                <h2>自動投稿用プロンプト詳細設定</h2>
                <p className="muted-note">
                  1 日 1 回の自動投稿時に Claude へ渡す追加プロンプトと、ランダムに選ぶジャンル・トーンを設定します。
                </p>

                <div className="form-field">
                  <label htmlFor="fixed_prompt_instructions">固定指示</label>
                  <textarea
                    id="fixed_prompt_instructions"
                    rows={6}
                    maxLength={4000}
                    value={form.fixed_prompt_instructions}
                    onChange={onChange("fixed_prompt_instructions")}
                    placeholder={
                      "例: 読者は30代女性を想定\n例: 最後に必ず行動を促す一文を入れる\n例: 具体的な数字を必ず含める"
                    }
                  />
                  <span className="muted-note">
                    毎回必ず Claude に渡す追加指示です。複数行で自由に記述できます。
                  </span>
                </div>

                <div className="settings-section">
                  <div className="settings-section__head">
                    <h3>ランダムジャンル</h3>
                    <p>チェックしたものの中から自動投稿時に1つランダムで選択されます。</p>
                  </div>
                  <div className="pick-grid" role="group" aria-label="ランダムジャンル">
                    {GENRE_OPTIONS.map((g) => {
                      const selected = form.random_genres.includes(g);
                      return (
                        <button
                          type="button"
                          key={g}
                          className={`pick-card${selected ? " is-selected" : ""}`}
                          onClick={() => toggleArrayValue("random_genres", g)}
                          aria-pressed={selected}
                        >
                          {g}
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div className="settings-section">
                  <div className="settings-section__head">
                    <h3>ランダムトーン</h3>
                    <p>チェックしたものの中から自動投稿時に1つランダムで選択されます。</p>
                  </div>
                  <div className="pick-grid" role="group" aria-label="ランダムトーン">
                    {TONE_OPTIONS.map((t) => {
                      const selected = form.random_tones.includes(t.value);
                      return (
                        <button
                          type="button"
                          key={t.value}
                          className={`pick-card${selected ? " is-selected" : ""}`}
                          onClick={() => toggleArrayValue("random_tones", t.value)}
                          aria-pressed={selected}
                        >
                          {t.label}
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div className="form-field">
                  <label htmlFor="auto_post_hour">1日1回自動投稿の実行時刻</label>
                  <select
                    id="auto_post_hour"
                    value={form.auto_post_hour}
                    onChange={onChange("auto_post_hour")}
                    style={{ maxWidth: 160 }}
                  >
                    {HOUR_OPTIONS.map((h) => (
                      <option key={h} value={h}>
                        {h}時 ({String(h).padStart(2, "0")}:00)
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="card">
                <h2>デフォルト ON/OFF 設定</h2>
                <p className="muted-note">
                  記事生成画面を開いたときの各オプションの初期値を設定します。
                </p>
                <div className="toggle-card-grid">
                  <label
                    className={`toggle-card${form.default_auto_publish ? " is-on" : ""}`}
                  >
                    <span className="toggle-card__text">
                      <span className="toggle-card__title">
                        生成後に自動でWordPressに投稿
                      </span>
                      <span className="toggle-card__desc">
                        記事生成後、確認画面を経由せずそのまま投稿します。
                      </span>
                    </span>
                    <span className="toggle-switch" aria-hidden="false">
                      <input
                        type="checkbox"
                        checked={form.default_auto_publish}
                        onChange={onChange("default_auto_publish")}
                      />
                      <span className="toggle-switch__slider" />
                    </span>
                  </label>

                  <label
                    className={`toggle-card${form.default_use_trending ? " is-on" : ""}`}
                  >
                    <span className="toggle-card__text">
                      <span className="toggle-card__title">
                        最新動向・ニュース・バズワードを反映
                      </span>
                      <span className="toggle-card__desc">
                        トレンド情報を加味して、より時流に乗った記事を生成します。
                      </span>
                    </span>
                    <span className="toggle-switch" aria-hidden="false">
                      <input
                        type="checkbox"
                        checked={form.default_use_trending}
                        onChange={onChange("default_use_trending")}
                      />
                      <span className="toggle-switch__slider" />
                    </span>
                  </label>

                  <label
                    className={`toggle-card${form.avoid_duplicate_topics ? " is-on" : ""}`}
                  >
                    <span className="toggle-card__text">
                      <span className="toggle-card__title">
                        過去記事との重複を避ける
                      </span>
                      <span className="toggle-card__desc">
                        直近50件の過去タイトルを Claude に渡し、同じテーマ・切り口・タイトルを回避させます。自動投稿にも反映されます。
                      </span>
                    </span>
                    <span className="toggle-switch" aria-hidden="false">
                      <input
                        type="checkbox"
                        checked={form.avoid_duplicate_topics}
                        onChange={onChange("avoid_duplicate_topics")}
                      />
                      <span className="toggle-switch__slider" />
                    </span>
                  </label>
                </div>
              </div>
            </>
          )}

          {activeSection === "affiliate" && (
            <div className="card">
              <h2>
                アフィリエイト{" "}
                <span className="muted-note">
                  ({filledAffiliates.length} / {AFFILIATE_SLOT_COUNT} 枠使用中)
                </span>
              </h2>
              <p className="muted-note">
                広告タグ HTML を最大 10 個まで登録できます。生成記事への差し込み位置を選択してください。
              </p>

              <div className="affiliate-mode-block">
                <strong>挿入モード</strong>
                <p className="muted-note" style={{ marginTop: 4 }}>
                  本文中 (inline) のアフィリエイト枠をどのように差し込むかを選びます。
                </p>
                <div className="affiliate-mode-options">
                  <label className="checkbox-line">
                    <input
                      type="radio"
                      name="affiliate_insert_mode"
                      value="related"
                      checked={form.affiliate_insert_mode === "related"}
                      onChange={onChange("affiliate_insert_mode")}
                    />
                    <span><strong>関連時のみ (現状)</strong></span>
                  </label>
                  <label className="checkbox-line">
                    <input
                      type="radio"
                      name="affiliate_insert_mode"
                      value="probability"
                      checked={form.affiliate_insert_mode === "probability"}
                      onChange={onChange("affiliate_insert_mode")}
                    />
                    <span><strong>確率指定</strong></span>
                  </label>
                  <label className="checkbox-line">
                    <input
                      type="radio"
                      name="affiliate_insert_mode"
                      value="always"
                      checked={form.affiliate_insert_mode === "always"}
                      onChange={onChange("affiliate_insert_mode")}
                    />
                    <span><strong>毎回必ず挿入</strong></span>
                  </label>
                </div>
                {form.affiliate_insert_mode === "probability" && (
                  <div className="slider-row">
                    <input
                      type="range"
                      min={10}
                      max={100}
                      step={5}
                      value={form.affiliate_insert_probability}
                      onChange={onChange("affiliate_insert_probability")}
                    />
                    <span className="slider-value">
                      {form.affiliate_insert_probability}%
                    </span>
                  </div>
                )}
              </div>

              {form.affiliate_slots.map((slot, idx) => (
                <div key={idx} className="affiliate-slot">
                  <div className="affiliate-slot__head">
                    <strong>枠 {idx + 1}</strong>
                    <button
                      type="button"
                      className="btn btn--link"
                      onClick={() => clearAffiliate(idx)}
                    >
                      クリア
                    </button>
                  </div>
                  <div className="form-row">
                    <div className="form-field">
                      <label htmlFor={`aff_label_${idx}`}>ラベル (管理用)</label>
                      <input
                        id={`aff_label_${idx}`}
                        type="text"
                        maxLength={100}
                        value={slot.label}
                        onChange={(e) => updateAffiliate(idx, "label", e.target.value)}
                        placeholder="例: A8 ◯◯案件"
                      />
                    </div>
                    <div className="form-field">
                      <label htmlFor={`aff_place_${idx}`}>挿入位置</label>
                      <select
                        id={`aff_place_${idx}`}
                        value={slot.placement}
                        onChange={(e) => updateAffiliate(idx, "placement", e.target.value)}
                      >
                        {Object.entries(PLACEMENT_LABELS).map(([k, v]) => (
                          <option key={k} value={k}>
                            {v}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>
                  <div className="form-field">
                    <label htmlFor={`aff_code_${idx}`}>広告タグ (HTML)</label>
                    <textarea
                      id={`aff_code_${idx}`}
                      rows={4}
                      maxLength={4000}
                      value={slot.code}
                      onChange={(e) => updateAffiliate(idx, "code", e.target.value)}
                      placeholder='<a href="..."><img src="..." /></a>'
                    />
                  </div>
                </div>
              ))}
            </div>
          )}

          {activeSection === "templates" && (
            <div className="card">
              <h2>定型文 (ヘッダー / フッター)</h2>
              <p className="muted-note">
                生成された記事本文の前後に自動で差し込まれるテキストです。
                プレーンテキストで入力し、「HTML に変換」を押すと Claude が HTML 形式に整えます。
              </p>
              <div className="form-field">
                <label htmlFor="header_template">ヘッダー (本文の先頭に挿入)</label>
                <div className="template-toolbar">
                  <button
                    type="button"
                    className="btn btn--secondary"
                    onClick={convertHeaderToHtml}
                    disabled={convertingHeader || !form.header_template.trim()}
                  >
                    {convertingHeader ? "変換中…" : "HTML に変換"}
                  </button>
                </div>
                <textarea
                  id="header_template"
                  rows={6}
                  maxLength={20000}
                  value={form.header_template}
                  onChange={onChange("header_template")}
                  placeholder="例: この記事は◯◯について解説します。"
                />
              </div>
              <div className="form-field">
                <label htmlFor="footer_template">フッター (本文の末尾に挿入)</label>
                <div className="template-toolbar">
                  <button
                    type="button"
                    className="btn btn--secondary"
                    onClick={convertFooterToHtml}
                    disabled={convertingFooter || !form.footer_template.trim()}
                  >
                    {convertingFooter ? "変換中…" : "HTML に変換"}
                  </button>
                </div>
                <textarea
                  id="footer_template"
                  rows={6}
                  maxLength={20000}
                  value={form.footer_template}
                  onChange={onChange("footer_template")}
                  placeholder="例: 関連記事はこちら → ..."
                />
              </div>
            </div>
          )}

          {activeSection === "internal" && (
            <div className="card">
              <h2>内部リンク</h2>
              <p className="muted-note">
                本文中に出現したキーワードを、指定 URL の内部リンクに自動で置き換えます。
              </p>
              <div className="internal-link-header">
                <label className="checkbox-line">
                  <input
                    type="checkbox"
                    checked={form.internal_link_enabled}
                    onChange={onChange("internal_link_enabled")}
                  />
                  <span><strong>内部リンクの自動挿入を有効化</strong></span>
                </label>
                <button
                  type="button"
                  className="btn btn--secondary"
                  onClick={addLinkRule}
                  disabled={form.internal_link_rules.length >= 50}
                >
                  + ルールを追加
                </button>
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <label
                    htmlFor="internal_link_max"
                    style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}
                  >
                    最大リンク数
                  </label>
                  <input
                    id="internal_link_max"
                    type="number"
                    min={0}
                    max={20}
                    step={1}
                    style={{
                      width: 80,
                      padding: "6px 8px",
                      border: "1px solid var(--border)",
                      borderRadius: "var(--radius)",
                    }}
                    value={form.internal_link_max}
                    onChange={onChange("internal_link_max")}
                  />
                </div>
              </div>

              <h3 className="muted-heading">キーワード ↔ URL ルール</h3>
              {form.internal_link_rules.length === 0 && (
                <p className="muted-note">
                  ルールがまだありません。上の「+ ルールを追加」から追加してください。
                </p>
              )}
              {form.internal_link_rules.map((rule, idx) => (
                <div key={idx} className="form-row link-rule-row">
                  <div className="form-field">
                    <label htmlFor={`rule_kw_${idx}`}>キーワード</label>
                    <input
                      id={`rule_kw_${idx}`}
                      type="text"
                      maxLength={100}
                      value={rule.keyword}
                      onChange={(e) => updateLinkRule(idx, "keyword", e.target.value)}
                      placeholder="例: SEO 対策"
                    />
                  </div>
                  <div className="form-field">
                    <label htmlFor={`rule_url_${idx}`}>リンク先 URL</label>
                    <div className="link-rule-row__url">
                      <input
                        id={`rule_url_${idx}`}
                        type="url"
                        maxLength={1000}
                        value={rule.url}
                        onChange={(e) => updateLinkRule(idx, "url", e.target.value)}
                        placeholder="https://example.com/seo"
                      />
                      <button
                        type="button"
                        className="btn btn--secondary"
                        onClick={() => removeLinkRule(idx)}
                        aria-label="ルールを削除"
                      >
                        削除
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}

          <div style={{ marginTop: 16 }}>
            <button type="submit" className="btn btn--primary" disabled={saving}>
              {saving ? "保存中…" : "保存"}
            </button>
          </div>
        </form>
      )}
    </>
  );
}
