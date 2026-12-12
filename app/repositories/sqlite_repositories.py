"""SQLite concrete implementations of the Repository interfaces."""

from __future__ import annotations

import json

from app.database import Database
from app.models.domain import (
    Certificate,
    Course,
    Enrollment,
    Lesson,
    Notification,
    Quiz,
    QuizAttempt,
    User,
    UserRole,
    utc_now_iso,
)
from app.repositories.interfaces import (
    CertificateRepository,
    CourseRepository,
    EnrollmentRepository,
    NotificationRepository,
    QuizRepository,
    UserRepository,
)


class SQLiteUserRepository(UserRepository):
    def __init__(self, db: Database) -> None:
        self.db = db

    def create(self, user: User) -> User:
        with self.db.connect() as conn:
            cur = conn.execute(
                "INSERT INTO users (name, email, role, created_at) VALUES (?, ?, ?, ?)",
                (user.name, user.email, user.role.value, user.created_at),
            )
            user.id = int(cur.lastrowid)
        return user

    def get_by_id(self, user_id: int) -> User | None:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return self._to_user(row) if row else None

    def get_by_email(self, email: str) -> User | None:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        return self._to_user(row) if row else None

    def list_all(self) -> list[User]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM users ORDER BY id ASC").fetchall()
        return [self._to_user(r) for r in rows]

    @staticmethod
    def _to_user(row) -> User:
        return User(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            role=UserRole(row["role"]),
            created_at=row["created_at"],
        )


class SQLiteCourseRepository(CourseRepository):
    def __init__(self, db: Database) -> None:
        self.db = db

    def create(self, course: Course) -> Course:
        with self.db.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO courses (title, description, category, level, price, instructor_id, published, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    course.title,
                    course.description,
                    course.category,
                    course.level,
                    course.price,
                    course.instructor_id,
                    1 if course.published else 0,
                    course.created_at,
                ),
            )
            course.id = int(cur.lastrowid)
        return course

    def get_by_id(self, course_id: int) -> Course | None:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
        return self._to_course(row) if row else None

    def list_all(
        self, category: str | None = None, search: str | None = None
    ) -> list[Course]:
        query = "SELECT * FROM courses WHERE 1=1"
        params: list[object] = []
        if category:
            query += " AND LOWER(category) = LOWER(?)"
            params.append(category)
        if search:
            query += " AND (LOWER(title) LIKE LOWER(?) OR LOWER(description) LIKE LOWER(?))"
            like = f"%{search}%"
            params.extend([like, like])
        query += " ORDER BY id ASC"
        with self.db.connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._to_course(r) for r in rows]

    def add_lesson(self, lesson: Lesson) -> Lesson:
        with self.db.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO lessons (course_id, title, content_type, body, duration_minutes, order_index, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    lesson.course_id,
                    lesson.title,
                    lesson.content_type,
                    lesson.body,
                    lesson.duration_minutes,
                    lesson.order_index,
                    json.dumps(lesson.metadata),
                ),
            )
            lesson.id = int(cur.lastrowid)
        return lesson

    def list_lessons(self, course_id: int) -> list[Lesson]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM lessons WHERE course_id = ? ORDER BY order_index ASC, id ASC",
                (course_id,),
            ).fetchall()
        return [self._to_lesson(r) for r in rows]

    def get_lesson(self, lesson_id: int) -> Lesson | None:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM lessons WHERE id = ?", (lesson_id,)).fetchone()
        return self._to_lesson(row) if row else None

    @staticmethod
    def _to_course(row) -> Course:
        return Course(
            id=row["id"],
            title=row["title"],
            description=row["description"],
            category=row["category"],
            level=row["level"],
            price=float(row["price"]),
            instructor_id=row["instructor_id"],
            published=bool(row["published"]),
            created_at=row["created_at"],
        )

    @staticmethod
    def _to_lesson(row) -> Lesson:
        return Lesson(
            id=row["id"],
            course_id=row["course_id"],
            title=row["title"],
            content_type=row["content_type"],
            body=row["body"],
            duration_minutes=row["duration_minutes"],
            order_index=row["order_index"],
            metadata=json.loads(row["metadata_json"]),
        )


class SQLiteEnrollmentRepository(EnrollmentRepository):
    def __init__(self, db: Database) -> None:
        self.db = db

    def create(self, enrollment: Enrollment) -> Enrollment:
        with self.db.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO enrollments (student_id, course_id, pricing_strategy, amount_paid, transaction_id, enrolled_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    enrollment.student_id,
                    enrollment.course_id,
                    enrollment.pricing_strategy,
                    enrollment.amount_paid,
                    enrollment.transaction_id,
                    enrollment.enrolled_at,
                ),
            )
            enrollment.id = int(cur.lastrowid)
        return enrollment

    def get_by_student_and_course(
        self, student_id: int, course_id: int
    ) -> Enrollment | None:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM enrollments WHERE student_id = ? AND course_id = ?",
                (student_id, course_id),
            ).fetchone()
        return self._to_enrollment(row) if row else None

    def list_by_student(self, student_id: int) -> list[Enrollment]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM enrollments WHERE student_id = ? ORDER BY id ASC",
                (student_id,),
            ).fetchall()
        return [self._to_enrollment(r) for r in rows]

    def list_all(self) -> list[Enrollment]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM enrollments ORDER BY id ASC").fetchall()
        return [self._to_enrollment(r) for r in rows]

    def mark_lesson_complete(self, student_id: int, lesson_id: int) -> bool:
        with self.db.connect() as conn:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO lesson_progress (student_id, lesson_id, completed_at)
                VALUES (?, ?, ?)
                """,
                (student_id, lesson_id, utc_now_iso()),
            )
            return cur.rowcount > 0

    def list_completed_lesson_ids(self, student_id: int, course_id: int) -> list[int]:
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT lp.lesson_id
                FROM lesson_progress lp
                JOIN lessons l ON l.id = lp.lesson_id
                WHERE lp.student_id = ? AND l.course_id = ?
                """,
                (student_id, course_id),
            ).fetchall()
        return [int(r["lesson_id"]) for r in rows]

    @staticmethod
    def _to_enrollment(row) -> Enrollment:
        return Enrollment(
            id=row["id"],
            student_id=row["student_id"],
            course_id=row["course_id"],
            pricing_strategy=row["pricing_strategy"],
            amount_paid=float(row["amount_paid"]),
            transaction_id=row["transaction_id"],
            enrolled_at=row["enrolled_at"],
        )


class SQLiteQuizRepository(QuizRepository):
    def __init__(self, db: Database) -> None:
        self.db = db

    def create_quiz(self, quiz: Quiz) -> Quiz:
        with self.db.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO quizzes (course_id, title, passing_score, questions_json)
                VALUES (?, ?, ?, ?)
                """,
                (
                    quiz.course_id,
                    quiz.title,
                    quiz.passing_score,
                    json.dumps(quiz.questions),
                ),
            )
            quiz.id = int(cur.lastrowid)
        return quiz

    def get_quiz(self, quiz_id: int) -> Quiz | None:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM quizzes WHERE id = ?", (quiz_id,)).fetchone()
        return self._to_quiz(row) if row else None

    def list_by_course(self, course_id: int) -> list[Quiz]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM quizzes WHERE course_id = ? ORDER BY id ASC",
                (course_id,),
            ).fetchall()
        return [self._to_quiz(r) for r in rows]

    def record_attempt(self, attempt: QuizAttempt) -> QuizAttempt:
        with self.db.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO quiz_attempts (quiz_id, student_id, score, passed, submitted_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    attempt.quiz_id,
                    attempt.student_id,
                    attempt.score,
                    1 if attempt.passed else 0,
                    attempt.submitted_at,
                ),
            )
            attempt.id = int(cur.lastrowid)
        return attempt

    def list_attempts(self, student_id: int, quiz_id: int) -> list[QuizAttempt]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM quiz_attempts WHERE student_id = ? AND quiz_id = ? ORDER BY id ASC",
                (student_id, quiz_id),
            ).fetchall()
        return [
            QuizAttempt(
                id=r["id"],
                quiz_id=r["quiz_id"],
                student_id=r["student_id"],
                score=float(r["score"]),
                passed=bool(r["passed"]),
                submitted_at=r["submitted_at"],
            )
            for r in rows
        ]

    @staticmethod
    def _to_quiz(row) -> Quiz:
        return Quiz(
            id=row["id"],
            course_id=row["course_id"],
            title=row["title"],
            passing_score=float(row["passing_score"]),
            questions=json.loads(row["questions_json"]),
        )


class SQLiteCertificateRepository(CertificateRepository):
    def __init__(self, db: Database) -> None:
        self.db = db

    def create(self, certificate: Certificate) -> Certificate:
        with self.db.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO certificates (student_id, course_id, certificate_code, issued_at)
                VALUES (?, ?, ?, ?)
                """,
                (
                    certificate.student_id,
                    certificate.course_id,
                    certificate.certificate_code,
                    certificate.issued_at,
                ),
            )
            certificate.id = int(cur.lastrowid)
        return certificate

    def get_by_student_and_course(
        self, student_id: int, course_id: int
    ) -> Certificate | None:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM certificates WHERE student_id = ? AND course_id = ?",
                (student_id, course_id),
            ).fetchone()
        return self._to_certificate(row) if row else None

    def list_by_student(self, student_id: int) -> list[Certificate]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM certificates WHERE student_id = ? ORDER BY id ASC",
                (student_id,),
            ).fetchall()
        return [self._to_certificate(r) for r in rows]

    @staticmethod
    def _to_certificate(row) -> Certificate:
        return Certificate(
            id=row["id"],
            student_id=row["student_id"],
            course_id=row["course_id"],
            certificate_code=row["certificate_code"],
            issued_at=row["issued_at"],
        )


class SQLiteNotificationRepository(NotificationRepository):
    def __init__(self, db: Database) -> None:
        self.db = db

    def create(self, notification: Notification) -> Notification:
        with self.db.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO notifications (user_id, event_type, message, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (
                    notification.user_id,
                    notification.event_type,
                    notification.message,
                    notification.created_at,
                ),
            )
            notification.id = int(cur.lastrowid)
        return notification

    def list_by_user(self, user_id: int) -> list[Notification]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC",
                (user_id,),
            ).fetchall()
        return [self._to_notification(r) for r in rows]

    def list_recent(self, limit: int = 20) -> list[Notification]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM notifications ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [self._to_notification(r) for r in rows]

    @staticmethod
    def _to_notification(row) -> Notification:
        return Notification(
            id=row["id"],
            user_id=row["user_id"],
            event_type=row["event_type"],
            message=row["message"],
            created_at=row["created_at"],
        )
