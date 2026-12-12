"""TDD unit tests for EnrollmentService with mocked PaymentGateway, Repos, and EventBus."""

from unittest.mock import MagicMock

import pytest

from app.models.domain import Course, Enrollment, User, UserRole
from app.patterns.event_bus import CourseEventBus
from app.patterns.payment_adapter import PaymentGateway, PaymentResult
from app.services.enrollment_service import EnrollmentService


def _build_service():
    enrollment_repo = MagicMock()
    course_repo = MagicMock()
    user_repo = MagicMock()
    payment_gateway = MagicMock(spec=PaymentGateway)
    event_bus = MagicMock(spec=CourseEventBus)
    service = EnrollmentService(
        enrollment_repo=enrollment_repo,
        course_repo=course_repo,
        user_repo=user_repo,
        payment_gateway=payment_gateway,
        event_bus=event_bus,
    )
    return service, enrollment_repo, course_repo, user_repo, payment_gateway, event_bus


def test_enroll_paid_course_with_discount_strategy_and_mocked_payment():
    service, enrollment_repo, course_repo, user_repo, payment_gateway, event_bus = (
        _build_service()
    )
    user_repo.get_by_id.return_value = User(
        id=3, name="Tariq", email="tariq@ruet.ac.bd", role=UserRole.STUDENT
    )
    course_repo.get_by_id.return_value = Course(
        id=1,
        title="Software Engineering",
        description="SDLC",
        category="CS",
        level="Intermediate",
        price=100.0,
        instructor_id=1,
    )
    enrollment_repo.get_by_student_and_course.return_value = None
    enrollment_repo.list_by_student.return_value = []
    payment_gateway.charge.return_value = PaymentResult(
        success=True, transaction_id="TX-MOCK-100", message="Approved"
    )
    enrollment_repo.create.side_effect = lambda e: Enrollment(
        id=7,
        student_id=e.student_id,
        course_id=e.course_id,
        pricing_strategy=e.pricing_strategy,
        amount_paid=e.amount_paid,
        transaction_id=e.transaction_id,
    )

    result = service.enroll_student(student_id=3, course_id=1, pricing_strategy="discount20")

    assert result.id == 7
    assert result.amount_paid == 80.0
    assert result.transaction_id == "TX-MOCK-100"
    payment_gateway.charge.assert_called_once_with(
        "tariq@ruet.ac.bd", 80.0, "Software Engineering"
    )
    event_bus.publish.assert_called_once()


def test_enroll_scholarship_skips_payment_gateway():
    service, enrollment_repo, course_repo, user_repo, payment_gateway, event_bus = (
        _build_service()
    )
    user_repo.get_by_id.return_value = User(
        id=3, name="Tariq", email="tariq@ruet.ac.bd", role=UserRole.STUDENT
    )
    course_repo.get_by_id.return_value = Course(
        id=1,
        title="SE",
        description="SDLC",
        category="CS",
        level="Intermediate",
        price=100.0,
        instructor_id=1,
    )
    enrollment_repo.get_by_student_and_course.return_value = None
    enrollment_repo.list_by_student.return_value = []
    enrollment_repo.create.side_effect = lambda e: e

    result = service.enroll_student(student_id=3, course_id=1, pricing_strategy="scholarship")

    assert result.amount_paid == 0.0
    assert result.transaction_id.startswith("FREE-")
    payment_gateway.charge.assert_not_called()
    event_bus.publish.assert_called_once()


def test_enroll_payment_failure_raises_runtime_error():
    service, enrollment_repo, course_repo, user_repo, payment_gateway, event_bus = (
        _build_service()
    )
    user_repo.get_by_id.return_value = User(
        id=3, name="Tariq", email="tariq@ruet.ac.bd", role=UserRole.STUDENT
    )
    course_repo.get_by_id.return_value = Course(
        id=1,
        title="SE",
        description="SDLC",
        category="CS",
        level="Intermediate",
        price=50.0,
        instructor_id=1,
    )
    enrollment_repo.get_by_student_and_course.return_value = None
    enrollment_repo.list_by_student.return_value = []
    payment_gateway.charge.return_value = PaymentResult(
        success=False, transaction_id="", message="Insufficient funds"
    )

    with pytest.raises(RuntimeError, match="Payment failed: Insufficient funds"):
        service.enroll_student(student_id=3, course_id=1, pricing_strategy="standard")

    enrollment_repo.create.assert_not_called()
    event_bus.publish.assert_not_called()
