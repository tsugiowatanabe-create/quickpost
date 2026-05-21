from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import ArticleStatus


class Article(Base):
    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    meta_description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    keywords: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    genre: Mapped[str | None] = mapped_column(String(100), nullable=True)

    status: Mapped[ArticleStatus] = mapped_column(
        Enum(ArticleStatus, name="article_status_enum", values_callable=lambda x: [e.value for e in x]),
        default=ArticleStatus.DRAFT,
        nullable=False,
    )

    wordpress_post_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    wordpress_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    # 投稿先 WP サイト (複数サイト対応)。レガシー (user_settings) の場合は NULL。
    wp_site_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("wp_sites.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # プランごとの保存期間で自動削除する基準
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(back_populates="articles")
