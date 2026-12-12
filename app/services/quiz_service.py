"""Module 5: Quiz Grading & Automatic Certificate Issuance Service."""

from __future__ import annotations

import uuid
from typing import Any

from app.models.domain import Certificate, Quiz, QuizAttempt
from app.patterns.event_bus import CourseEventBus, DomainEvent
from app.repositories.interfaces import (
    CertificateRepository,
    CourseRepository,
    EnrollmentRepository,
    QuizRepository,
    UserRepository,
)


class QuizService:
    def __init__(
        self,
        quiz_repo: QuizRepository,
        cert_repo: CertificateRepository,
        course_repo: CourseRepository,
        enrollment_repo: EnrollmentRepository,
        user_repo: UserRepository,
        event_bus: CourseEventBus,
    ) -> None:
        self.quiz_repo = quiz_repo
        self.cert_repo = cert_repo
        self.course_repo = course_repo
        self.enrollment_repo = enrollment_repo
        self.user_repo = user_repo
        self.event_bus = event_bus

    def create_quiz(
        self,
        course_id: int,
        title: str,
        questions: list[dict[str, Any]],
        passing_score: float = 70.0,
    ) -> Quiz:
        if self.course_repo.get_by_id(course_id) is None:
            raise KeyError(f"Course {course_id} not found.")
        if not questions:
            raise ValueError("Quiz must contain at least one question.")
        quiz = Quiz(
            course_id=course_id,
            title=title.strip(),
            questions=questions,
            passing_score=float(passing_score),
        )
        return self.quiz_repo.create_quiz(quiz)

    def list_quizzes(self, course_id: int) -> list[Quiz]:
        return self.quiz_repo.list_by_course(course_id)

    def submit_attempt(
        self, quiz_id: int, student_id: int, answers: list[int]
    ) -> dict[str, Any]:
        quiz = self.quiz_repo.get_quiz(quiz_id)
        if quiz is None:
            raise KeyError(f"Quiz {quiz_id} not found.")

        enrollment = self.enrollment_repo.get_by_student_and_course(
            student_id, quiz.course_id
        )
        if enrollment is None:
            raise PermissionError("Student must be enrolled in the course to take this quiz.")

        total = len(quiz.questions)
        correct = sum(
            1
            for idx, q in enumerate(quiz.questions)
            if idx < len(answers) and int(answers[idx]) == int(q["answer"])
        )
        score = round((correct / total) * 100.0, 2) if total > 0 else 0.0
        passed = score >= quiz.passing_score

        attempt = self.quiz_repo.record_attempt(
            QuizAttempt(
                quiz_id=quiz_id,
                student_id=student_id,
                score=score,
                passed=passed,
            )
        )

        certificate: Certificate | None = None
        if passed:
            existing_cert = self.cert_repo.get_by_student_and_course(
                student_id, quiz.course_id
            )
            if existing_cert is None:
                code = f"EDUFLOW-{quiz.course_id}-{student_id}-{uuid.uuid4().hex[:6].upper()}"
                certificate = self.cert_repo.create(
                    Certificate(
                        student_id=student_id,
                        course_id=quiz.course_id,
                        certificate_code=code,
                    )
                )
            else:
                certificate = existing_cert

            student = self.user_repo.get_by_id(student_id)
            course = self.course_repo.get_by_id(quiz.course_id)
            course_title = course.title if course else f"Course #{quiz.course_id}"
            self.event_bus.publish(
                DomainEvent(
                    event_type="certificate.issued",
                    user_id=student_id,
                    payload={
                        "email": student.email if student else "",
                        "course_id": quiz.course_id,
                        "score": score,
                        "certificate_code": certificate.certificate_code,
                        "message": (
                            f"Passed '{quiz.title}' ({score:.0f}%) for '{course_title}' "
                            f"and earned certificate {certificate.certificate_code}."
                        ),
                    },
                )
            )

        return {"attempt": attempt, "certificate": certificate}

    def list_certificates(self, student_id: int) -> list[Certificate]:
        return self.cert_repo.list_by_student(student_id)
