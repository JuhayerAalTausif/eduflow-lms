"""Modules 2 & 3: Course Management & Lesson Content Service."""

from __future__ import annotations

from typing import Any

from app.models.domain import Course, Lesson, UserRole
from app.patterns.content_factory import ContentItemFactory
from app.repositories.interfaces import CourseRepository, UserRepository


class CourseService:
    def __init__(
        self, course_repo: CourseRepository, user_repo: UserRepository
    ) -> None:
        self.course_repo = course_repo
        self.user_repo = user_repo

    def create_course(
        self,
        title: str,
        description: str,
        category: str,
        level: str,
        price: float,
        instructor_id: int,
    ) -> Course:
        if not title.strip():
            raise ValueError("Course title cannot be empty.")
        if price < 0:
            raise ValueError("Course price cannot be negative.")

        instructor = self.user_repo.get_by_id(instructor_id)
        if instructor is None:
            raise KeyError(f"Instructor {instructor_id} not found.")
        if instructor.role not in (UserRole.INSTRUCTOR, UserRole.ADMIN):
            raise PermissionError("Only instructors or admins can create courses.")

        course = Course(
            title=title.strip(),
            description=description.strip(),
            category=category.strip(),
            level=level.strip(),
            price=round(float(price), 2),
            instructor_id=instructor_id,
        )
        return self.course_repo.create(course)

    def get_course(self, course_id: int) -> Course:
        course = self.course_repo.get_by_id(course_id)
        if course is None:
            raise KeyError(f"Course {course_id} not found.")
        return course

    def list_courses(
        self, category: str | None = None, search: str | None = None
    ) -> list[Course]:
        return self.course_repo.list_all(category=category, search=search)

    def add_lesson(
        self,
        course_id: int,
        title: str,
        content_type: str,
        body: str,
        duration_minutes: int = 10,
        metadata: dict[str, Any] | None = None,
    ) -> Lesson:
        self.get_course(course_id)
        existing = self.course_repo.list_lessons(course_id)
        next_order = len(existing) + 1

        content_item = ContentItemFactory.create(
            content_type=content_type,
            title=title,
            body=body,
            duration_minutes=duration_minutes,
            metadata=metadata,
        )
        lesson = content_item.to_lesson(course_id=course_id, order_index=next_order)
        return self.course_repo.add_lesson(lesson)

    def list_lessons(self, course_id: int) -> list[Lesson]:
        self.get_course(course_id)
        return self.course_repo.list_lessons(course_id)
