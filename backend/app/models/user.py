from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import Plan


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)

    plan: Mapped[Plan] = mapped_column(
        Enum(Plan, name="plan_enum", values_callable=lambda x: [e.value for e in x]),
        default=Plan.FREE,
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Stripe サブスクリプション
    stripe_customer_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    stripe_subscription_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    subscription_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    subscription_cancel_at_period_end: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    subscription_current_period_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # 1 ヶ月無料トライアル。登録から 30 日後に設定され、その期間中は Pro 相当の権限が付与される。
    trial_ends_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    @property
    def has_stripe_subscription(self) -> bool:
        return bool(self.stripe_subscription_id)

    @property
    def is_in_trial(self) -> bool:
        """登録から 30 日以内のトライアル期間中であれば True。"""
        if self.trial_ends_at is None:
            return False
        now = datetime.now(self.trial_ends_at.tzinfo) if self.trial_ends_at.tzinfo else datetime.utcnow()
        return now < self.trial_ends_at

    @property
    def trial_days_remaining(self) -> int | None:
        """トライアル残り日数 (切り上げ)。期間外は None。"""
        if not self.trial_ends_at:
            return None
        now = datetime.now(self.trial_ends_at.tzinfo) if self.trial_ends_at.tzinfo else datetime.utcnow()
        if now >= self.trial_ends_at:
            return None
        delta = self.trial_ends_at - now
        days = delta.days + (1 if delta.seconds or delta.microseconds else 0)
        return max(days, 0)

    @property
    def is_trial_ending_soon(self) -> bool:
        """残り 3 日以内ならトライアル終了間近。"""
        remaining = self.trial_days_remaining
        return remaining is not None and 0 < remaining <= 3

    @property
    def effective_plan(self) -> Plan:
        """トライアル期間中は実際の plan に関わらず Pro 相当として扱う。"""
        if self.is_in_trial:
            return Plan.PRO
        return self.plan

    articles: Mapped[list["Article"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    settings: Mapped["UserSettings"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    seo_keywords: Mapped[list["SeoKeyword"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    wp_sites: Mapped[list["WpSite"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    scheduled_articles: Mapped[list["ScheduledArticle"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    eyecatch_images: Mapped[list["EyecatchImage"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
