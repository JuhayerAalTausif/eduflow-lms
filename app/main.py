"""FastAPI entrypoint for EduFlow LMS."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.database import DEFAULT_DB_PATH, Database
from app.repositories.sqlite_repositories import (
    SQLiteCourseRepository,
    SQLiteUserRepository,
)
from app.services.course_service import CourseService
from app.services.user_service import UserService

APP_METADATA = {
    "name": "EduFlow LMS",
    "version": "0.2.0",
    "description": "Online Learning & Course Management System (CSE 3206)",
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


def create_app(db_path: str | Path = DEFAULT_DB_PATH) -> FastAPI:
    app = FastAPI(
        title=APP_METADATA["name"],
        version=APP_METADATA["version"],
        description=APP_METADATA["description"],
    )

    db = Database(db_path)
    user_repo = SQLiteUserRepository(db)
    course_repo = SQLiteCourseRepository(db)

    user_service = UserService(user_repo)
    course_service = CourseService(course_repo, user_repo)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": APP_METADATA["version"]}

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

    return app


app = create_app()
