import { useEffect, useMemo, useState } from "react";

import {
  articlesApi,
  calendarApi,
  errorMessage,
  wpSitesApi,
} from "../services/api.js";

function startOfMonth(d) {
  return new Date(d.getFullYear(), d.getMonth(), 1);
}
function endOfMonth(d) {
  return new Date(d.getFullYear(), d.getMonth() + 1, 0, 23, 59, 59, 999);
}
function addMonths(d, n) {
  return new Date(d.getFullYear(), d.getMonth() + n, 1);
}
function fmtDate(d) {
  return d.toISOString().slice(0, 10);
}
function fmtDateTimeLocal(iso) {
  const d = new Date(iso);
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function buildMonthGrid(monthStart) {
  const first = startOfMonth(monthStart);
  const last = endOfMonth(monthStart);
  const cells = [];
  // 月初の前の日曜まで埋める (日曜起点)
  const leadingDays = first.getDay();
  for (let i = leadingDays - 1; i >= 0; i--) {
    const d = new Date(first);
    d.setDate(first.getDate() - 1 - i);
    cells.push({ date: d, inMonth: false });
  }
  for (let d = 1; d <= last.getDate(); d++) {
    cells.push({
      date: new Date(first.getFullYear(), first.getMonth(), d),
      inMonth: true,
    });
  }
  while (cells.length % 7 !== 0) {
    const tail = cells[cells.length - 1].date;
    const d = new Date(tail);
    d.setDate(tail.getDate() + 1);
    cells.push({ date: d, inMonth: false });
  }
  return cells;
}

const STATUS_LABEL = {
  pending: "予約済み",
  published: "投稿済み",
  failed: "失敗",
  cancelled: "中止",
};

export default function Calendar() {
  const [monthRef, setMonthRef] = useState(() => startOfMonth(new Date()));
  const [items, setItems] = useState([]);
  const [sites, setSites] = useState([]);
  const [articles, setArticles] = useState([]);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  const [editing, setEditing] = useState(null); // schedule object or { __new: true, date }
  const [savingEdit, setSavingEdit] = useState(false);

  const grid = useMemo(() => buildMonthGrid(monthRef), [monthRef]);
  const monthLabel = useMemo(
    () =>
      monthRef.toLocaleDateString("ja-JP", { year: "numeric", month: "long" }),
    [monthRef]
  );

  const itemsByDay = useMemo(() => {
    const m = new Map();
    for (const it of items) {
      const k = fmtDate(new Date(it.scheduled_at));
      if (!m.has(k)) m.set(k, []);
      m.get(k).push(it);
    }
    return m;
  }, [items]);

  const refresh = () => {
    setLoading(true);
    const start = startOfMonth(monthRef).toISOString();
    const end = endOfMonth(monthRef).toISOString();
    Promise.all([
      calendarApi.list({ start, end }),
      wpSitesApi.list(),
      articlesApi.list({ limit: 100 }),
    ])
      .then(([sch, ws, arts]) => {
        setItems(sch);
        setSites(ws);
        setArticles(arts);
      })
      .catch((e) => setError(errorMessage(e)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    refresh();
  }, [monthRef]);

  const openCreate = (date) => {
    const at = new Date(date);
    at.setHours(9, 0, 0, 0);
    setEditing({
      __new: true,
      scheduled_at: at.toISOString(),
      topic: "",
      title: "",
      article_id: null,
      wp_site_id: sites.find((s) => s.is_default)?.id ?? sites[0]?.id ?? null,
      status: "pending",
    });
  };

  const openEdit = (s) => setEditing({ ...s });

  const closeEdit = () => setEditing(null);

  const submitEdit = async () => {
    if (!editing) return;
    setSavingEdit(true);
    setError(null);
    try {
      const payload = {
        article_id: editing.article_id || null,
        wp_site_id: editing.wp_site_id || null,
        topic: editing.topic || "",
        title: editing.title || null,
        scheduled_at: new Date(editing.scheduled_at).toISOString(),
      };
      if (editing.__new) {
        await calendarApi.create(payload);
      } else {
        await calendarApi.update(editing.id, payload);
      }
      closeEdit();
      refresh();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setSavingEdit(false);
    }
  };

  const removeEdit = async () => {
    if (!editing || editing.__new) return;
    if (!confirm("このスケジュールを削除しますか?")) return;
    setSavingEdit(true);
    setError(null);
    try {
      await calendarApi.remove(editing.id);
      closeEdit();
      refresh();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setSavingEdit(false);
    }
  };

  return (
    <>
      <div className="page-header">
        <h1>投稿カレンダー</h1>
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <button
            type="button"
            className="btn btn--secondary"
            onClick={() => setMonthRef(addMonths(monthRef, -1))}
          >
            ◀ 前月
          </button>
          <strong style={{ minWidth: 110, textAlign: "center" }}>{monthLabel}</strong>
          <button
            type="button"
            className="btn btn--secondary"
            onClick={() => setMonthRef(addMonths(monthRef, 1))}
          >
            翌月 ▶
          </button>
          <button
            type="button"
            className="btn btn--primary"
            onClick={() => openCreate(new Date())}
            disabled={sites.length === 0}
            title={sites.length === 0 ? "先に WordPress サイトを登録してください" : ""}
          >
            ＋ 予約を追加
          </button>
        </div>
      </div>

      {error && <div className="form-error">{error}</div>}
      {sites.length === 0 && (
        <div className="form-error">
          投稿先サイトが登録されていません。設定画面の「WordPress 連携」から追加してください。
        </div>
      )}

      <div className="calendar">
        <div className="calendar__head">
          {["日", "月", "火", "水", "木", "金", "土"].map((w) => (
            <div key={w} className="calendar__head-cell">
              {w}
            </div>
          ))}
        </div>
        <div className="calendar__grid">
          {grid.map((cell, i) => {
            const key = fmtDate(cell.date);
            const dayItems = itemsByDay.get(key) || [];
            const isToday = key === fmtDate(new Date());
            return (
              <div
                key={i}
                className={
                  "calendar__cell" +
                  (cell.inMonth ? "" : " is-out") +
                  (isToday ? " is-today" : "")
                }
                onClick={() => openCreate(cell.date)}
              >
                <div className="calendar__cell-date">{cell.date.getDate()}</div>
                <div className="calendar__cell-items">
                  {dayItems.map((s) => (
                    <button
                      key={s.id}
                      type="button"
                      className={`calendar__chip is-${s.status}`}
                      onClick={(e) => {
                        e.stopPropagation();
                        openEdit(s);
                      }}
                      title={`${STATUS_LABEL[s.status]} / ${s.wp_site_name || "サイト未指定"}`}
                    >
                      {(s.title || s.topic || "(無題)").slice(0, 18)}
                    </button>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {loading && <p className="muted-note" style={{ marginTop: 8 }}>読み込み中…</p>}

      {editing && (
        <div className="modal-backdrop" onClick={closeEdit}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h2>{editing.__new ? "予約を追加" : "予約の編集"}</h2>

            <div className="form-field">
              <label>投稿日時</label>
              <input
                type="datetime-local"
                value={fmtDateTimeLocal(editing.scheduled_at)}
                onChange={(e) =>
                  setEditing({
                    ...editing,
                    scheduled_at: new Date(e.target.value).toISOString(),
                  })
                }
              />
            </div>

            <div className="form-field">
              <label>投稿先サイト</label>
              <select
                value={editing.wp_site_id || ""}
                onChange={(e) =>
                  setEditing({
                    ...editing,
                    wp_site_id: e.target.value ? Number(e.target.value) : null,
                  })
                }
              >
                <option value="">— サイトを選択 —</option>
                {sites.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                    {s.is_default ? " (既定)" : ""}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-field">
              <label>既存記事を予約 (任意)</label>
              <select
                value={editing.article_id || ""}
                onChange={(e) =>
                  setEditing({
                    ...editing,
                    article_id: e.target.value ? Number(e.target.value) : null,
                  })
                }
              >
                <option value="">— 新規生成 (テーマから) —</option>
                {articles.map((a) => (
                  <option key={a.id} value={a.id}>
                    [{a.status}] {a.title}
                  </option>
                ))}
              </select>
            </div>

            {!editing.article_id && (
              <>
                <div className="form-field">
                  <label>テーマ (生成時に使用)</label>
                  <input
                    type="text"
                    maxLength={500}
                    value={editing.topic || ""}
                    onChange={(e) =>
                      setEditing({ ...editing, topic: e.target.value })
                    }
                    placeholder="例: 在宅ワークの集中力を上げる方法"
                  />
                </div>
                <div className="form-field">
                  <label>タイトル (カレンダー表示用、任意)</label>
                  <input
                    type="text"
                    maxLength={500}
                    value={editing.title || ""}
                    onChange={(e) =>
                      setEditing({ ...editing, title: e.target.value })
                    }
                  />
                </div>
              </>
            )}

            {!editing.__new && (
              <p className="muted-note">
                ステータス: <strong>{STATUS_LABEL[editing.status]}</strong>
                {editing.last_error && (
                  <span style={{ color: "var(--danger)" }}>
                    {" "}/ エラー: {editing.last_error}
                  </span>
                )}
              </p>
            )}

            <div style={{ display: "flex", gap: 8, justifyContent: "flex-end", marginTop: 12 }}>
              {!editing.__new && (
                <button
                  type="button"
                  className="btn btn--danger"
                  onClick={removeEdit}
                  disabled={savingEdit}
                >
                  削除
                </button>
              )}
              <button
                type="button"
                className="btn btn--secondary"
                onClick={closeEdit}
                disabled={savingEdit}
              >
                キャンセル
              </button>
              <button
                type="button"
                className="btn btn--primary"
                onClick={submitEdit}
                disabled={savingEdit}
              >
                {savingEdit ? "保存中…" : "保存"}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
