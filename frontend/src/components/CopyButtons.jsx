import { useState } from "react";

import { articlesApi, errorMessage } from "../services/api.js";

export default function CopyButtons({ articleId, className }) {
  const [busy, setBusy] = useState(null); // "html" | "text"
  const [flash, setFlash] = useState(null); // "html" | "text"
  const [error, setError] = useState(null);

  const handleCopy = async (format) => {
    if (busy) return;
    setBusy(format);
    setError(null);
    try {
      const data = await articlesApi.exportFormat(articleId, format);
      await navigator.clipboard.writeText(data.content || "");
      setFlash(format);
      setTimeout(() => setFlash(null), 2000);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(null);
    }
  };

  return (
    <span className={`copy-buttons ${className || ""}`}>
      <button
        type="button"
        className="btn btn--secondary"
        onClick={() => handleCopy("text")}
        disabled={busy !== null}
        title="Markdown 記号・HTML タグをすべて除去 (FC2・アメブロ向け)"
      >
        {flash === "text" ? "コピーしました！" : "テキストでコピー"}
      </button>
      <button
        type="button"
        className="btn btn--secondary"
        onClick={() => handleCopy("html")}
        disabled={busy !== null}
        title="HTML 形式でコピー (WordPress 向け)"
      >
        {flash === "html" ? "コピーしました！" : "HTML でコピー"}
      </button>
      {error && <span className="copy-buttons__err">{error}</span>}
    </span>
  );
}
