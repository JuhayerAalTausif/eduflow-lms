"""Module 1: User & Role Management Service."""

from __future__ import annotations

from app.models.domain import User, UserRole
from app.repositories.interfaces import UserRepository


class UserService:
    def __init__(self, user_repo: UserRepository) -> None:
        self.user_repo = user_repo

    def register_user(self, name: str, email: str, role: str) -> User:
        normalized_email = email.strip().lower()
        if not name.strip():
            raise ValueError("User name cannot be empty.")
        try:
            parsed_role = UserRole(role.strip().lower())
        except ValueError as exc:
            raise ValueError(f"Invalid role: {role}") from exc

        if self.user_repo.get_by_email(normalized_email) is not None:
            raise ValueError(f"Email {normalized_email} is already registered.")

        user = User(name=name.strip(), email=normalized_email, role=parsed_role)
        return self.user_repo.create(user)

    def get_user(self, user_id: int) -> User:
        user = self.user_repo.get_by_id(user_id)
        if user is None:
            raise KeyError(f"User {user_id} not found.")
        return user

    def list_users(self, role: str | None = None) -> list[User]:
        users = self.user_repo.list_all()
        if role:
            target = role.strip().lower()
            return [u for u in users if u.role.value == target]
        return users
