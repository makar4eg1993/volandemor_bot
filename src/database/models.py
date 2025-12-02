"""
Модели базы данных
"""
from datetime import datetime
from enum import Enum
from typing import List, Optional

from sqlalchemy import String, Text, DateTime, ForeignKey, Boolean, Integer
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Базовый класс для всех моделей"""
    pass


class SourceType(str, Enum):
    """Типы источников контента"""
    YOUTUBE = "youtube"
    INSTAGRAM = "instagram"
    TIKTOK = "tiktok"


class ContentStatus(str, Enum):
    """Статусы контента"""
    PENDING = "pending"      # Ожидает модерации
    APPROVED = "approved"    # Одобрен
    REJECTED = "rejected"    # Отклонен
    PUBLISHED = "published"  # Опубликован


class Source(Base):
    """Модель источника контента"""

    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    type: Mapped[SourceType]
    url: Mapped[str] = mapped_column(String(500), unique=True)
    keywords: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    content: Mapped[List["Content"]] = relationship(back_populates="source", cascade="all, delete-orphan")


class Content(Base):
    """Модель контента"""

    __tablename__ = "content"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"))
    title: Mapped[str] = mapped_column(String(500))
    description: Mapped[str] = mapped_column(Text, default="")
    url: Mapped[str] = mapped_column(String(500), unique=True)
    video_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)  # ← Добавлено
    status: Mapped[ContentStatus] = mapped_column(default=ContentStatus.PENDING)
    topic_id: Mapped[Optional[int]] = mapped_column(ForeignKey("topics.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    source: Mapped["Source"] = relationship(back_populates="content")
    topic: Mapped[Optional["Topic"]] = relationship(back_populates="content")


class Topic(Base):
    """Модель темы в группе Telegram"""

    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_topic_id: Mapped[int] = mapped_column(Integer, unique=True)
    name: Mapped[str] = mapped_column(String(200))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    content: Mapped[List["Content"]] = relationship(back_populates="topic")