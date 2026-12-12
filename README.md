# EduFlow — Online Learning & Course Management System

> **CSE 3206 – Software Engineering Sessional (22 Series)**  
> Department of Computer Science & Engineering, Rajshahi University of Engineering & Technology (RUET)

EduFlow is a full-stack Online Learning & Course Management System built with **FastAPI**, **SQLite**, **Vanilla HTML/CSS/JS**, **PyTest (TDD + Mocks)**, **Selenium (E2E)**, **GitHub Actions CI**, and **GitHub Projects & Issue Templates** for Agile Kanban management.

## Functional Modules
1. **User & Role Management** — Student, Instructor, and Admin accounts with persistent SQLite storage.
2. **Course Management** — Create, publish, search, and filter courses by category and level.
3. **Lesson & Content Management** — Pluggable lesson types (`video`, `article`, `quiz`) using the **Factory Method** pattern.
4. **Enrollment & Billing** — Course enrollment with **Strategy** pricing rules (`standard`, `discount`, `scholarship`, `bundle`) and an **Adapter** for external payment gateways.
5. **Quiz, Grading & Certificates** — Automated quiz grading, progress tracking, and automatic completion certificates.
6. **Notification & Activity Feed** — Event-driven notifications via the **Observer** pattern.

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000` for the web app, or `http://127.0.0.1:8000/docs` for the interactive API docs.

## Running Tests

```bash
# Unit & integration tests with coverage
pytest tests/unit tests/integration --cov=app --cov-report=term-missing

# Selenium E2E tests (headless Chrome)
pytest tests/e2e -v
```

## Documentation
- [Project Report](docs/PROJECT_REPORT.md) — Requirements, Process Model, Wireframe, Design Patterns + UML, Testing, Git Workflow, and GitHub Projects analysis.
- [Learning Log & Reflection Essay](docs/LEARNING_LOG_AND_REFLECTION.md) — Self-directed learning log and 500–700 word reflection essay.
