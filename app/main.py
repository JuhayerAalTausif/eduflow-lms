"""FastAPI entrypoint for EduFlow LMS."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.database import DEFAULT_DB_PATH, Database
from app.repositories.sqlite_repositories import SQLiteUserRepository
from app.services.user_service import UserService

APP_METADATA = {
    "name": "EduFlow LMS",
    "version": "0.1.0",
    "description": "Online Learning & Course Management System (CSE 3206)",
}


class UserCreateRequest(BaseModel):
    name: str
    email: str
    role: str = "student"


def create_app(db_path: str | Path = DEFAULT_DB_PATH) -> FastAPI:
    app = FastAPI(
        title=APP_METADATA["name"],
        version=APP_METADATA["version"],
        description=APP_METADATA["description"],
    )

    db = Database(db_path)
    user_repo = SQLiteUserRepository(db)
    user_service = UserService(user_repo)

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

    return app


app = create_app()
