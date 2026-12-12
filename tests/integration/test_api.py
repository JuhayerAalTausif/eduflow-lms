"""End-to-end API integration tests against an isolated SQLite database."""

from fastapi.testclient import TestClient

from app.main import create_app


def test_full_lms_api_lifecycle(tmp_path):
    db_file = tmp_path / "test_eduflow.db"
    client = TestClient(create_app(db_path=db_file))

    # 1. Health check
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    # 2. Register instructor and student
    inst = client.post(
        "/api/users",
        json={"name": "Dr. Rahman", "email": "rahman@ruet.ac.bd", "role": "instructor"},
    )
    assert inst.status_code == 201
    instructor_id = inst.json()["id"]

    stud = client.post(
        "/api/users",
        json={"name": "Juhayer", "email": "juhayer@ruet.ac.bd", "role": "student"},
    )
    assert stud.status_code == 201
    student_id = stud.json()["id"]

    # 3. Create course and lessons (Factory Method)
    course_resp = client.post(
        "/api/courses",
        json={
            "title": "CSE 3206 Software Engineering",
            "description": "Design patterns, TDD, CI/CD, and Agile Kanban.",
            "category": "Computer Science",
            "level": "Intermediate",
            "price": 100.0,
            "instructor_id": instructor_id,
        },
    )
    assert course_resp.status_code == 201
    course_id = course_resp.json()["id"]

    l1 = client.post(
        f"/api/courses/{course_id}/lessons",
        json={
            "title": "Design Patterns Overview",
            "content_type": "video",
            "body": "https://cdn.eduflow.edu/patterns.mp4",
            "duration_minutes": 20,
        },
    )
    assert l1.status_code == 201
    lesson_id = l1.json()["id"]

    l2 = client.post(
        f"/api/courses/{course_id}/lessons",
        json={
            "title": "TDD & Mocking Guide",
            "content_type": "article",
            "body": "Write tests first, mock external APIs, refactor cleanly.",
            "duration_minutes": 10,
        },
    )
    assert l2.status_code == 201

    # 4. Enroll student with Strategy pricing (discount20 -> $80)
    enroll = client.post(
        "/api/enrollments",
        json={
            "student_id": student_id,
            "course_id": course_id,
            "pricing_strategy": "discount20",
        },
    )
    assert enroll.status_code == 201
    assert enroll.json()["amount_paid"] == 80.0

    # 5. Complete lesson and check progress (50%)
    prog = client.post(
        f"/api/lessons/{lesson_id}/complete",
        json={"student_id": student_id},
    )
    assert prog.status_code == 200
    assert prog.json()["progress_percent"] == 50.0

    # 6. Create quiz and submit passing attempt -> automatic certificate
    quiz = client.post(
        f"/api/courses/{course_id}/quizzes",
        json={
            "title": "SDLC Mastery Quiz",
            "passing_score": 70.0,
            "questions": [
                {
                    "prompt": "Which pattern encapsulates interchangeable pricing algorithms?",
                    "options": ["Singleton", "Strategy", "Proxy"],
                    "answer": 1,
                },
                {
                    "prompt": "Which pattern decouples publishers from subscribers?",
                    "options": ["Observer", "Builder", "Facade"],
                    "answer": 0,
                },
            ],
        },
    )
    assert quiz.status_code == 201
    quiz_id = quiz.json()["id"]

    attempt = client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"student_id": student_id, "answers": [1, 0]},
    )
    assert attempt.status_code == 200
    assert attempt.json()["attempt"]["passed"] is True
    assert attempt.json()["certificate"]["certificate_code"].startswith("EDUFLOW-")

    # 7. Verify certificates and observer-generated notifications persisted
    certs = client.get(f"/api/certificates/{student_id}")
    assert certs.status_code == 200
    assert len(certs.json()) == 1

    notifs = client.get(f"/api/notifications?user_id={student_id}")
    assert notifs.status_code == 200
    assert len(notifs.json()) >= 2
