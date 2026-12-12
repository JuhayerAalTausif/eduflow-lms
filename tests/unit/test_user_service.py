"""TDD unit tests for UserService using a mocked UserRepository."""

from unittest.mock import MagicMock

import pytest

from app.models.domain import User, UserRole
from app.services.user_service import UserService


def test_register_student_success():
    mock_repo = MagicMock()
    mock_repo.get_by_email.return_value = None
    mock_repo.create.return_value = User(
        id=1, name="Ayesha Rahman", email="ayesha@ruet.ac.bd", role=UserRole.STUDENT
    )

    service = UserService(mock_repo)
    user = service.register_user("Ayesha Rahman", "ayesha@ruet.ac.bd", "student")

    assert user.id == 1
    assert user.role == UserRole.STUDENT
    mock_repo.get_by_email.assert_called_once_with("ayesha@ruet.ac.bd")
    mock_repo.create.assert_called_once()


def test_register_duplicate_email_raises_value_error():
    mock_repo = MagicMock()
    mock_repo.get_by_email.return_value = User(
        id=1, name="Existing", email="dup@ruet.ac.bd", role=UserRole.STUDENT
    )

    service = UserService(mock_repo)
    with pytest.raises(ValueError, match="already registered"):
        service.register_user("New User", "dup@ruet.ac.bd", "student")

    mock_repo.create.assert_not_called()


def test_register_invalid_role_raises_value_error():
    mock_repo = MagicMock()
    service = UserService(mock_repo)

    with pytest.raises(ValueError, match="Invalid role"):
        service.register_user("Bob", "bob@ruet.ac.bd", "superhero")


def test_get_user_not_found_raises_key_error():
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = None
    service = UserService(mock_repo)

    with pytest.raises(KeyError, match="User 99 not found"):
        service.get_user(99)


def test_list_users_filters_by_role():
    mock_repo = MagicMock()
    mock_repo.list_all.return_value = [
        User(id=1, name="Dr. Karim", email="karim@ruet.ac.bd", role=UserRole.INSTRUCTOR),
        User(id=2, name="Nadia", email="nadia@ruet.ac.bd", role=UserRole.STUDENT),
    ]
    service = UserService(mock_repo)

    instructors = service.list_users(role="instructor")
    assert len(instructors) == 1
    assert instructors[0].name == "Dr. Karim"
