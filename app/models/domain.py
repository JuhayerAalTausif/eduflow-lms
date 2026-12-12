"""Core domain dataclasses and enums for EduFlow LMS."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


class UserRole(str, Enum):
    STUDENT = "student"
    INSTRUCTOR = "instructor"
    ADMIN = "admin"


@dataclass
class User:
    name: str
    email: str
    role: UserRole
    id: int | None = None
    created_at: str = field(default_factory=utc_now_iso)


@dataclass
class Course:
    title: str
    description: str
    category: str
    level: str
    price: float
    instructor_id: int
    published: bool = True
    id: int | None = None
    created_at: str = field(default_factory=utc_now_iso)


@dataclass
class Lesson:
    course_id: int
    title: str
    content_type: str
    body: str
    duration_minutes: int = 10
    order_index: int = 1
    metadata: dict[str, Any] = field(default_factory=dict)
    id: int | None = None


@dataclass
class Enrollment:
    student_id: int
    course_id: int
    pricing_strategy: str
    amount_paid: float
    transaction_id: str
    id: int | None = None
    enrolled_at: str = field(default_factory=utc_now_iso)


@dataclass
class Quiz:
    course_id: int
    title: str
    questions: list[dict[str, Any]]
    passing_score: float = 70.0
    id: int | None = None


@dataclass
class QuizAttempt:
    quiz_id: int
    student_id: int
    score: float
    passed: bool
    id: int | None = None
    submitted_at: str = field(default_factory=utc_now_iso)


@dataclass
class Certificate:
    student_id: int
    course_id: int
    certificate_code: str
    id: int | None = None
    issued_at: str = field(default_factory=utc_now_iso)


@dataclass
class Notification:
    user_id: int
    event_type: str
    message: str
    id: int | None = None
    created_at: str = field(default_factory=utc_now_iso)
