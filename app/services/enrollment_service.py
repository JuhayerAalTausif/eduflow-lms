"""Initial naive enrollment implementation (intentionally lacking Strategy/Adapter/Observer)."""

from __future__ import annotations

from app.models.domain import Enrollment
from app.repositories.interfaces import CourseRepository, EnrollmentRepository


class EnrollmentService:
    def __init__(
        self, enrollment_repo: EnrollmentRepository, course_repo: CourseRepository
    ) -> None:
        self.enrollment_repo = enrollment_repo
        self.course_repo = course_repo

    def enroll(self, student_id: int, course_id: int, discount_type: str = "standard") -> Enrollment:
        course = self.course_repo.get_by_id(course_id)
        if course is None:
            raise KeyError(f"Course {course_id} not found.")

        # Hardcoded discount branching — violates Open/Closed Principle
        if discount_type == "standard":
            amount = course.price
        elif discount_type == "discount20":
            amount = round(course.price * 0.8, 2)
        elif discount_type == "scholarship":
            amount = 0.0
        else:
            raise ValueError("Unknown discount type")

        # Direct concrete transaction ID without a PaymentGatewayAdapter
        tx_id = f"HARDCODED-TX-{student_id}-{course_id}"
        enrollment = Enrollment(
            student_id=student_id,
            course_id=course_id,
            pricing_strategy=discount_type,
            amount_paid=amount,
            transaction_id=tx_id,
        )
        return self.enrollment_repo.create(enrollment)
