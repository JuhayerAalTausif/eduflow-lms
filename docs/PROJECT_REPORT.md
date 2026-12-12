# EduFlow LMS — Software Engineering Project Report

- **Course:** CSE 3206 – Software Engineering Sessional (22 Series)
- **Institution:** Department of Computer Science & Engineering, Rajshahi University of Engineering & Technology (RUET)
- **Repository:** https://github.com/JuhayerAalTausif/eduflow-lms
- **Agile Kanban Board (GitHub Projects):** https://github.com/users/JuhayerAalTausif/projects/1

---

## 1. Requirements and Process Model

### 1.1 Functional Requirements (6 Modules)
1. **FR-1 (User & Role Management):** Register and list users with roles (`student`, `instructor`, `admin`), enforcing unique email validation and persistent SQLite storage.
2. **FR-2 (Course Management):** Instructors and admins can create courses with title, description, category, level, and price; users can search and filter the catalog.
3. **FR-3 (Lesson & Content Management):** Instructors can attach ordered lessons of pluggable types (`video`, `article`, `quiz`), each with type-specific metadata enrichment.
4. **FR-4 (Enrollment & Billing):** Students can enroll in courses using selectable pricing strategies (`standard`, `discount20`, `bundle`, `scholarship`), processed through a payment gateway adapter and preventing duplicate enrollments.
5. **FR-5 (Quiz, Grading & Certificates):** Instructors can create multi-question quizzes; enrolled students can complete lessons (updating progress %), submit quiz attempts for auto-grading, and automatically earn a unique completion certificate (`EDUFLOW-...`) upon passing.
6. **FR-6 (Notification & Activity Feed):** Domain events (`student.enrolled`, `certificate.issued`) automatically persist user notifications and support external email alerts via an event bus.

### 1.2 Non-Functional Requirements
- **NFR-1 (Persistence):** All entities persist reliably in SQLite with foreign-key enforcement and deterministic connection cleanup.
- **NFR-2 (Extensibility):** Adding a new lesson type or pricing rule requires registering a new class without modifying existing service code (Open/Closed Principle).
- **NFR-3 (Testability):** Business services depend on abstract interfaces so unit tests run in milliseconds with zero database or network I/O.
- **NFR-4 (Automated Quality Gates):** Every push and pull request is verified by Ruff linting, PyTest unit/integration coverage, and headless Chrome Selenium E2E tests in GitHub Actions.
- **NFR-5 (Usability):** A responsive web dashboard allows full demonstration of all modules in a 5-minute viva.

### 1.3 Agile User Stories
| Issue | Role | User Story |
|---|---|---|
| [#1](https://github.com/JuhayerAalTausif/eduflow-lms/issues/1) | Admin / Student | As a user, I want to register accounts with role validation backed by a SQLite Repository so data persists and services remain testable. |
| [#2](https://github.com/JuhayerAalTausif/eduflow-lms/issues/2) | Instructor | As an instructor, I want to create courses and add Video, Article, or Quiz lessons via a Factory Method so new content formats are easy to add. |
| [#3](https://github.com/JuhayerAalTausif/eduflow-lms/issues/3) | Student | As a student, I want to enroll with flexible pricing strategies and receive notifications without coupling billing to a specific payment SDK. |
| [#4](https://github.com/JuhayerAalTausif/eduflow-lms/issues/4) | Student | As a student, I want to track lesson progress, take auto-graded quizzes, and automatically earn a completion certificate when I pass. |
| [#5](https://github.com/JuhayerAalTausif/eduflow-lms/issues/5) | Learner / Reviewer | As a user, I want an interactive web dashboard verified by Selenium E2E tests in headless Chrome. |
| [#6](https://github.com/JuhayerAalTausif/eduflow-lms/issues/6) | Student | As a CSE 3206 student, I want complete SDLC documentation, UML diagrams, learning log, and reflection essay. |

### 1.4 Prototype / Wireframe Mock-up
```text
+-----------------------------------------------------------------------------+
| [EF] EduFlow LMS — RUET CSE 3206      [Users: 2] [Courses: 1] [Enroll: 1]   |
+-----------------------------------------------------------------------------+
| [1. Users] [2. Courses & Lessons] [3. Enrollment] [4. Quizzes] [5. Feed]    |
+-----------------------------------+-----------------------------------------+
| CREATE / ACTION FORM              | LIVE PERSISTENT LIST / CATALOG          |
|  Title:   [_____________________] |  +-----------------------------------+  |
|  Type:    [Video v]  Min: [15]    |  | CSE 3206 Software Eng — $100.00   |  |
|  Content: [_____________________] |  |  * [video] Factory Method (15m)   |  |
|                                   |  |  * [article] TDD & Mocks (10m)    |  |
|  [       Submit Action         ]  |  +-----------------------------------+  |
+-----------------------------------+-----------------------------------------+
```

### 1.5 Chosen Process Model: Agile (Iterative Incremental with Kanban)
We selected **Agile Iterative Incremental development managed via a Kanban board (GitHub Projects)**. Unlike Waterfall—which locks design upfront and delays testing until the end—Agile let us deliver EduFlow in 6 vertical slices (one GitHub Issue and feature branch per increment), validate each slice immediately with TDD and CI, and respond cleanly to architectural feedback (such as rejecting PR #9 and refactoring enrollment pricing into the Strategy pattern in PR #10).

---

## 2. Design Patterns & UML Class Diagram

EduFlow applies **four Gang-of-Four / architectural design patterns spanning all three categories** (Creational, Structural, Behavioral):

### 2.1 Factory Method (Creational) — `app/patterns/content_factory.py`
- **Problem solved:** `CourseService.add_lesson()` needs to create heterogeneous lesson types (`VideoLesson`, `ArticleLesson`, `QuizLesson`) with different metadata normalization rules (video resolution, article word count, quiz passing threshold) without hardcoding concrete constructors.
- **Alternative rejected:** An inline `if/elif` block inside `CourseService` (violates Open/Closed Principle and bloats the service) or an **Abstract Factory** (unnecessary overhead because we create a single product family `ContentItem`, not parallel families of interdependent widgets).

### 2.2 Strategy (Behavioral) — `app/patterns/pricing_strategy.py`
- **Problem solved:** Course checkout must support interchangeable pricing rules (`StandardPricing`, `PercentageDiscountPricing`, `BundlePricing`, `ScholarshipPricing`) that can be selected at runtime and extended without editing `EnrollmentService`.
- **Alternative rejected:** Hardcoded `if/elif` branching inside `EnrollmentService` (explicitly attempted and **rejected in PR #9**) or subclassing `Course` per discount type (causes combinatorial class explosion).

### 2.3 Observer (Behavioral) — `app/patterns/event_bus.py`
- **Problem solved:** Enrollment and certificate issuance trigger side effects (persisting in-app notifications, dispatching emails, updating analytics counters). `CourseEventBus` decouples publishers (`EnrollmentService`, `QuizService`) from subscribers (`NotificationObserver`, `AnalyticsObserver`).
- **Alternative rejected:** Direct synchronous method calls from `EnrollmentService` into `NotificationRepository`, `EmailClient`, and analytics trackers (tight coupling; adding a new listener would force edits to every service).

### 2.4 Repository & Adapter (Structural) — `app/repositories/` & `app/patterns/payment_adapter.py`
- **Problem solved:** Abstract Repository interfaces isolate SQLite SQL queries from domain services, while `StripePaymentAdapter` translates EduFlow's `PaymentGateway.charge(email, dollars, title)` interface to `LegacyStripeSDK.make_charge(email_addr, cents, memo)`. Both make external dependencies trivially mockable in unit tests.
- **Alternative rejected:** Active Record / raw `sqlite3` queries inside FastAPI route handlers and direct calls to `LegacyStripeSDK` (mixes HTTP, business logic, and I/O, making fast isolated unit tests impossible).

### 2.5 UML Class Diagram
```mermaid
classDiagram
    class UserRepository {
        <<interface>>
        +create(user) User
        +get_by_id(id) User
        +get_by_email(email) User
    }
    class SQLiteUserRepository {
        -db: Database
        +create(user) User
    }
    UserRepository <|.. SQLiteUserRepository

    class ContentItem {
        <<abstract>>
        +enrich_metadata() dict
        +render_summary() str
        +to_lesson(course_id, order_index) Lesson
    }
    class VideoLesson
    class ArticleLesson
    class QuizLesson
    class ContentItemFactory {
        +register_type(key, cls)
        +create(content_type, ...) ContentItem
    }
    ContentItem <|-- VideoLesson
    ContentItem <|-- ArticleLesson
    ContentItem <|-- QuizLesson
    ContentItemFactory ..> ContentItem : creates

    class PricingStrategy {
        <<interface>>
        +calculate_price(base_price, existing_enrollments) float
    }
    class StandardPricing
    class PercentageDiscountPricing
    class BundlePricing
    class ScholarshipPricing
    PricingStrategy <|.. StandardPricing
    PricingStrategy <|.. PercentageDiscountPricing
    PricingStrategy <|.. BundlePricing
    PricingStrategy <|.. ScholarshipPricing

    class PaymentGateway {
        <<interface>>
        +charge(email, amount, title) PaymentResult
    }
    class LegacyStripeSDK {
        +make_charge(email_addr, cents, memo) dict
    }
    class StripePaymentAdapter {
        -sdk: LegacyStripeSDK
        +charge(email, amount, title) PaymentResult
    }
    PaymentGateway <|.. StripePaymentAdapter
    StripePaymentAdapter --> LegacyStripeSDK : adapts

    class EventObserver {
        <<interface>>
        +on_event(event)
    }
    class NotificationObserver
    class AnalyticsObserver
    class CourseEventBus {
        +subscribe(event_type, observer)
        +publish(event)
    }
    EventObserver <|.. NotificationObserver
    EventObserver <|.. AnalyticsObserver
    CourseEventBus o-- EventObserver

    class CourseService
    class EnrollmentService
    class QuizService
    CourseService --> ContentItemFactory
    EnrollmentService --> PricingStrategy
    EnrollmentService --> PaymentGateway
    EnrollmentService --> CourseEventBus
    QuizService --> CourseEventBus
```

---

## 3. Software Testing

### 3.1 Test-Driven Development (TDD) & Mocking
Every service was built Red → Green → Refactor: failing unit test commits (`test(users): ...`, `test(courses): ...`, `test(enrollment): ...`, `test(quizzes): ...`) precede their corresponding `feat(...)` implementation commits in `git log`.

External dependencies isolated with `unittest.mock.MagicMock`:
- **Database / Repositories:** `UserRepository`, `CourseRepository`, `EnrollmentRepository`, `QuizRepository`, `CertificateRepository`, `NotificationRepository`
- **Payment Provider:** `PaymentGateway` and `LegacyStripeSDK` (verifying dollar-to-cents conversion and declined-card error handling)
- **Email & Events:** `EmailClient` protocol and `CourseEventBus`

### 3.2 Selenium End-to-End Testing
`tests/e2e/test_eduflow_e2e.py` launches an isolated FastAPI `uvicorn` server on a dynamic localhost port with a temporary SQLite database and drives **headless Chrome** through the full learner lifecycle: registering an instructor and student, creating a course and video lesson, enrolling with `discount20` ($100 → $80.00), passing a quiz to earn an `EDUFLOW-...` certificate, and verifying the Observer notification feed.

### 3.3 Test Coverage Summary
Command: `pytest tests/unit tests/integration --cov=app --cov-report=term-missing` + `pytest tests/e2e -v`

| Test Suite | Tests | Result |
|---|---:|---|
| Unit Tests (`tests/unit/`) — TDD + Mocks | 25 | 25 Passed |
| Integration Tests (`tests/integration/test_api.py`) | 1 | 1 Passed |
| Selenium E2E (`tests/e2e/test_eduflow_e2e.py`) | 1 | 1 Passed |
| **Total** | **27** | **100% Passing** |

| Module | Statements | Missed | Coverage |
|---|---:|---:|---:|
| `app/database.py` | 24 | 2 | 92% |
| `app/models/domain.py` | 77 | 0 | 100% |
| `app/patterns/content_factory.py` | 52 | 5 | 90% |
| `app/patterns/event_bus.py` | 40 | 0 | 100% |
| `app/patterns/payment_adapter.py` | 27 | 2 | 93% |
| `app/patterns/pricing_strategy.py` | 36 | 1 | 97% |
| `app/repositories/interfaces.py` | 9 | 0 | 100% |
| `app/repositories/sqlite_repositories.py` | 170 | 28 | 84% |
| `app/services/course_service.py` | 38 | 7 | 82% |
| `app/services/enrollment_service.py` | 55 | 7 | 87% |
| `app/services/quiz_service.py` | 49 | 5 | 90% |
| `app/services/user_service.py` | 29 | 3 | 90% |
| `app/main.py` | 174 | 43 | 75% |
| **TOTAL** | **780** | **103** | **87%** |

---

## 4. Configuration Management (Git / GitHub)

### 4.1 Branching & Commit Convention
- **Branches:** `feat/<scope>` for functional increments, `docs/<scope>` for documentation.
- **Commits:** Conventional Commits (`test(...)`, `feat(...)`, `ci:`, `merge:`, `docs:`).

### 4.2 Pull Request & Code Review History
| PR | Branch | Status | Linked Issue | Review Summary |
|---|---|---|---|---|
| [#7](https://github.com/JuhayerAalTausif/eduflow-lms/pull/7) | `feat/user-repo-ci` | **Accepted & Merged** | Closes #1 | Verified SQLite Repository isolation, TDD commits, and Ruff/PyTest CI. |
| [#8](https://github.com/JuhayerAalTausif/eduflow-lms/pull/8) | `feat/course-lesson-factory` | **Accepted & Merged** | Closes #2 | Verified Factory Method extensibility and instructor role guard. |
| [#9](https://github.com/JuhayerAalTausif/eduflow-lms/pull/9) | `feat/naive-enrollment-pricing` | **Rejected (Closed)** | Refs #3 | Rejected for hardcoded `if/elif` pricing (OCP violation), unmocked payment logic, and missing Observer/TDD. |
| [#10](https://github.com/JuhayerAalTausif/eduflow-lms/pull/10) | `feat/enrollment-strategy-observer` | **Accepted & Merged** | Closes #3 | Supersedes PR #9 with Strategy, Adapter, Observer, and mocked TDD tests. |
| [#11](https://github.com/JuhayerAalTausif/eduflow-lms/pull/11) | `feat/quiz-certificates` | **Accepted & Merged** | Closes #4 | Added QuizService, certificates, integration tests, and resolved merge conflict. |
| [#12](https://github.com/JuhayerAalTausif/eduflow-lms/pull/12) | `feat/web-ui-selenium-e2e` | **Accepted & Merged** | Closes #5 | Added responsive dashboard UI and headless Chrome Selenium E2E CI job. |

### 4.3 Merge Conflict & Resolution Note
- **Where:** `app/main.py` (`APP_METADATA` dictionary) during `git merge main` onto `feat/quiz-certificates`.
- **Cause:** While `feat/quiz-certificates` bumped `version` to `0.4.0` and updated `description` for Quizzes & Certificates, a concurrent commit on `main` (`150ae13`) bumped `version` to `0.3.1`, added `"maintainer": "Juhayer Al Tausif"`, and introduced `/api/stats`.
- **Resolution (commit `f9ada4e`):** Manually inspected the `<<<<<<< HEAD` / `>>>>>>> main` markers in `app/main.py`, retained the newer minor version `0.4.0`, combined both descriptions, preserved `"maintainer"` and `/api/stats` from `main`, and re-ran Ruff and all 26 PyTest tests before committing and pushing.

---

## 5. New Tool or Technique (Self-Directed Learning): GitHub Projects & Issue Templates

- **Why chosen:** In earlier sessional labs we used Git branches and PRs, but never structured backlog management. **GitHub Projects (v2)** paired with **YAML Issue Form Templates** (`.github/ISSUE_TEMPLATE/feature_request.yml`, `bug_report.yml`) and a **PR Template** (`.github/PULL_REQUEST_TEMPLATE.md`) standardizes Agile user stories and ties planning directly to code delivery.
- **Comparison with alternatives:**
  - *Jira:* Powerful for large enterprises, but requires external account setup, heavy workflow configuration, and manual syncing with GitHub PRs.
  - *Trello:* Lightweight visual cards, but disconnected from commits, CI checks, and pull request closure.
  - *GitHub Projects:* Native to the repository—linking `Closes #N` in a PR automatically closes the issue and updates the Kanban board with zero context switching.
- **Real application in EduFlow:** Created public board [EduFlow LMS Agile Kanban Board](https://github.com/users/JuhayerAalTausif/projects/1), added all 6 user stories (`#1`–`#6`), enforced structured acceptance criteria via YAML issue forms, and closed issues automatically via merged PRs.

---

## 6. AI Tool Usage Disclosure
In accordance with the CSE 3206 Note to Students, an AI coding assistant (Google Antigravity) was used to help scaffold boilerplate files, generate initial CSS/JS layout code, and review design-pattern structure and test coverage. Every architectural decision, design pattern, test case, Git branch/PR/conflict resolution, and CI workflow was reviewed, executed, and verified locally and on GitHub so that every part of the codebase can be explained in detail during the viva.
