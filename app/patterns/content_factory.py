"""Creational Pattern: Factory Method for pluggable lesson content items."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, ClassVar

from app.models.domain import Lesson


class ContentItem(ABC):
    """Abstract product created by ContentItemFactory."""

    content_type: str = "generic"

    def __init__(
        self,
        title: str,
        body: str,
        duration_minutes: int = 10,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.title = title.strip()
        self.body = body.strip()
        self.duration_minutes = max(1, int(duration_minutes))
        self.metadata = dict(metadata or {})

    @abstractmethod
    def enrich_metadata(self) -> dict[str, Any]:
        """Return content-type-specific normalized metadata."""

    @abstractmethod
    def render_summary(self) -> str:
        """Return a concise human-readable summary of this content item."""

    def to_lesson(self, course_id: int, order_index: int) -> Lesson:
        return Lesson(
            course_id=course_id,
            title=self.title,
            content_type=self.content_type,
            body=self.body,
            duration_minutes=self.duration_minutes,
            order_index=order_index,
            metadata=self.enrich_metadata(),
        )


class VideoLesson(ContentItem):
    content_type = "video"

    def enrich_metadata(self) -> dict[str, Any]:
        return {
            "resolution": self.metadata.get("resolution", "720p"),
            "stream_url": self.body,
            "captions_available": bool(self.metadata.get("captions_available", True)),
        }

    def render_summary(self) -> str:
        meta = self.enrich_metadata()
        return f"[Video | {meta['resolution']} | {self.duration_minutes}m] {self.title}"


class ArticleLesson(ContentItem):
    content_type = "article"

    def enrich_metadata(self) -> dict[str, Any]:
        word_count = len(self.body.split())
        return {
            "word_count": word_count,
            "reading_level": self.metadata.get("reading_level", "university"),
        }

    def render_summary(self) -> str:
        meta = self.enrich_metadata()
        return f"[Article | {meta['word_count']} words] {self.title}"


class QuizLesson(ContentItem):
    content_type = "quiz"

    def enrich_metadata(self) -> dict[str, Any]:
        return {
            "passing_score": int(self.metadata.get("passing_score", 70)),
            "timed": bool(self.metadata.get("timed", False)),
        }

    def render_summary(self) -> str:
        meta = self.enrich_metadata()
        return f"[Quiz | Pass >= {meta['passing_score']}%] {self.title}"


class ContentItemFactory:
    """Factory Method registry allowing new lesson content types without editing callers."""

    _registry: ClassVar[dict[str, type[ContentItem]]] = {
        "video": VideoLesson,
        "article": ArticleLesson,
        "quiz": QuizLesson,
    }

    @classmethod
    def register_type(cls, content_type: str, item_cls: type[ContentItem]) -> None:
        cls._registry[content_type.strip().lower()] = item_cls

    @classmethod
    def create(
        cls,
        content_type: str,
        title: str,
        body: str,
        duration_minutes: int = 10,
        metadata: dict[str, Any] | None = None,
    ) -> ContentItem:
        key = content_type.strip().lower()
        item_cls = cls._registry.get(key)
        if item_cls is None:
            supported = ", ".join(sorted(cls._registry))
            raise ValueError(
                f"Unsupported lesson content type '{content_type}'. Supported: {supported}"
            )
        return item_cls(
            title=title,
            body=body,
            duration_minutes=duration_minutes,
            metadata=metadata,
        )
