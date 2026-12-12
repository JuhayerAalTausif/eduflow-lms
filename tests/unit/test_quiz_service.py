"""TDD unit tests for QuizService & automatic Certificate issuance."""

from unittest.mock import MagicMock

import pytest

from app.models.domain import (
    Certificate,
    Course,
    Enrollment,
    Quiz,
    QuizAttempt,
    User,
    UserRole,
)
from app.patterns.event_bus import CourseEventBus
from app.services.quiz_service import QuizService


def _build_quiz_service():
    quiz_repo = MagicMock()
    cert_repo = MagicMock()
    course_repo = MagicMock()
    enrollment_repo = MagicMock()
    user_repo = MagicMock()
    event_bus = MagicMock(spec=CourseEventBus)
    service = QuizService(
        quiz_repo=quiz_repo,
        cert_repo=cert_repo,
        course_repo=course_repo,
        enrollment_repo=enrollment_repo,
        user_repo=user_repo,
        event_bus=event_bus,
    )
    return service, quiz_repo, cert_repo, course_repo, enrollment_repo, user_repo, event_bus


def test_submit_quiz_pass_issues_certificate_and_publishes_event():
    service, quiz_repo, cert_repo, course_repo, enrollment_repo, user_repo, event_bus = (
        _build_quiz_service()
    )
    quiz_repo.get_quiz.return_value = Quiz(
        id=1,
        course_id=10,
        title="Patterns Final",
        passing_score=70.0,
        questions=[
            {"prompt": "Which pattern creates objects?", "options": ["Factory", "Observer"], "answer": 0},
            {"prompt": "Which pattern swaps algorithms?", "options": ["Adapter", "Strategy"], "answer": 1},
        ],
    )
    enrollment_repo.get_by_student_and_course.return_value = Enrollment(
        id=1,
        student_id=5,
        course_id=10,
        pricing_strategy="standard",
        amount_paid=50.0,
        transaction_id="ch_123",
    )
    user_repo.get_by_id.return_value = User(
        id=5, name="Nadia", email="nadia@ruet.ac.bd", role=UserRole.STUDENT
    )
    course_repo.get_by_id.return_value = Course(
        id=10,
        title="Software Engineering",
        description="SDLC",
        category="CS",
        level="Intermediate",
        price=50.0,
        instructor_id=1,
    )
    quiz_repo.record_attempt.side_effect = lambda a: QuizAttempt(
        id=1, quiz_id=a.quiz_id, student_id=a.student_id, score=a.score, passed=a.passed
    )
    cert_repo.get_by_student_and_course.return_value = None
    cert_repo.create.side_effect = lambda c: Certificate(
        id=1, student_id=c.student_id, course_id=c.course_id, certificate_code=c.certificate_code
    )

    result = service.submit_attempt(quiz_id=1, student_id=5, answers=[0, 1])

    assert result["attempt"].score == 100.0
    assert result["attempt"].passed is True
    assert result["certificate"] is not None
    assert result["certificate"].certificate_code.startswith("EDUFLOW-")
    cert_repo.create.assert_called_once()
    event_bus.publish.assert_called_once()


def test_submit_quiz_fail_does_not_issue_certificate():
    service, quiz_repo, cert_repo, course_repo, enrollment_repo, user_repo, event_bus = (
        _build_quiz_service()
    )
    quiz_repo.get_quiz.return_value = Quiz(
        id=1,
        course_id=10,
        title="Patterns Final",
        passing_score=70.0,
        questions=[
            {"prompt": "Q1", "options": ["A", "B"], "answer": 0},
            {"prompt": "Q2", "options": ["A", "B"], "answer": 1},
        ],
    )
    enrollment_repo.get_by_student_and_course.return_value = Enrollment(
        id=1,
        student_id=5,
        course_id=10,
        pricing_strategy="standard",
        amount_paid=50.0,
        transaction_id="ch_123",
    )
    user_repo.get_by_id.return_value = User(
        id=5, name="Nadia", email="nadia@ruet.ac.bd", role=UserRole.STUDENT
    )
    course_repo.get_by_id.return_value = Course(
        id=10,
        title="Software Engineering",
        description="SDLC",
        category="CS",
        level="Intermediate",
        price=50.0,
        instructor_id=1,
    )
    quiz_repo.record_attempt.side_effect = lambda a: a

    result = service.submit_attempt(quiz_id=1, student_id=5, answers=[1, 0])

    assert result["attempt"].score == 0.0
    assert result["attempt"].passed is False
    assert result["certificate"] is None
    cert_repo.create.assert_not_called()
    event_bus.publish.assert_not_called()


def test_submit_quiz_requires_enrollment():
    service, quiz_repo, _, _, enrollment_repo, _, _ = _build_quiz_service()
    quiz_repo.get_quiz.return_value = Quiz(
        id=1, course_id=10, title="Q", questions=[{"prompt": "Q1", "options": ["A"], "answer": 0}]
    )
    enrollment_repo.get_by_student_and_course.return_value = None

    with pytest.raises(PermissionError, match="must be enrolled"):
        service.submit_attempt(quiz_id=1, student_id=5, answers=[0])
