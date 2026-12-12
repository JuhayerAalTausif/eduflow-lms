"""TDD unit tests for ContentItemFactory (Factory Method creational pattern)."""

import pytest

from app.patterns.content_factory import (
    ArticleLesson,
    ContentItemFactory,
    QuizLesson,
    VideoLesson,
)


def test_factory_creates_video_lesson():
    item = ContentItemFactory.create(
        content_type="video",
        title="Intro to Design Patterns",
        body="https://cdn.eduflow.edu/videos/patterns.mp4",
        duration_minutes=18,
        metadata={"resolution": "1080p"},
    )
    assert isinstance(item, VideoLesson)
    assert "1080p" in item.render_summary()
    lesson = item.to_lesson(course_id=1, order_index=1)
    assert lesson.content_type == "video"
    assert lesson.metadata["resolution"] == "1080p"


def test_factory_creates_article_lesson():
    item = ContentItemFactory.create(
        content_type="article",
        title="SOLID Principles Explained",
        body="The Open/Closed Principle states that software entities should be open for extension.",
        duration_minutes=8,
    )
    assert isinstance(item, ArticleLesson)
    lesson = item.to_lesson(course_id=1, order_index=2)
    assert lesson.content_type == "article"
    assert lesson.metadata["word_count"] >= 10


def test_factory_creates_quiz_lesson():
    item = ContentItemFactory.create(
        content_type="quiz",
        title="Checkpoint Quiz 1",
        body="Complete 5 multiple-choice questions.",
        duration_minutes=15,
        metadata={"passing_score": 80},
    )
    assert isinstance(item, QuizLesson)
    lesson = item.to_lesson(course_id=1, order_index=3)
    assert lesson.metadata["passing_score"] == 80


def test_factory_rejects_unknown_content_type():
    with pytest.raises(ValueError, match="Unsupported lesson content type"):
        ContentItemFactory.create(
            content_type="hologram",
            title="Invalid",
            body="...",
            duration_minutes=5,
        )
