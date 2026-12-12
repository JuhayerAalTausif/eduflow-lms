"""Abstract repository interfaces (Repository Structural Pattern)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.models.domain import (
    Certificate,
    Course,
    Enrollment,
    Lesson,
    Notification,
    Quiz,
    QuizAttempt,
    User,
)


class UserRepository(ABC):
    @abstractmethod
    def create(self, user: User) -> User: ...

    @abstractmethod
    def get_by_id(self, user_id: int) -> User | None: ...

    @abstractmethod
    def get_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    def list_all(self) -> list[User]: ...


class CourseRepository(ABC):
    @abstractmethod
    def create(self, course: Course) -> Course: ...

    @abstractmethod
    def get_by_id(self, course_id: int) -> Course | None: ...

    @abstractmethod
    def list_all(
        self, category: str | None = None, search: str | None = None
    ) -> list[Course]: ...

    @abstractmethod
    def add_lesson(self, lesson: Lesson) -> Lesson: ...

    @abstractmethod
    def list_lessons(self, course_id: int) -> list[Lesson]: ...

    @abstractmethod
    def get_lesson(self, lesson_id: int) -> Lesson | None: ...


class EnrollmentRepository(ABC):
    @abstractmethod
    def create(self, enrollment: Enrollment) -> Enrollment: ...

    @abstractmethod
    def get_by_student_and_course(
        self, student_id: int, course_id: int
    ) -> Enrollment | None: ...

    @abstractmethod
    def list_by_student(self, student_id: int) -> list[Enrollment]: ...

    @abstractmethod
    def list_all(self) -> list[Enrollment]: ...

    @abstractmethod
    def mark_lesson_complete(self, student_id: int, lesson_id: int) -> bool: ...

    @abstractmethod
    def list_completed_lesson_ids(self, student_id: int, course_id: int) -> list[int]: ...


class QuizRepository(ABC):
    @abstractmethod
    def create_quiz(self, quiz: Quiz) -> Quiz: ...

    @abstractmethod
    def get_quiz(self, quiz_id: int) -> Quiz | None: ...

    @abstractmethod
    def list_by_course(self, course_id: int) -> list[Quiz]: ...

    @abstractmethod
    def record_attempt(self, attempt: QuizAttempt) -> QuizAttempt: ...

    @abstractmethod
    def list_attempts(self, student_id: int, quiz_id: int) -> list[QuizAttempt]: ...


class CertificateRepository(ABC):
    @abstractmethod
    def create(self, certificate: Certificate) -> Certificate: ...

    @abstractmethod
    def get_by_student_and_course(
        self, student_id: int, course_id: int
    ) -> Certificate | None: ...

    @abstractmethod
    def list_by_student(self, student_id: int) -> list[Certificate]: ...


class NotificationRepository(ABC):
    @abstractmethod
    def create(self, notification: Notification) -> Notification: ...

    @abstractmethod
    def list_by_user(self, user_id: int) -> list[Notification]: ...

    @abstractmethod
    def list_recent(self, limit: int = 20) -> list[Notification]: ...
