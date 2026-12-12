# EduFlow — Online Learning & Course Management System

![EduFlow CI](https://github.com/JuhayerAalTausif/eduflow-lms/actions/workflows/ci.yml/badge.svg)

> **CSE 3206 – Software Engineering Sessional (22 Series)**  
> Department of Computer Science & Engineering, Rajshahi University of Engineering & Technology (RUET)

**EduFlow** is a full-stack Online Learning & Course Management System built with **FastAPI**, **SQLite**, **Vanilla HTML/CSS/JS**, **PyTest (TDD + Mocks)**, **Selenium (Headless Chrome E2E)**, **GitHub Actions CI**, and **GitHub Projects & YAML Issue/PR Templates** (self-directed Agile Kanban tool).

- **Agile Kanban Board:** [EduFlow LMS Agile Kanban Board](https://github.com/users/JuhayerAalTausif/projects/1)
- **Project Report:** [docs/PROJECT_REPORT.md](docs/PROJECT_REPORT.md)
- **Learning Log & Reflection Essay (CO4, PO12):** [docs/LEARNING_LOG_AND_REFLECTION.md](docs/LEARNING_LOG_AND_REFLECTION.md)

---

## Functional Modules (6 Modules)
1. **User & Role Management** — Register and filter Students, Instructors, and Admins with persistent SQLite storage.
2. **Course Management** — Role-guarded course creation, catalog listing, and search/category filtering.
3. **Lesson & Content Management** — Pluggable lesson types (`video`, `article`, `quiz`) created via **Factory Method** (`ContentItemFactory`).
4. **Enrollment & Billing** — Dynamic pricing via **Strategy** (`standard`, `discount20`, `bundle`, `scholarship`) and external payment isolation via **Adapter** (`StripePaymentAdapter`).
5. **Quiz, Grading & Certificates** — Lesson completion progress tracking, auto-graded quizzes, and automatic unique certificate issuance (`EDUFLOW-...`).
6. **Notification & Activity Feed** — Decoupled event-driven notifications via **Observer** (`CourseEventBus`).

---

## Design Patterns Applied
| Pattern | Category | Implementation |
|---|---|---|
| **Factory Method** | Creational | `app/patterns/content_factory.py` (`ContentItemFactory`) |
| **Repository & Adapter** | Structural | `app/repositories/` & `app/patterns/payment_adapter.py` (`StripePaymentAdapter`) |
| **Strategy** | Behavioral | `app/patterns/pricing_strategy.py` (`PricingStrategy`) |
| **Observer** | Behavioral | `app/patterns/event_bus.py` (`CourseEventBus`, `NotificationObserver`, `AnalyticsObserver`) |

---

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- **Web Dashboard:** `http://127.0.0.1:8000`
- **Interactive API Docs (Swagger):** `http://127.0.0.1:8000/docs`

---

## Running Tests & Coverage

```bash
# Lint check
ruff check app tests

# Unit & API integration tests with coverage (26 tests, 87% coverage)
pytest tests/unit tests/integration --cov=app --cov-report=term-missing

# Selenium E2E tests in headless Chrome
pytest tests/e2e -v
```

---

## Git & GitHub Workflow Evidence
- **Feature branches:** `feat/user-repo-ci`, `feat/course-lesson-factory`, `feat/naive-enrollment-pricing`, `feat/enrollment-strategy-observer`, `feat/quiz-certificates`, `feat/web-ui-selenium-e2e`, `docs/report-and-reflection`
- **Accepted PRs:** [#7](https://github.com/JuhayerAalTausif/eduflow-lms/pull/7), [#8](https://github.com/JuhayerAalTausif/eduflow-lms/pull/8), [#10](https://github.com/JuhayerAalTausif/eduflow-lms/pull/10), [#11](https://github.com/JuhayerAalTausif/eduflow-lms/pull/11), [#12](https://github.com/JuhayerAalTausif/eduflow-lms/pull/12)
- **Rejected PR (with architectural review):** [#9](https://github.com/JuhayerAalTausif/eduflow-lms/pull/9) — rejected for violating Open/Closed Principle with hardcoded `if/elif` pricing; superseded by [#10](https://github.com/JuhayerAalTausif/eduflow-lms/pull/10).
- **Merge Conflict Resolution:** Resolved concurrent edits to `APP_METADATA` in `app/main.py` between `main` (`150ae13`) and `feat/quiz-certificates` in commit `f9ada4e`.
