"""管理者ユーザーを作成/昇格させるスクリプト。

使い方:
    docker compose exec backend python scripts/seed_admin.py <email> <password>

既存ユーザーなら is_admin=true に昇格、無ければプロプランで新規作成する。
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.security import hash_password  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.models import Plan, User, UserSettings  # noqa: E402


def seed_admin(email: str, password: str | None) -> int:
    with SessionLocal() as db:
        existing = db.query(User).filter(User.email == email).first()
        if existing is not None:
            existing.is_admin = True
            existing.is_active = True
            if password:
                existing.hashed_password = hash_password(password)
            db.commit()
            print(f"[seed_admin] promoted existing user to admin: {email}")
            return existing.id

        if not password:
            print("[seed_admin] password is required when creating a new user", file=sys.stderr)
            raise SystemExit(2)

        user = User(
            email=email,
            hashed_password=hash_password(password),
            plan=Plan.PRO,
            is_admin=True,
            is_active=True,
        )
        db.add(user)
        db.flush()
        db.add(UserSettings(user_id=user.id))
        db.commit()
        db.refresh(user)
        print(f"[seed_admin] created admin user: {email} (id={user.id}, plan=pro)")
        return user.id


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or promote an admin user")
    parser.add_argument("email", help="admin email")
    parser.add_argument(
        "password",
        nargs="?",
        help="password (required for new user; optional when promoting existing user)",
    )
    args = parser.parse_args()
    seed_admin(args.email, args.password)


if __name__ == "__main__":
    main()
