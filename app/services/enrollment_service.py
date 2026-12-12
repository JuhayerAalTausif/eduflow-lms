"""Module 4: Enrollment, Billing & Lesson Progress Service."""

from __future__ import annotations

import uuid

from app.models.domain import Enrollment
from app.patterns.event_bus import CourseEventBus, DomainEvent
from app.patterns.payment_adapter import PaymentGateway
from app.patterns.pricing_strategy import resolve_pricing_strategy
from app.repositories.interfaces import (
    CourseRepository,
    EnrollmentRepository,
    UserRepository,
)


class EnrollmentService:
    def __init__(
        self,
        enrollment_repo: EnrollmentRepository,
        course_repo: CourseRepository,
        user_repo: UserRepository,
        payment_gateway: PaymentGateway,
        event_bus: CourseEventBus,
    ) -> None:
        self.enrollment_repo = enrollment_repo
        self.course_repo = course_repo
        self.user_repo = user_repo
        self.payment_gateway = payment_gateway
        self.event_bus = event_bus

    def enroll_student(
        self, student_id: int, course_id: int, pricing_strategy: str = "standard"
    ) -> Enrollment:
        student = self.user_repo.get_by_id(student_id)
        if student is None:
            raise KeyError(f"Student {student_id} not found.")

        course = self.course_repo.get_by_id(course_id)
        if course is None:
            raise KeyError(f"Course {course_id} not found.")

        if self.enrollment_repo.get_by_student_and_course(student_id, course_id):
            raise ValueError("Student is already enrolled in this course.")

        strategy = resolve_pricing_strategy(pricing_strategy)
        prior_count = len(self.enrollment_repo.list_by_student(student_id))
        final_amount = strategy.calculate_price(course.price, existing_enrollments=prior_count)

        if final_amount > 0:
            payment = self.payment_gateway.charge(student.email, final_amount, course.title)
            if not payment.success:
                raise RuntimeError(f"Payment failed: {payment.message}")
            transaction_id = payment.transaction_id
        else:
            transaction_id = f"FREE-{uuid.uuid4().hex[:8].upper()}"

        enrollment = Enrollment(
            student_id=student_id,
            course_id=course_id,
            pricing_strategy=strategy.name,
            amount_paid=final_amount,
            transaction_id=transaction_id,
        )
        saved = self.enrollment_repo.create(enrollment)

        self.event_bus.publish(
            DomainEvent(
                event_type="student.enrolled",
                user_id=student_id,
                payload={
                    "email": student.email,
                    "course_id": course_id,
                    "amount_paid": final_amount,
                    "message": (
                        f"Enrolled in '{course.title}' ({strategy.name}, "
                        f"paid ${final_amount:.2f}, tx={transaction_id})."
                    ),
                },
            )
        )
        return saved

    def list_student_enrollments(self, student_id: int) -> list[Enrollment]:
        return self.enrollment_repo.list_by_student(student_id)

    def list_all_enrollments(self) -> list[Enrollment]:
        return self.enrollment_repo.list_all()

    def complete_lesson(self, student_id: int, lesson_id: int) -> dict[str, object]:
        lesson = self.course_repo.get_lesson(lesson_id)
        if lesson is None:
            raise KeyError(f"Lesson {lesson_id} not found.")

        enrollment = self.enrollment_repo.get_by_student_and_course(
            student_id, lesson.course_id
        )
        if enrollment is None:
            raise PermissionError("Student must be enrolled in the course first.")

        self.enrollment_repo.mark_lesson_complete(student_id, lesson_id)
        return self.get_course_progress(student_id, lesson.course_id)

    def get_course_progress(self, student_id: int, course_id: int) -> dict[str, object]:
        lessons = self.course_repo.list_lessons(course_id)
        completed_ids = self.enrollment_repo.list_completed_lesson_ids(student_id, course_id)
        total = len(lessons)
        pct = round((len(completed_ids) / total) * 100.0, 2) if total > 0 else 0.0
        return {
            "student_id": student_id,
            "course_id": course_id,
            "completed_lesson_ids": completed_ids,
            "completed_count": len(completed_ids),
            "total_lessons": total,
            "progress_percent": pct,
        }
