"""SendGrid を用いたトランザクションメール送信サービス。

`SENDGRID_API_KEY` が未設定の場合は送信を試みず警告ログのみを出す
(開発環境でもアプリが落ちないようにするため)。
"""

from __future__ import annotations

import logging
from datetime import datetime

from app.config import settings

logger = logging.getLogger(__name__)


def _login_url() -> str:
    base = (settings.FRONTEND_BASE_URL or "http://localhost:5173").rstrip("/")
    return f"{base}/login"


def _pricing_url() -> str:
    base = (settings.FRONTEND_BASE_URL or "http://localhost:5173").rstrip("/")
    return f"{base}/pricing"


def _format_date(dt: datetime | None) -> str:
    if not dt:
        return "—"
    return dt.strftime("%Y-%m-%d")


def _send(to_email: str, subject: str, plain_text: str, html: str) -> bool:
    """SendGrid へ実送信。失敗しても例外は伝播させずに False を返す。"""
    if not settings.SENDGRID_API_KEY:
        logger.warning(
            "SendGrid skipped (SENDGRID_API_KEY missing) to=%s subject=%s",
            to_email, subject,
        )
        return False
    if not settings.FROM_EMAIL:
        logger.warning("SendGrid skipped (FROM_EMAIL missing) to=%s", to_email)
        return False

    try:
        from sendgrid import SendGridAPIClient  # type: ignore
        from sendgrid.helpers.mail import Mail  # type: ignore
    except ImportError:
        logger.exception("sendgrid package not installed; cannot send mail")
        return False

    try:
        message = Mail(
            from_email=settings.FROM_EMAIL,
            to_emails=to_email,
            subject=subject,
            plain_text_content=plain_text,
            html_content=html,
        )
        sg = SendGridAPIClient(settings.SENDGRID_API_KEY)
        resp = sg.send(message)
        ok = 200 <= int(getattr(resp, "status_code", 0)) < 300
        if not ok:
            logger.warning(
                "SendGrid non-2xx to=%s status=%s body=%s",
                to_email, resp.status_code, getattr(resp, "body", b""),
            )
        return ok
    except Exception:  # SendGrid 例外は呼び出し元を落とさない
        logger.exception("SendGrid send failed to=%s subject=%s", to_email, subject)
        return False


# ============================================================
# 1) 新規登録確認メール
# ============================================================
def send_welcome_email(to_email: str, trial_ends_at: datetime | None) -> bool:
    subject = "Quickpostへようこそ！1ヶ月間プロ機能を無料でお試しください"
    login = _login_url()
    trial_str = _format_date(trial_ends_at)
    plain = (
        f"Quickpost へのご登録ありがとうございます！\n\n"
        f"ご登録の瞬間から 1 ヶ月間、プロプランの全機能を無料でお試しいただけます。\n\n"
        f"■ トライアル期間: 本日〜{trial_str}\n"
        f"■ ログイン: {login}\n\n"
        "主要機能\n"
        " - AI 記事の自動生成 (Claude による SEO 構造記事)\n"
        " - 複数 WordPress サイト連携 (最大 5 サイト)\n"
        " - 投稿カレンダーで予約投稿\n"
        " - 1 日 1 回 自動投稿 (プロ機能)\n"
        " - アイキャッチ画像の自動セット\n\n"
        "ぜひすべての機能をご活用ください。"
    )
    html = f"""
    <div style="font-family:sans-serif;line-height:1.7;color:#222;max-width:560px">
      <h2>Quickpost へようこそ！</h2>
      <p>ご登録ありがとうございます。本日から <strong>1 ヶ月間</strong>、プロプランの全機能を無料でお試しいただけます。</p>
      <p>
        <strong>■ トライアル期間:</strong> 本日 〜 {trial_str}<br>
        <strong>■ ログイン:</strong> <a href="{login}">{login}</a>
      </p>
      <h3>Quickpost でできること</h3>
      <ul>
        <li>AI 記事の自動生成 (Claude による SEO 構造記事)</li>
        <li>複数 WordPress サイト連携 (最大 5 サイト)</li>
        <li>投稿カレンダーで予約投稿</li>
        <li>1 日 1 回 自動投稿 (プロ機能)</li>
        <li>アイキャッチ画像の自動セット</li>
      </ul>
      <p>ぜひすべての機能をご活用ください。</p>
    </div>
    """
    return _send(to_email, subject, plain, html)


# ============================================================
# 2) トライアル終了 3 日前通知メール
# ============================================================
def send_trial_ending_email(to_email: str, trial_ends_at: datetime | None) -> bool:
    subject = "トライアル期間終了まで3日です"
    pricing = _pricing_url()
    trial_str = _format_date(trial_ends_at)
    plain = (
        f"Quickpost のトライアル期間が {trial_str} に終了します (あと約 3 日)。\n\n"
        "終了後も継続してご利用いただくには、有料プランへのご登録をお願いいたします。\n\n"
        " - Standard ¥980 / 月 (月 50 記事 / 90 日保存)\n"
        " - Pro ¥2,980 / 月 (月 200 記事 / 無制限保存 / 1 日 1 回 自動投稿)\n\n"
        f"プラン登録ページ: {pricing}\n"
    )
    html = f"""
    <div style="font-family:sans-serif;line-height:1.7;color:#222;max-width:560px">
      <h2>トライアル期間終了まで <span style="color:#c0392b">3 日</span> です</h2>
      <p>Quickpost のトライアル期間が <strong>{trial_str}</strong> に終了します。</p>
      <p>引き続きすべての機能をご利用いただくには、有料プランへのご登録をお願いいたします。</p>
      <ul>
        <li><strong>Standard ¥980 / 月</strong>: 月 50 記事 / 90 日保存</li>
        <li><strong>Pro ¥2,980 / 月</strong>: 月 200 記事 / 無制限保存 / 1 日 1 回 自動投稿</li>
      </ul>
      <p>
        <a href="{pricing}"
           style="display:inline-block;background:#5b6cff;color:#fff;padding:10px 20px;border-radius:6px;text-decoration:none">
          プランを選んで継続する
        </a>
      </p>
    </div>
    """
    return _send(to_email, subject, plain, html)


# ============================================================
# 3) サブスクリプション開始完了メール
# ============================================================
def send_subscription_started_email(
    to_email: str,
    plan_label: str,
    price_label: str,
    next_billing_at: datetime | None,
) -> bool:
    subject = "Quickpostプロプランへようこそ"
    next_str = _format_date(next_billing_at)
    plain = (
        f"Quickpost {plan_label} プランへのご登録が完了しました。\n\n"
        f"■ プラン: {plan_label} ({price_label})\n"
        f"■ 次回請求日: {next_str}\n\n"
        "今後ともよろしくお願いいたします。"
    )
    html = f"""
    <div style="font-family:sans-serif;line-height:1.7;color:#222;max-width:560px">
      <h2>Quickpost {plan_label} プランへようこそ</h2>
      <p>ご登録が完了しました。引き続きすべての機能をお楽しみください。</p>
      <ul>
        <li><strong>プラン:</strong> {plan_label} ({price_label})</li>
        <li><strong>次回請求日:</strong> {next_str}</li>
      </ul>
      <p>領収書は Stripe から自動でメールが送信されます。</p>
    </div>
    """
    return _send(to_email, subject, plain, html)


# ============================================================
# 4) 解約完了メール
# ============================================================
def send_subscription_canceled_email(
    to_email: str,
    access_until: datetime | None,
) -> bool:
    subject = "サブスクリプションを解約しました"
    until_str = _format_date(access_until)
    pricing = _pricing_url()
    plain = (
        "Quickpost のサブスクリプションを解約いたしました。\n\n"
        f"■ ご利用可能期間: {until_str} まで\n"
        "  この期間まで現在のプランの全機能をご利用いただけます。\n"
        "  期間終了後は Free プランへ自動的に移行します。\n\n"
        f"再登録はいつでも下記ページから可能です: {pricing}\n\n"
        "ご利用ありがとうございました。"
    )
    html = f"""
    <div style="font-family:sans-serif;line-height:1.7;color:#222;max-width:560px">
      <h2>サブスクリプションを解約しました</h2>
      <p>Quickpost のサブスクリプションを解約いたしました。</p>
      <p><strong>ご利用可能期間:</strong> {until_str} まで<br>
      この期間まで現在のプランの全機能をご利用いただけます。期間終了後は Free プランへ自動的に移行します。</p>
      <p>再登録はいつでも下記ページから可能です。</p>
      <p>
        <a href="{pricing}"
           style="display:inline-block;background:#5b6cff;color:#fff;padding:10px 20px;border-radius:6px;text-decoration:none">
          再登録ページへ
        </a>
      </p>
      <p>ご利用ありがとうございました。</p>
    </div>
    """
    return _send(to_email, subject, plain, html)
