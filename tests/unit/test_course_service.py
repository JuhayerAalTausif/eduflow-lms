"""TDD unit tests for CourseService using mocked repositories."""

from unittest.mock import MagicMock

import pytest

from app.models.domain import Course, Lesson, User, UserRole
from app.services.course_service import CourseService


def test_create_course_requires_instructor_or_admin():
    course_repo = MagicMock()
    user_repo = MagicMock()
    user_repo.get_by_id.return_value = User(
        id=2, name="Student Sam", email="sam@ruet.ac.bd", role=UserRole.STUDENT
    )

    service = CourseService(course_repo, user_repo)
    with pytest.raises(PermissionError, match="Only instructors or admins"):
        service.create_course(
            title="Software Engineering",
            description="Full SDLC",
            category="CS",
            level="Intermediate",
            price=49.0,
            instructor_id=2,
        )
    course_repo.create.assert_not_called()


def test_create_course_success():
    course_repo = MagicMock()
    user_repo = MagicMock()
    user_repo.get_by_id.return_value = User(
        id=1, name="Prof. Hasan", email="hasan@ruet.ac.bd", role=UserRole.INSTRUCTOR
    )
    course_repo.create.side_effect = lambda c: Course(
        id=10,
        title=c.title,
        description=c.description,
        category=c.category,
        level=c.level,
        price=c.price,
        instructor_id=c.instructor_id,
    )

    service = CourseService(course_repo, user_repo)
    created = service.create_course(
        title="Software Engineering",
        description="Full SDLC & Design Patterns",
        category="Computer Science",
        level="Intermediate",
        price=50.0,
        instructor_id=1,
    )
    assert created.id == 10
    assert created.title == "Software Engineering"
    course_repo.create.assert_called_once()


def test_add_lesson_uses_factory_and_auto_orders():
    course_repo = MagicMock()
    user_repo = MagicMock()
    course_repo.get_by_id.return_value = Course(
        id=10,
        title="SE",
        description="Desc",
        category="CS",
        level="Beginner",
        price=0.0,
        instructor_id=1,
    )
    course_repo.list_lessons.return_value = [
        Lesson(id=1, course_id=10, title="L1", content_type="video", body="url", order_index=1)
    ]
    course_repo.add_lesson.side_effect = lambda lesson: Lesson(
        id=2,
        course_id=lesson.course_id,
        title=lesson.title,
        content_type=lesson.content_type,
        body=lesson.body,
        duration_minutes=lesson.duration_minutes,
        order_index=lesson.order_index,
        metadata=lesson.metadata,
    )

    service = CourseService(course_repo, user_repo)
    lesson = service.add_lesson(
        course_id=10,
        title="TDD Deep Dive",
        content_type="article",
        body="Write a failing test first, then make it pass, then refactor.",
        duration_minutes=12,
    )
    assert lesson.id == 2
    assert lesson.order_index == 2
    assert lesson.metadata["word_count"] == 11
