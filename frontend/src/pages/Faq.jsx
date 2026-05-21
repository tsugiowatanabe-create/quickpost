import { useState } from "react";

import { errorMessage, faqApi } from "../services/api.js";

export default function Faq() {
  const [question, setQuestion] = useState("");
  const [history, setHistory] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const onSubmit = async (e) => {
    e.preventDefault();
    const q = question.trim();
    if (!q) return;
    setError(null);
    setBusy(true);
    const turn = { q, a: null };
    setHistory((h) => [...h, turn]);
    setQuestion("");
    try {
      const resp = await faqApi.query(q);
      setHistory((h) =>
        h.map((t, i) => (i === h.length - 1 ? { ...t, a: resp.answer } : t))
      );
    } catch (e) {
      setError(errorMessage(e));
      setHistory((h) => h.slice(0, -1));
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <div className="page-header">
        <h1>FAQ ボット</h1>
      </div>

      <div className="card">
        <p style={{ marginTop: 0, color: "var(--text-muted)" }}>
          このサービスの使い方や仕様について、AIがお答えします。
        </p>

        {error && <div className="form-error">{error}</div>}

        <div className="faq-history">
          {history.map((t, i) => (
            <div key={i} style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              <div className="faq-bubble faq-bubble--user">{t.q}</div>
              {t.a !== null ? (
                <div className="faq-bubble faq-bubble--bot">{t.a}</div>
              ) : (
                <div className="faq-bubble faq-bubble--bot" style={{ color: "var(--text-muted)" }}>
                  回答中…
                </div>
              )}
            </div>
          ))}
        </div>

        <form onSubmit={onSubmit}>
          <div className="form-field">
            <label htmlFor="q">質問</label>
            <textarea
              id="q"
              rows={3}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="例: 無料プランで毎月何記事まで作れますか?"
            />
          </div>
          <button type="submit" className="btn btn--primary" disabled={busy || !question.trim()}>
            {busy ? "送信中…" : "送信"}
          </button>
        </form>
      </div>
    </>
  );
}
