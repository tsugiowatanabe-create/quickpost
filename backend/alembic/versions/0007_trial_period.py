"""Quickpost: users.trial_ends_at (1 ヶ月無料トライアル)

Revision ID: 0007_trial_period
Revises: 0006_stripe_subscription_fields
Create Date: 2026-05-21

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0007_trial_period"
down_revision: Union[str, None] = "0006_stripe_subscription_fields"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("trial_ends_at", sa.DateTime(timezone=True), nullable=True),
    )
    # 既存ユーザーはトライアル対象外なので NULL のままにする。
    # 新規登録ユーザーには auth.register で created_at + 30 日が設定される。


def downgrade() -> None:
    op.drop_column("users", "trial_ends_at")
