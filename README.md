# blog-saas

AIで記事を自動生成し、WordPress に直接投稿できる SaaS。

## スタック

- バックエンド: FastAPI (Python)
- フロントエンド: React + Vite
- DB: PostgreSQL 16
- AI: Claude API (`claude-sonnet-4-5`)
- 配備想定: DigitalOcean Ubuntu 22.04 / Docker Compose

## ディレクトリ構成

```
blog-saas/
├── backend/                FastAPI アプリ
│   ├── app/
│   │   ├── api/            ルーター (auth / articles / settings / seo / admin / faq)
│   │   ├── core/           security / encryption / dependencies
│   │   ├── models/         SQLAlchemy モデル
│   │   ├── schemas/        Pydantic スキーマ
│   │   ├── services/       claude_service / wordpress_service / seo_service
│   │   └── utils/
│   ├── alembic/            マイグレーション
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/               React アプリ
│   ├── src/
│   │   ├── components/
│   │   ├── pages/          login / dashboard / generate / articles / settings / admin / faq
│   │   ├── services/       APIクライアント
│   │   ├── hooks/
│   │   ├── contexts/
│   │   └── utils/
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
├── .env.example
└── README.md
```

## セットアップ

```bash
# 1) .env を生成 (JWT_SECRET_KEY と FERNET_KEY を自動生成)
./setup.sh

# 2) 起動 (backend コンテナが alembic upgrade head を自動実行)
docker compose up -d --build

# 3) 管理者ユーザーを作成 (任意。一般ユーザーで登録した後に昇格でも可)
docker compose exec backend python scripts/seed_admin.py admin@example.com 'password'
```

- API: http://localhost:8000 (Swagger: `/docs`)
- Frontend: http://localhost:5173

### よく使うコマンド

```bash
# ログ確認
docker compose logs -f backend

# DB マイグレーション (新しい revision を作る場合)
docker compose exec backend alembic revision --autogenerate -m "msg"
docker compose exec backend alembic upgrade head

# 既存ユーザーを管理者に昇格
docker compose exec backend python scripts/seed_admin.py user@example.com
```

## フェーズ1スコープ

- users / articles / user_settings / seo_keywords テーブル
- 認証 / 記事 / 設定 / SEO / 管理者 / FAQ API
- Claude / WordPress / SEO サービス層
- ログイン / ダッシュボード / 生成 / 一覧 / 設定 / 管理 / FAQ 画面
- JWT 認証 + Fernet 暗号化 + プラン別レート制限
