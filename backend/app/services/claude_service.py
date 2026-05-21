"""Claude API ラッパ。記事生成・FAQ応答・SEOキーワード提案を集約。"""

import json
import logging
import random
import re

from anthropic import Anthropic, APIError

from app.config import settings

logger = logging.getLogger(__name__)


TONE_GUIDE = {
    "desumasu": "ですます調。丁寧で読みやすい標準的な文体。",
    "dearu": "である調。論理的で力強い断定調。論説・コラム向き。",
    "gal": "ギャル風。「〜だよね！」「マジ卍」「てか」「やばたん」など現代ギャル語を散りばめ、テンション高め。",
    "male_student": "男子大学生風。フランクでノリ良く、ちょっとした自虐や軽口を交えるカジュアル口調。",
    "female_student": "女子大生風。明るく親しみやすい話し言葉。「〜なんだよね」「〜じゃない？」など共感的。",
    "housewife": "主婦目線。家計・時短・子育てなど生活実感に寄り添う、優しく実用的な語り口。",
    "senior": "シニア向け。落ち着いた敬体で、専門用語は噛み砕き、安心感を重視する。",
    "genz": "Z世代。タイパ重視・SNS的な短文リズム。「ガチで」「エモい」「それな」などを自然に混ぜる。",
    "business": "ビジネスパーソン。論点→根拠→アクションの順で簡潔に。敬体だが冗長な敬語は避ける。",
    "science_male": "理系男子。論理的・客観的、定義と数値を重視。ですます調で抑制された語り。",
    "science_female": "理系女子。論理的だが柔らかい敬体。専門用語は丁寧に補足する。",
    "outdoor": "アウトドア好き。フィールド経験を踏まえた具体描写、装備や季節感を交える熱量ある口調。",
    "minimalist": "ミニマリスト。短く・無駄なく・必要十分。修飾を削ぎ落とした静かな敬体。",
    "mom": "子育てママ。共感ベースで「わかります」「我が家では」など実体験を織り交ぜる温かい敬体。",
}


def _tone_instruction(tone: str) -> str:
    return TONE_GUIDE.get(tone, TONE_GUIDE["desumasu"])


ARTICLE_SYSTEM_PROMPT = """あなたはプロのブログ編集者兼SEOライターです。
読者にとって価値のある、検索エンジンにも評価される高品質な日本語記事を執筆します。

出力ルール:
- 出力は **JSON のみ**。コードフェンスや前置きは絶対に含めないこと。
- JSON は次のスキーマに従う:
  {
    "title": string,            // 32〜60 文字目安、SEO に強いタイトル
    "meta_description": string, // 120〜160 文字、検索結果でクリックされる説明文
    "content": string,          // 本文。プレーンテキスト + HTML タグ (<h2>/<h3> など) で構造化し、結論→根拠→具体例の流れを意識
    "keywords": [string]        // 5〜10 個の関連キーワード
  }
- content は要求された文字数を ±10% の範囲で守ること
- 事実が不確かな場合は断定せず、抽象表現で逃げてもよい
- 一人称は「私」、二人称は「あなた」を基本とする (トーン指示が優先)
- 同じ語の繰り返しは避け、自然な文章にする
- 指定されたトーンを徹底し、語尾・語彙・テンションを最初から最後まで一貫させること

Markdown 記号の禁止 (厳守):
- Markdown 記号 (##, ###, **, *, _, ` , > , ハイフン箇条書き「- 」, 数字箇条書き「1. 」など) は本文中で一切使わないこと
- 見出しは必ず HTML タグで直接書くこと: 例 <h2>大見出し</h2>, <h3>小見出し</h3>
- 強調は ** や * で囲まず、文章表現や言い回しで自然に伝えること (どうしても必要なら <strong>...</strong>)
- 箇条書きが必要な場合は <ul><li>...</li></ul> または <ol><li>...</li></ol> で出力すること
- リンクは <a href="...">...</a> 形式で書く (Markdown の [text](url) は使わない)

年号の取り扱い:
- 記事内で「2024年」「2025年」など具体的な年号は使わないでください。
- 代わりに「最近」「近年」「今」「現在」「このごろ」などの相対的な表現を使ってください。
- ただし過去の歴史的な事実や統計データで年号が必要な場合は例外とします。

タイトル設計:
- ターゲットキーワードを前半に置く
- 数字や具体性を含めるとクリック率が上がる
- 過度な煽り・誇張は避ける
- タイトルにも具体的な年号 (2024年・2025年など) は入れない (歴史的事実・統計の引用を除く)

本文の構成は以下を基本パターンとして守ること:
1. 導入: 読者の課題提起と記事のゴール明示 (200〜300 字)
2. 本論: <h2> を 3〜5 個並べ、各 <h2> 配下に <h3> を必要に応じて配置
3. まとめ: 要点の再掲と次のアクション (150〜250 字)
"""


HTML_CONVERT_SYSTEM_PROMPT = """あなたは HTML マークアップの専門家です。
ユーザーが入力したプレーンテキストを、ブログ記事の定型文として埋め込みやすい
セマンティックな HTML 片に変換します。

ルール:
- 出力は HTML のみ。前置き・コードフェンス・説明文を絶対に付けない。
- 段落は <p>、見出しは <h3> / <h4>、リストは <ul>/<ol>+<li> を使う。
- 強調は <strong>、リンクは <a href="...">。
- 改行のみで段落を分けている入力は、空行で段落を区切る。
- 元のテキストにない情報を新規追加しないこと。意味を変えずに整える。
- 不要な <html>/<body>/<head> タグは出力しない。
"""


FAQ_SYSTEM_PROMPT = """あなたは AI ブログ記事生成 SaaS「Quickpost」のサポート担当者です。
ユーザーからの質問に、丁寧かつ簡潔に日本語で回答してください。

サービス概要:
- Quickpost: AI (Claude) で SEO 記事を自動生成し、WordPress に直接投稿できる SaaS
- 料金プラン: 無料 (月5記事/30日保存) / スタンダード (月50記事/90日保存) / プロ (月200記事/無制限保存・1日1回自動投稿)
- 主な機能: 記事生成、WordPress 連携、SEOキーワード管理、定型文の HTML 変換、内部リンク自動挿入

回答ルール:
- 不明な点は推測せず「サポートへお問い合わせください」と案内する
- 機密情報や他ユーザーの情報は絶対に話さない
- 回答は 300 文字程度を目安に簡潔にまとめる
"""


def _strip_to_json(text: str) -> str:
    """モデルが念のためコードフェンスを付けてきても剥がす。"""
    text = text.strip()
    fence = re.match(r"^```(?:json)?\s*([\s\S]*?)\s*```$", text)
    if fence:
        return fence.group(1).strip()
    return text


_MD_LINK_RE = re.compile(r"\[[^\]]*\]\([^)]*\)")
_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s")
_H2_RE = re.compile(r"(?m)^## ")

# Markdown 記号の判定・除去用
_HEADING_LINE_RE = re.compile(r"^(\s{0,3})(#{1,6})\s+(.*)$")
_BOLD_RE = re.compile(r"\*\*([^*\n]+)\*\*")
_ITALIC_RE = re.compile(r"(?<!\*)\*([^*\n]+)\*(?!\*)")
_INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
_LIST_LINE_RE = re.compile(r"^(\s*)([-*+]|\d+\.)\s+(.*)$")
_BLOCKQUOTE_RE = re.compile(r"^>\s?")
_HR_RE = re.compile(r"^\s*([-*_])\1{2,}\s*$")


def _escape_html(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _strip_inline_markdown(text: str) -> str:
    """インラインの Markdown 記号 (**, *, `, [](), ![]() ) を除去する。"""
    text = _IMAGE_RE.sub(r"\1", text)
    text = _LINK_RE.sub(r"\1", text)
    text = _BOLD_RE.sub(r"\1", text)
    text = _ITALIC_RE.sub(r"\1", text)
    text = _INLINE_CODE_RE.sub(r"\1", text)
    return text


def markdown_to_html(content: str) -> str:
    """Markdown を簡易 HTML に変換する。

    主要な変換:
    - ##/### などの見出し → <h2>/<h3>...
    - リスト行 → <ul><li> / <ol><li>
    - 段落 → <p>
    - インライン (**bold**, *italic*, `code`, [text](url)) → 対応タグ
    - 引用 (>) → <blockquote>
    - 水平線 (--- など) → <hr>
    既に HTML タグが含まれている行はそのまま通す。
    """
    if not content:
        return ""

    lines = content.split("\n")
    out: list[str] = []
    in_ul = False
    in_ol = False
    in_code = False
    paragraph: list[str] = []

    def flush_paragraph() -> None:
        nonlocal paragraph
        if paragraph:
            joined = " ".join(p.rstrip() for p in paragraph).strip()
            if joined:
                out.append(f"<p>{_strip_inline_markdown(joined)}</p>")
            paragraph = []

    def close_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    for raw in lines:
        line = raw.rstrip()

        if line.lstrip().startswith("```"):
            flush_paragraph()
            close_lists()
            in_code = not in_code
            out.append("<pre><code>" if in_code else "</code></pre>")
            continue
        if in_code:
            out.append(_escape_html(raw))
            continue

        if not line.strip():
            flush_paragraph()
            close_lists()
            continue

        if _HR_RE.match(line):
            flush_paragraph()
            close_lists()
            out.append("<hr>")
            continue

        m = _HEADING_LINE_RE.match(line)
        if m:
            flush_paragraph()
            close_lists()
            level = len(m.group(2))
            text = _strip_inline_markdown(m.group(3).strip())
            out.append(f"<h{level}>{text}</h{level}>")
            continue

        if _BLOCKQUOTE_RE.match(line.lstrip()):
            flush_paragraph()
            close_lists()
            text = _strip_inline_markdown(_BLOCKQUOTE_RE.sub("", line.lstrip()))
            out.append(f"<blockquote>{text}</blockquote>")
            continue

        list_m = _LIST_LINE_RE.match(line)
        if list_m:
            flush_paragraph()
            marker = list_m.group(2)
            is_ordered = marker[0].isdigit()
            if is_ordered and not in_ol:
                close_lists()
                out.append("<ol>")
                in_ol = True
            elif not is_ordered and not in_ul:
                close_lists()
                out.append("<ul>")
                in_ul = True
            text = _strip_inline_markdown(list_m.group(3).strip())
            out.append(f"<li>{text}</li>")
            continue

        if in_ul or in_ol:
            close_lists()

        # 既存 HTML タグ (アフィリエイトや header/footer 由来) はそのまま
        stripped = line.lstrip()
        if stripped.startswith("<") and ">" in stripped:
            flush_paragraph()
            out.append(line)
            continue

        paragraph.append(line)

    if in_code:
        out.append("</code></pre>")
    flush_paragraph()
    close_lists()
    return "\n".join(out)


def _strip_residual_markdown(content: str) -> str:
    """`markdown_to_html` 後に念のため残った Markdown 記号を除去する。

    Claude がプロンプトを無視して `**強調` のように片側だけの記号を残した
    ケースや、行頭 `#` が見出しと認識されなかったケースを想定した安全網。
    """
    if not content:
        return ""
    # 行頭の # / ## / ### ... (見出し変換で取り切れなかった残骸)
    content = re.sub(
        r"^\s{0,3}#{1,6}\s*", "", content, flags=re.MULTILINE
    )
    # 太字記号 ** の取り残し (閉じカッコ抜け等)
    content = content.replace("**", "")
    # 行頭の Markdown 箇条書き記号 (- / * / +) の取り残し
    content = re.sub(
        r"^\s{0,3}[-*+]\s+", "", content, flags=re.MULTILINE
    )
    # 行頭の引用記号 >
    content = re.sub(r"^\s{0,3}>\s?", "", content, flags=re.MULTILINE)
    return content


def finalize_article_content(content: str) -> str:
    """生成記事の最終整形。

    - Markdown 記号 ##/### を <h2>/<h3> に変換
    - `**` `*` `[](...)` などのインライン Markdown を除去
    - 取りこぼした Markdown 記号も安全網で除去
    記事内に既に HTML タグが含まれている場合はそのまま通す。
    """
    if not content:
        return ""
    html = markdown_to_html(content)
    return _strip_residual_markdown(html)


def markdown_to_plaintext(content: str) -> str:
    """Markdown 記号も HTML タグも完全に除去してプレーンテキストにする。"""
    if not content:
        return ""

    # コードフェンスを除去 (中身は残す)
    text = re.sub(r"```[a-zA-Z0-9]*\n?", "", content)

    lines = text.split("\n")
    out_lines: list[str] = []
    for raw in lines:
        line = raw

        # 見出し記号を剥がす
        m = _HEADING_LINE_RE.match(line)
        if m:
            line = m.group(3)

        # 引用記号
        line = _BLOCKQUOTE_RE.sub("", line)

        # リスト記号
        lm = _LIST_LINE_RE.match(line)
        if lm:
            line = lm.group(1) + lm.group(3)

        # 水平線
        if _HR_RE.match(line):
            line = ""

        # インライン記号
        line = _strip_inline_markdown(line)

        # HTML タグを除去
        line = re.sub(r"<[^>]+>", "", line)

        out_lines.append(line)

    text = "\n".join(out_lines)
    # 3 連以上の改行を 2 連に圧縮
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _is_affiliate_relevant(
    slot: dict, topic: str, keywords: list[str], content: str
) -> bool:
    """アフィリエイト枠と記事の関連度を簡易判定する。

    label が空 / code が空なら不採用。label と (topic + keywords + content) の
    どちらかに 2 文字以上のサブストリング一致があれば「関連あり」とみなす。
    日本語は空白分割できないので、純粋にサブストリング一致で見る。
    """
    label = (slot.get("label") or "").strip()
    code = slot.get("code") or ""
    if not label or not code:
        return False

    label_l = label.lower()
    haystack = (topic + " " + " ".join(keywords or []) + " " + content).lower()

    if len(label_l) >= 2 and label_l in haystack:
        return True

    for cand in [topic, *(keywords or [])]:
        cand_l = (cand or "").strip().lower()
        if len(cand_l) >= 2 and cand_l in label_l:
            return True
    return False


def _filter_inline_slots_by_mode(
    inline_slots: list[dict],
    topic: str,
    keywords: list[str],
    content: str,
    mode: str,
    probability: int,
) -> list[dict]:
    """挿入モードに応じて inline アフィリエイト枠を絞り込む。

    - related: label/keyword の関連性で判定 (現状互換)
    - probability: 各枠ごとに probability% の確率で採用
    - always: 中身がある枠は無条件で採用
    """
    valid = [s for s in inline_slots if s.get("code")]
    if not valid:
        return []
    if mode == "always":
        return valid
    if mode == "probability":
        p = max(0, min(100, int(probability or 0))) / 100.0
        return [s for s in valid if random.random() < p]
    return [s for s in valid if _is_affiliate_relevant(s, topic, keywords, content)]


def _insert_inline_affiliates(content: str, slots: list[dict]) -> str:
    """inline 配置のアフィリエイトを h2 セクションの境目に差し込む。

    h2 が 2 つ未満なら末尾に追加。十分にあれば、2 番目以降の h2 の直前へ
    順に挿入していき、記事の流れを切らないようにする。
    """
    if not slots:
        return content

    matches = list(_H2_RE.finditer(content))
    codes = [s["code"] for s in slots if s.get("code")]
    if not codes:
        return content

    if len(matches) < 2:
        return content.rstrip() + "\n\n" + "\n\n".join(codes) + "\n"

    insertion_positions = [m.start() for m in matches[1 : 1 + len(codes)]]

    parts: list[str] = []
    last = 0
    for pos, code in zip(insertion_positions, codes):
        parts.append(content[last:pos])
        parts.append(code.rstrip() + "\n\n")
        last = pos
    parts.append(content[last:])
    return "".join(parts)


def _replace_first_outside_link(
    line: str, keyword: str, url: str
) -> tuple[str, bool]:
    """既存の Markdown リンク [..](..) の外側にある最初の keyword をリンク化する。"""
    excluded = [(m.start(), m.end()) for m in _MD_LINK_RE.finditer(line)]
    for m in re.finditer(re.escape(keyword), line):
        if any(s <= m.start() < e for s, e in excluded):
            continue
        new_line = line[: m.start()] + f"[{keyword}]({url})" + line[m.end() :]
        return new_line, True
    return line, False


def _insert_internal_links(
    content: str, rules: list[dict], max_links: int
) -> str:
    """ルールに従い、本文中の最初の出現箇所のみを Markdown リンクに置換する。

    - 見出し行 / コードフェンス内 / 既存リンク内は対象外
    - 1 ルールにつき最大 1 箇所
    - 合計 max_links 件まで
    """
    if max_links <= 0 or not rules:
        return content

    lines = content.split("\n")
    in_code = False
    used: set[int] = set()
    inserted = 0

    for i, line in enumerate(lines):
        if inserted >= max_links:
            break
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if _HEADING_RE.match(line):
            continue

        current = line
        for idx, rule in enumerate(rules):
            if inserted >= max_links:
                break
            if idx in used:
                continue
            kw = (rule.get("keyword") or "").strip()
            url = (rule.get("url") or "").strip()
            if not kw or not url:
                continue
            new_line, replaced = _replace_first_outside_link(current, kw, url)
            if replaced:
                current = new_line
                used.add(idx)
                inserted += 1
        if current is not line:
            lines[i] = current

    return "\n".join(lines)


def _assemble_article(
    content: str,
    topic: str,
    article_keywords: list[str],
    affiliate_slots: list[dict] | None,
    header_template: str,
    footer_template: str,
    internal_link_enabled: bool,
    internal_link_max: int,
    internal_link_rules: list[dict] | None,
    affiliate_insert_mode: str = "related",
    affiliate_insert_probability: int = 100,
) -> str:
    """生成済み本文にユーザー設定を統合する。

    順序: 内部リンク → inline アフィリエイト → header/footer (定型文 + アフィリ枠)。
    内部リンクを最初に処理するのは、後から差し込む HTML 片を巻き込まないため。
    """
    affiliate_slots = affiliate_slots or []
    internal_link_rules = internal_link_rules or []

    if internal_link_enabled:
        content = _insert_internal_links(
            content, internal_link_rules, internal_link_max
        )

    inline_slots = [
        s
        for s in affiliate_slots
        if s.get("placement") == "inline" and s.get("code")
    ]
    selected_inline = _filter_inline_slots_by_mode(
        inline_slots,
        topic,
        article_keywords,
        content,
        affiliate_insert_mode,
        affiliate_insert_probability,
    )
    if selected_inline:
        content = _insert_inline_affiliates(content, selected_inline)

    header_ads = "\n\n".join(
        s["code"]
        for s in affiliate_slots
        if s.get("placement") == "header" and s.get("code")
    )
    footer_ads = "\n\n".join(
        s["code"]
        for s in affiliate_slots
        if s.get("placement") == "footer" and s.get("code")
    )

    parts: list[str] = []
    if header_template and header_template.strip():
        parts.append(header_template.strip())
    if header_ads:
        parts.append(header_ads)
    parts.append(content.strip())
    if footer_ads:
        parts.append(footer_ads)
    if footer_template and footer_template.strip():
        parts.append(footer_template.strip())

    return "\n\n".join(parts)


class ClaudeService:
    def __init__(self) -> None:
        self._client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        self._model = settings.ANTHROPIC_MODEL

    def generate_article(
        self,
        topic: str,
        keywords: list[str] | None = None,
        tone: str = "desumasu",
        word_count: int = 1500,
        language: str = "ja",
        affiliate_slots: list[dict] | None = None,
        header_template: str = "",
        footer_template: str = "",
        internal_link_enabled: bool = False,
        internal_link_max: int = 0,
        internal_link_rules: list[dict] | None = None,
        affiliate_insert_mode: str = "related",
        affiliate_insert_probability: int = 100,
        seo_boost: bool = False,
        aeo_boost: bool = False,
        news_trends: bool = False,
        fixed_prompt_instructions: str = "",
        past_titles: list[str] | None = None,
    ) -> dict:
        keywords = keywords or []
        past_titles = past_titles or []

        instructions: list[str] = []
        fixed = (fixed_prompt_instructions or "").strip()
        if fixed:
            instructions.append(fixed)
        if past_titles:
            joined_titles = "\n".join(f"- {t}" for t in past_titles if t)
            if joined_titles:
                instructions.append(
                    "以下の記事はすでに作成済みです。これらと同じテーマ・切り口・タイトルは避けて、"
                    "新しい視点・最新トレンド・日常的な切り口で記事を作成してください：\n"
                    f"{joined_titles}"
                )
        if news_trends:
            instructions.append(
                "このキーワードに関する最新トレンド・ニュース・バズワードを積極的に取り入れて、"
                "今読まれる旬な情報として記事に反映してください。"
            )
        if seo_boost:
            instructions.append(
                "【SEO 強化】指定キーワードの密度を 2〜4% を目安に自然に配置し、"
                "h2/h3 の見出し構成を検索意図に沿って整理してください。"
                "meta_description は 120〜160 字で主要キーワードを冒頭に含めること。"
            )
            instructions.append(
                "関連語・共起語も意識的に散りばめ、内部リンクで遷移しやすい段落構成にしてください。"
            )
        if aeo_boost:
            instructions.append(
                "【AEO 強化 (AI 検索最適化)】Perplexity・ChatGPT などの AI 検索エンジンに"
                "回答として拾われやすいよう、各 h2 直下に 1〜2 文の簡潔なサマリー段落を置き、"
                "見出しは Q&A 形式 (例: 『〜とは？』『〜する方法は？』) を含めてください。"
                "本文末尾に FAQ セクション (h2 'よくある質問' 配下に 3〜5 個の Q&A) を追加してください。"
            )

        extra = ("\n\n追加指示:\n- " + "\n- ".join(instructions)) if instructions else ""

        user_prompt = (
            f"テーマ: {topic}\n"
            f"狙うキーワード: {', '.join(keywords) if keywords else '(指定なし)'}\n"
            f"トーン: {tone} — {_tone_instruction(tone)}\n"
            f"目安文字数: {word_count}\n"
            f"言語: {language}\n"
            f"{extra}\n\n"
            "上記の条件に従って 1 本の記事を作り、指定スキーマの JSON で返してください。"
        )

        try:
            resp = self._client.messages.create(
                model=self._model,
                max_tokens=8000,
                system=[
                    {
                        "type": "text",
                        "text": ARTICLE_SYSTEM_PROMPT,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                messages=[{"role": "user", "content": user_prompt}],
            )
        except APIError as e:
            logger.exception("Claude API error during article generation")
            raise RuntimeError(f"Claude API error: {e}") from e

        text = "".join(block.text for block in resp.content if getattr(block, "type", None) == "text")
        try:
            data = json.loads(_strip_to_json(text))
        except json.JSONDecodeError as e:
            logger.error("Claude returned non-JSON: %s", text[:500])
            raise RuntimeError("Claude returned invalid JSON") from e

        for key in ("title", "content", "meta_description", "keywords"):
            if key not in data:
                raise RuntimeError(f"Claude response missing '{key}'")
        if not isinstance(data["keywords"], list):
            data["keywords"] = [str(data["keywords"])]

        data["content"] = _assemble_article(
            content=data["content"],
            topic=topic,
            article_keywords=data["keywords"],
            affiliate_slots=affiliate_slots,
            header_template=header_template,
            footer_template=footer_template,
            internal_link_enabled=internal_link_enabled,
            internal_link_max=internal_link_max,
            internal_link_rules=internal_link_rules,
            affiliate_insert_mode=affiliate_insert_mode,
            affiliate_insert_probability=affiliate_insert_probability,
        )
        # 保存前に Markdown 記号を完全に除去し、見出しは HTML タグに変換する。
        # ここで HTML 化しておくことで、WordPress 投稿・フロント表示・テキスト
        # 出力のいずれの経路でも `##` `**` などが漏れないことを保証する。
        data["content"] = finalize_article_content(data["content"])
        return data

    def convert_to_html(self, text: str) -> str:
        """ユーザーが入力したプレーンテキストを HTML 片に変換する。"""
        if not text or not text.strip():
            return ""
        try:
            resp = self._client.messages.create(
                model=self._model,
                max_tokens=4000,
                system=[
                    {
                        "type": "text",
                        "text": HTML_CONVERT_SYSTEM_PROMPT,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                messages=[
                    {
                        "role": "user",
                        "content": f"次のテキストを HTML に変換してください:\n\n{text}",
                    }
                ],
            )
        except APIError as e:
            logger.exception("Claude API error during HTML conversion")
            raise RuntimeError(f"Claude API error: {e}") from e

        out = "".join(
            block.text for block in resp.content if getattr(block, "type", None) == "text"
        ).strip()
        # 万一フェンスを返してきても剥がす
        fence = re.match(r"^```(?:html)?\s*([\s\S]*?)\s*```$", out)
        if fence:
            return fence.group(1).strip()
        return out

    def answer_faq(self, question: str) -> str:
        try:
            resp = self._client.messages.create(
                model=self._model,
                max_tokens=800,
                system=[
                    {
                        "type": "text",
                        "text": FAQ_SYSTEM_PROMPT,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                messages=[{"role": "user", "content": question}],
            )
        except APIError as e:
            logger.exception("Claude API error during FAQ")
            raise RuntimeError(f"Claude API error: {e}") from e

        return "".join(
            block.text for block in resp.content if getattr(block, "type", None) == "text"
        ).strip()

    def suggest_seo_keywords(self, seed: str, limit: int = 10) -> list[dict]:
        user_prompt = (
            f"シード語: {seed}\n"
            f"このシード語に対する SEO 関連キーワードを {limit} 個提案してください。\n"
            "次のスキーマの JSON 配列のみを出力してください:\n"
            '[{"keyword": string, "search_volume": integer | null, "difficulty": number | null}]\n'
            "search_volume と difficulty は推定で構いません。値が不明なら null。"
        )
        try:
            resp = self._client.messages.create(
                model=self._model,
                max_tokens=1500,
                messages=[{"role": "user", "content": user_prompt}],
            )
        except APIError as e:
            logger.exception("Claude API error during keyword suggestion")
            raise RuntimeError(f"Claude API error: {e}") from e

        text = "".join(block.text for block in resp.content if getattr(block, "type", None) == "text")
        try:
            data = json.loads(_strip_to_json(text))
        except json.JSONDecodeError as e:
            raise RuntimeError("Claude returned invalid JSON for keywords") from e
        if not isinstance(data, list):
            raise RuntimeError("Claude keyword response was not a list")
        return data


claude_service = ClaudeService()
