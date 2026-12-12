"""FastAPI entrypoint for EduFlow LMS."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.database import DEFAULT_DB_PATH, Database
from app.patterns.event_bus import (
    AnalyticsObserver,
    CourseEventBus,
    NotificationObserver,
)
from app.patterns.payment_adapter import StripePaymentAdapter
from app.repositories.sqlite_repositories import (
    SQLiteCertificateRepository,
    SQLiteCourseRepository,
    SQLiteEnrollmentRepository,
    SQLiteNotificationRepository,
    SQLiteQuizRepository,
    SQLiteUserRepository,
)
from app.services.course_service import CourseService
from app.services.enrollment_service import EnrollmentService
from app.services.quiz_service import QuizService
from app.services.user_service import UserService

APP_METADATA = {
    "name": "EduFlow LMS",
    "version": "0.4.0",
    "description": "Online Learning & Course Management System (RUET CSE 3206) — Courses, Quizzes & Certificates",
    "maintainer": "Juhayer Al Tausif",
}


class UserCreateRequest(BaseModel):
    name: str
    email: str
    role: str = "student"


class CourseCreateRequest(BaseModel):
    title: str
    description: str
    category: str = "Computer Science"
    level: str = "Intermediate"
    price: float = 0.0
    instructor_id: int


class LessonCreateRequest(BaseModel):
    title: str
    content_type: str = "video"
    body: str
    duration_minutes: int = 10
    metadata: dict[str, Any] = Field(default_factory=dict)


class EnrollmentCreateRequest(BaseModel):
    student_id: int
    course_id: int
    pricing_strategy: str = "standard"


class LessonCompleteRequest(BaseModel):
    student_id: int


class QuizCreateRequest(BaseModel):
    title: str
    passing_score: float = 70.0
    questions: list[dict[str, Any]]


class QuizAttemptRequest(BaseModel):
    student_id: int
    answers: list[int]


def create_app(db_path: str | Path = DEFAULT_DB_PATH) -> FastAPI:
    app = FastAPI(
        title=APP_METADATA["name"],
        version=APP_METADATA["version"],
        description=APP_METADATA["description"],
    )

    db = Database(db_path)
    user_repo = SQLiteUserRepository(db)
    course_repo = SQLiteCourseRepository(db)
    enrollment_repo = SQLiteEnrollmentRepository(db)
    quiz_repo = SQLiteQuizRepository(db)
    cert_repo = SQLiteCertificateRepository(db)
    notification_repo = SQLiteNotificationRepository(db)

    event_bus = CourseEventBus()
    notif_observer = NotificationObserver(notification_repo)
    analytics_observer = AnalyticsObserver()
    event_bus.subscribe("*", notif_observer)
    event_bus.subscribe("*", analytics_observer)

    payment_gateway = StripePaymentAdapter()

    user_service = UserService(user_repo)
    course_service = CourseService(course_repo, user_repo)
    enrollment_service = EnrollmentService(
        enrollment_repo=enrollment_repo,
        course_repo=course_repo,
        user_repo=user_repo,
        payment_gateway=payment_gateway,
        event_bus=event_bus,
    )
    quiz_service = QuizService(
        quiz_repo=quiz_repo,
        cert_repo=cert_repo,
        course_repo=course_repo,
        enrollment_repo=enrollment_repo,
        user_repo=user_repo,
        event_bus=event_bus,
    )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": APP_METADATA["version"]}

    @app.get("/api/stats")
    def stats() -> dict[str, int]:
        return {
            "users": len(user_service.list_users()),
            "courses": len(course_service.list_courses()),
            "enrollments": len(enrollment_service.list_all_enrollments()),
            "notifications": len(notification_repo.list_recent(limit=100)),
        }

    @app.post("/api/users", status_code=201)
    def register_user(payload: UserCreateRequest) -> dict:
        try:
            user = user_service.register_user(payload.name, payload.email, payload.role)
            return asdict(user)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/users")
    def list_users(role: str | None = None) -> list[dict]:
        return [asdict(u) for u in user_service.list_users(role=role)]

    @app.post("/api/courses", status_code=201)
    def create_course(payload: CourseCreateRequest) -> dict:
        try:
            course = course_service.create_course(
                title=payload.title,
                description=payload.description,
                category=payload.category,
                level=payload.level,
                price=payload.price,
                instructor_id=payload.instructor_id,
            )
            return asdict(course)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/courses")
    def list_courses(
        category: str | None = None, search: str | None = None
    ) -> list[dict]:
        return [
            asdict(c)
            for c in course_service.list_courses(category=category, search=search)
        ]

    @app.post("/api/courses/{course_id}/lessons", status_code=201)
    def add_lesson(course_id: int, payload: LessonCreateRequest) -> dict:
        try:
            lesson = course_service.add_lesson(
                course_id=course_id,
                title=payload.title,
                content_type=payload.content_type,
                body=payload.body,
                duration_minutes=payload.duration_minutes,
                metadata=payload.metadata,
            )
            return asdict(lesson)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/courses/{course_id}/lessons")
    def list_lessons(course_id: int) -> list[dict]:
        try:
            return [asdict(lesson) for lesson in course_service.list_lessons(course_id)]
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/enrollments", status_code=201)
    def enroll(payload: EnrollmentCreateRequest) -> dict:
        try:
            enrollment = enrollment_service.enroll_student(
                student_id=payload.student_id,
                course_id=payload.course_id,
                pricing_strategy=payload.pricing_strategy,
            )
            return asdict(enrollment)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=402, detail=str(exc)) from exc

    @app.get("/api/enrollments")
    def list_enrollments(student_id: int | None = None) -> list[dict]:
        if student_id is not None:
            return [
                asdict(e)
                for e in enrollment_service.list_student_enrollments(student_id)
            ]
        return [asdict(e) for e in enrollment_service.list_all_enrollments()]

    @app.post("/api/lessons/{lesson_id}/complete")
    def complete_lesson(lesson_id: int, payload: LessonCompleteRequest) -> dict:
        try:
            return enrollment_service.complete_lesson(payload.student_id, lesson_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    @app.get("/api/courses/{course_id}/progress/{student_id}")
    def get_progress(course_id: int, student_id: int) -> dict:
        return enrollment_service.get_course_progress(student_id, course_id)

    @app.get("/api/notifications")
    def list_notifications(user_id: int | None = None) -> list[dict]:
        if user_id is not None:
            return [asdict(n) for n in notification_repo.list_by_user(user_id)]
        return [asdict(n) for n in notification_repo.list_recent()]

    @app.post("/api/courses/{course_id}/quizzes", status_code=201)
    def create_quiz(course_id: int, payload: QuizCreateRequest) -> dict:
        try:
            quiz = quiz_service.create_quiz(
                course_id=course_id,
                title=payload.title,
                questions=payload.questions,
                passing_score=payload.passing_score,
            )
            return asdict(quiz)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/courses/{course_id}/quizzes")
    def list_quizzes(course_id: int) -> list[dict]:
        return [asdict(q) for q in quiz_service.list_quizzes(course_id)]

    @app.post("/api/quizzes/{quiz_id}/attempts")
    def submit_quiz_attempt(quiz_id: int, payload: QuizAttemptRequest) -> dict:
        try:
            res = quiz_service.submit_attempt(
                quiz_id=quiz_id, student_id=payload.student_id, answers=payload.answers
            )
            return {
                "attempt": asdict(res["attempt"]),
                "certificate": asdict(res["certificate"]) if res["certificate"] else None,
            }
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    @app.get("/api/certificates/{student_id}")
    def list_certificates(student_id: int) -> list[dict]:
        return [asdict(c) for c in quiz_service.list_certificates(student_id)]

    static_dir = Path(__file__).parent / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=static_dir), name="static")

        @app.get("/")
        def serve_index() -> FileResponse:
            return FileResponse(static_dir / "index.html")

    return app


app = create_app()
