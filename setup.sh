#!/usr/bin/env bash
# =============================================================================
# blog-saas セットアップスクリプト
# - .env.example から .env を生成
# - JWT_SECRET_KEY と FERNET_KEY を自動生成
# - ANTHROPIC_API_KEY / ADMIN_EMAIL / POSTGRES_PASSWORD を対話入力 (任意)
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

ENV_FILE=".env"
ENV_TEMPLATE=".env.example"

if [ ! -f "$ENV_TEMPLATE" ]; then
    echo "ERROR: $ENV_TEMPLATE が見つかりません" >&2
    exit 1
fi

if [ -f "$ENV_FILE" ]; then
    echo ".env は既に存在します。"
    read -r -p "上書きしますか? 既存ファイルは .env.bak にバックアップされます (y/N): " confirm
    case "${confirm:-N}" in
        y|Y|yes|YES)
            cp "$ENV_FILE" "${ENV_FILE}.bak"
            echo "  -> ${ENV_FILE}.bak にバックアップしました"
            ;;
        *)
            echo "中断しました。"
            exit 0
            ;;
    esac
fi

# ---- 鍵生成 ----
gen_jwt_secret() {
    if command -v openssl >/dev/null 2>&1; then
        openssl rand -hex 32
    elif command -v python3 >/dev/null 2>&1; then
        python3 -c "import secrets; print(secrets.token_hex(32))"
    else
        echo "ERROR: openssl も python3 も見つかりません。どちらかをインストールしてください。" >&2
        exit 1
    fi
}

gen_fernet_key() {
    if command -v python3 >/dev/null 2>&1; then
        python3 -c "import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())"
    elif command -v openssl >/dev/null 2>&1; then
        # 32 byte の乱数を urlsafe base64 化 (Fernet 互換)
        openssl rand -base64 32 | tr '+/' '-_'
    else
        echo "ERROR: python3 も openssl も見つかりません" >&2
        exit 1
    fi
}

JWT_SECRET_KEY="$(gen_jwt_secret)"
FERNET_KEY="$(gen_fernet_key)"

# ---- 対話入力 ----
ask() {
    local prompt="$1"
    local default="$2"
    local var
    if [ -n "$default" ]; then
        read -r -p "$prompt [$default]: " var
        echo "${var:-$default}"
    else
        read -r -p "$prompt: " var
        echo "$var"
    fi
}

echo ""
echo "=== 設定値の入力 (Enter でデフォルト) ==="
ADMIN_EMAIL="$(ask "管理者メールアドレス" "admin@example.com")"
POSTGRES_PASSWORD_INPUT="$(ask "Postgres パスワード (空ならランダム生成)" "")"
if [ -z "$POSTGRES_PASSWORD_INPUT" ]; then
    POSTGRES_PASSWORD_INPUT="$(openssl rand -hex 16 2>/dev/null || python3 -c 'import secrets; print(secrets.token_hex(16))')"
    echo "  -> 自動生成しました"
fi
ANTHROPIC_API_KEY_INPUT="$(ask "ANTHROPIC_API_KEY (空のままでも .env は作れます)" "")"

# ---- .env を組み立て ----
# .env.example をコピーした後、各値を sed で置換する
cp "$ENV_TEMPLATE" "$ENV_FILE"

# sed の区切り文字に '|' を使う (値に / が混じる可能性があるため)
# BSD/GNU sed の両対応のため、in-place は使わずパイプで上書き
replace_kv() {
    local key="$1"
    local val="$2"
    # val 内の '|' と '&' をエスケープ
    local esc
    esc=$(printf '%s' "$val" | sed -e 's/[\\|&]/\\&/g')
    # KEY=任意 を KEY=val に置換 (行頭マッチ)
    sed "s|^${key}=.*|${key}=${esc}|" "$ENV_FILE" > "${ENV_FILE}.tmp"
    mv "${ENV_FILE}.tmp" "$ENV_FILE"
}

replace_kv "JWT_SECRET_KEY"    "$JWT_SECRET_KEY"
replace_kv "FERNET_KEY"        "$FERNET_KEY"
replace_kv "POSTGRES_PASSWORD" "$POSTGRES_PASSWORD_INPUT"
replace_kv "ADMIN_EMAIL"       "$ADMIN_EMAIL"
if [ -n "$ANTHROPIC_API_KEY_INPUT" ]; then
    replace_kv "ANTHROPIC_API_KEY" "$ANTHROPIC_API_KEY_INPUT"
fi

chmod 600 "$ENV_FILE"

echo ""
echo "===================================================================="
echo " .env を生成しました ($ENV_FILE, 権限 600)"
echo "  - JWT_SECRET_KEY:    自動生成 (hex 64)"
echo "  - FERNET_KEY:        自動生成 (urlsafe base64 32 byte)"
echo "  - POSTGRES_PASSWORD: 設定済み"
echo "  - ADMIN_EMAIL:       $ADMIN_EMAIL"
if [ -z "$ANTHROPIC_API_KEY_INPUT" ]; then
    echo "  ! ANTHROPIC_API_KEY は未設定。Claude を呼ぶ前に .env を編集してください。"
fi
echo "===================================================================="
echo ""
echo "次のステップ:"
echo "  1. docker compose up -d --build"
echo "  2. (任意) 管理者ユーザーを作成:"
echo "       docker compose exec backend python scripts/seed_admin.py $ADMIN_EMAIL <password>"
echo ""
echo "サービス:"
echo "  - API     : http://localhost:8000/docs"
echo "  - Frontend: http://localhost:5173"
