import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useAuth } from "../contexts/AuthContext.jsx";
import {
  apiBaseUrl,
  articlesApi,
  errorMessage,
  eyecatchApi,
  settingsApi,
  wpSitesApi,
} from "../services/api.js";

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

export default function Generate() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const isPro = user?.plan === "pro";

  const [topic, setTopic] = useState("");
  const [keywordsRaw, setKeywordsRaw] = useState("");
  const [tone, setTone] = useState("desumasu");
  const [wordCount, setWordCount] = useState(1500);
  const [language, setLanguage] = useState("ja");
  const [genre, setGenre] = useState("");
  const [seoBoost, setSeoBoost] = useState(false);
  const [aeoBoost, setAeoBoost] = useState(false);
  const [newsTrends, setNewsTrends] = useState(false);
  const [autoPublish, setAutoPublish] = useState(false);
  const [sites, setSites] = useState([]);
  const [wpSiteId, setWpSiteId] = useState(null);
  const [images, setImages] = useState([]);
  const [eyecatchMode, setEyecatchMode] = useState("random");
  const [eyecatchImageId, setEyecatchImageId] = useState(null);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const [daily, setDaily] = useState({
    enabled: false,
    time: "09:00",
    topic: "",
    wp_site_id: null,
  });
  const [dailyBusy, setDailyBusy] = useState(false);
  const [dailyMessage, setDailyMessage] = useState(null);

  useEffect(() => {
    settingsApi
      .read()
      .then((s) => {
        if (s.default_tone) setTone(s.default_tone);
        if (s.default_word_count) setWordCount(s.default_word_count);
        if (s.default_language) setLanguage(s.default_language);
        setNewsTrends(!!(s.default_use_trending ?? s.news_trends_enabled));
        setAutoPublish(!!(s.default_auto_publish ?? s.auto_publish));
        if (s.default_eyecatch_mode === "manual") {
          setEyecatchMode("random");
        } else if (s.default_eyecatch_mode) {
          setEyecatchMode(s.default_eyecatch_mode);
        }
      })
      .catch(() => {});

    wpSitesApi
      .list()
      .then((ws) => {
        setSites(ws);
        const def = ws.find((s) => s.is_default) || ws[0];
        if (def) setWpSiteId(def.id);
      })
      .catch(() => {});

    eyecatchApi
      .list()
      .then((imgs) => {
        setImages(imgs);
        if (imgs.length === 0) setEyecatchMode("none");
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!isPro) return;
    articlesApi
      .getDailyAutoPost()
      .then((d) => setDaily(d))
      .catch(() => {});
  }, [isPro]);

  const onSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const keywords = keywordsRaw
        .split(/[,、\n]/)
        .map((s) => s.trim())
        .filter(Boolean);
      const article = await articlesApi.generate({
        topic,
        keywords,
        tone,
        word_count: Number(wordCount),
        language,
        seo_boost: seoBoost,
        aeo_boost: aeoBoost,
        news_trends: newsTrends,
        auto_publish: autoPublish,
        wp_site_id: wpSiteId,
        genre: genre || null,
        eyecatch_mode: autoPublish ? eyecatchMode : null,
        eyecatch_image_id:
          autoPublish && eyecatchMode === "manual" ? eyecatchImageId : null,
      });
      navigate("/articles", { state: { highlightId: article.id } });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const toggleDaily = async () => {
    setDailyMessage(null);
    setDailyBusy(true);
    try {
      const next = await articlesApi.setDailyAutoPost({
        enabled: !daily.enabled,
        time: daily.time || "09:00",
        topic: daily.topic || topic || "",
        wp_site_id: daily.wp_site_id ?? wpSiteId ?? null,
      });
      setDaily(next);
      setDailyMessage(
        next.enabled
          ? `毎日 ${next.time} に自動生成・投稿を実行します`
          : "自動生成・投稿を停止しました"
      );
    } catch (err) {
      setDailyMessage(errorMessage(err));
    } finally {
      setDailyBusy(false);
    }
  };

  const saveDailyTime = async () => {
    setDailyMessage(null);
    setDailyBusy(true);
    try {
      const next = await articlesApi.setDailyAutoPost({
        enabled: daily.enabled,
        time: daily.time,
        topic: daily.topic,
        wp_site_id: daily.wp_site_id ?? null,
      });
      setDaily(next);
      setDailyMessage("自動投稿の設定を保存しました");
    } catch (err) {
      setDailyMessage(errorMessage(err));
    } finally {
      setDailyBusy(false);
    }
  };

  return (
    <>
      <div className="page-header">
        <h1>記事生成</h1>
      </div>

      <div className="card">
        <p style={{ marginTop: 0, color: "var(--text-muted)" }}>
          テーマと条件を入力すると、Claude が記事を生成します。生成には十数秒〜数十秒かかることがあります。
        </p>

        {error && <div className="form-error">{error}</div>}

        <form onSubmit={onSubmit}>
          <div className="form-field">
            <label htmlFor="topic">テーマ / 仮タイトル</label>
            <input
              id="topic"
              type="text"
              required
              maxLength={500}
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="例: 在宅ワークの集中力を上げる7つの方法"
            />
          </div>

          <div className="form-field">
            <label htmlFor="keywords">キーワード (カンマ・改行区切り、任意)</label>
            <textarea
              id="keywords"
              rows={3}
              value={keywordsRaw}
              onChange={(e) => setKeywordsRaw(e.target.value)}
              placeholder="例: 集中力, 在宅ワーク, ポモドーロ"
            />
          </div>

          <div className="form-row">
            <div className="form-field">
              <label htmlFor="tone">トーン</label>
              <select id="tone" value={tone} onChange={(e) => setTone(e.target.value)}>
                {TONE_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            </div>
            <div className="form-field">
              <label htmlFor="wordCount">目安文字数</label>
              <input
                id="wordCount"
                type="number"
                min={200}
                max={10000}
                step={100}
                value={wordCount}
                onChange={(e) => setWordCount(e.target.value)}
              />
            </div>
          </div>

          <div className="form-row">
            <div className="form-field">
              <label htmlFor="language">言語</label>
              <select id="language" value={language} onChange={(e) => setLanguage(e.target.value)}>
                <option value="ja">日本語</option>
                <option value="en">英語</option>
              </select>
            </div>
            <div className="form-field">
              <label htmlFor="genre">ジャンル (任意)</label>
              <input
                id="genre"
                type="text"
                maxLength={100}
                value={genre}
                onChange={(e) => setGenre(e.target.value)}
                placeholder="例: ガジェット / 子育て / 投資"
              />
            </div>
          </div>

          {sites.length > 0 && (
            <div className="form-field">
              <label htmlFor="wp_site">投稿先 WordPress サイト</label>
              <select
                id="wp_site"
                value={wpSiteId ?? ""}
                onChange={(e) =>
                  setWpSiteId(e.target.value ? Number(e.target.value) : null)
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

          <div className="boost-grid">
            <label className="checkbox-line">
              <input
                type="checkbox"
                checked={seoBoost}
                onChange={(e) => setSeoBoost(e.target.checked)}
              />
              <span>
                <strong>SEO 強化</strong>
                <span className="muted-note" style={{ margin: 0 }}>
                  キーワード密度・見出し構成・メタ説明を最適化
                </span>
              </span>
            </label>
            <label className="checkbox-line">
              <input
                type="checkbox"
                checked={aeoBoost}
                onChange={(e) => setAeoBoost(e.target.checked)}
              />
              <span>
                <strong>AEO 強化 (AI 検索最適化)</strong>
                <span className="muted-note" style={{ margin: 0 }}>
                  Perplexity / ChatGPT に拾われやすい Q&amp;A 構造
                </span>
              </span>
            </label>
          </div>

          {autoPublish && (
            <div className="auto-publish-eyecatch">
              <div className="muted-note" style={{ marginBottom: 6 }}>
                アイキャッチ画像
              </div>
              <div className="eyecatch-mode-options">
                <label className="checkbox-line">
                  <input
                    type="radio"
                    name="gen_eyecatch_mode"
                    value="random"
                    checked={eyecatchMode === "random"}
                    disabled={images.length === 0}
                    onChange={() => {
                      setEyecatchMode("random");
                      setEyecatchImageId(null);
                    }}
                  />
                  <span>登録済み画像からランダム自動選択</span>
                </label>
                <label className="checkbox-line">
                  <input
                    type="radio"
                    name="gen_eyecatch_mode"
                    value="manual"
                    checked={eyecatchMode === "manual"}
                    disabled={images.length === 0}
                    onChange={() => {
                      setEyecatchMode("manual");
                      setEyecatchImageId(images[0]?.id ?? null);
                    }}
                  />
                  <span>登録済み画像から手動選択</span>
                </label>
                <label className="checkbox-line">
                  <input
                    type="radio"
                    name="gen_eyecatch_mode"
                    value="none"
                    checked={eyecatchMode === "none"}
                    onChange={() => {
                      setEyecatchMode("none");
                      setEyecatchImageId(null);
                    }}
                  />
                  <span>画像なし</span>
                </label>
              </div>
              {eyecatchMode === "manual" && images.length > 0 && (
                <div className="eyecatch-picker">
                  {images.map((img) => (
                    <button
                      key={img.id}
                      type="button"
                      className={
                        "eyecatch-picker__tile" +
                        (eyecatchImageId === img.id ? " is-selected" : "")
                      }
                      onClick={() => setEyecatchImageId(img.id)}
                    >
                      <img
                        src={`${apiBaseUrl}${img.url}`}
                        alt={img.original_name}
                      />
                    </button>
                  ))}
                </div>
              )}
              {images.length === 0 && (
                <p className="muted-note">
                  画像が未登録なら自動的に「画像なし」で投稿します。
                </p>
              )}
            </div>
          )}

          <div className="generate-toggle-row">
            <label className="generate-toggle">
              <input
                type="checkbox"
                checked={autoPublish}
                onChange={(e) => setAutoPublish(e.target.checked)}
              />
              <span>生成後に自動で WordPress に投稿</span>
            </label>
            <label className="generate-toggle">
              <input
                type="checkbox"
                checked={newsTrends}
                onChange={(e) => setNewsTrends(e.target.checked)}
              />
              <span>最新動向・ニュース・バズワードを記事に反映する</span>
            </label>
          </div>

          <button type="submit" className="btn btn--primary" disabled={busy}>
            {busy ? "生成中… (最大1分ほどかかります)" : "⚡ 記事を生成"}
          </button>
        </form>
      </div>

      {isPro && (
        <div className="card">
          <h2>毎日 1 回 自動生成・投稿 <span className="badge badge--published">PRO</span></h2>
          <p className="muted-note">
            設定済みのデフォルト設定で、毎日指定時刻に記事を自動生成し WordPress へ投稿します。
          </p>
          {dailyMessage && <div className="form-success">{dailyMessage}</div>}
          <div className="form-row">
            <div className="form-field">
              <label htmlFor="daily_time">実行時刻 (JST)</label>
              <input
                id="daily_time"
                type="time"
                value={daily.time || "09:00"}
                onChange={(e) => setDaily({ ...daily, time: e.target.value })}
              />
            </div>
            <div className="form-field">
              <label htmlFor="daily_topic">テーマ / 仮タイトル</label>
              <input
                id="daily_topic"
                type="text"
                maxLength={500}
                placeholder="例: 在宅ワークの集中力を上げる方法"
                value={daily.topic || ""}
                onChange={(e) => setDaily({ ...daily, topic: e.target.value })}
              />
            </div>
          </div>
          {sites.length > 0 && (
            <div className="form-field">
              <label htmlFor="daily_site">投稿先サイト</label>
              <select
                id="daily_site"
                value={daily.wp_site_id ?? ""}
                onChange={(e) =>
                  setDaily({
                    ...daily,
                    wp_site_id: e.target.value ? Number(e.target.value) : null,
                  })
                }
              >
                <option value="">— 既定サイト —</option>
                {sites.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
            </div>
          )}
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <button
              type="button"
              className={`btn ${daily.enabled ? "btn--danger" : "btn--primary"}`}
              disabled={dailyBusy}
              onClick={toggleDaily}
            >
              {dailyBusy
                ? "更新中…"
                : daily.enabled
                ? "⏹ 自動生成・投稿を停止"
                : "⚡ 1日1回自動生成・投稿を開始"}
            </button>
            {daily.enabled && (
              <button
                type="button"
                className="btn btn--secondary"
                disabled={dailyBusy}
                onClick={saveDailyTime}
              >
                時刻・テーマを更新
              </button>
            )}
          </div>
        </div>
      )}
    </>
  );
}
