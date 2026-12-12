"""Selenium E2E tests running in headless Chrome against a live FastAPI server."""

from __future__ import annotations

import socket
import threading
import time

import pytest
import uvicorn
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import Select, WebDriverWait

from app.main import create_app


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture()
def live_server_url(tmp_path):
    port = _find_free_port()
    db_file = tmp_path / "e2e_eduflow.db"
    app = create_app(db_path=db_file)
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    url = f"http://127.0.0.1:{port}"
    deadline = time.time() + 10.0
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                break
        except OSError:
            time.sleep(0.1)

    yield url
    server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture()
def driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1280,900")
    browser = webdriver.Chrome(options=options)
    yield browser
    browser.quit()


def test_eduflow_end_to_end_user_course_enrollment_and_quiz(live_server_url, driver):
    wait = WebDriverWait(driver, 10)
    driver.get(live_server_url)
    assert "EduFlow LMS" in driver.title

    # 1. Register Instructor
    wait.until(ec.presence_of_element_located((By.ID, "user-name"))).send_keys("Prof. Karim")
    driver.find_element(By.ID, "user-email").send_keys("karim@ruet.ac.bd")
    Select(driver.find_element(By.ID, "user-role")).select_by_value("instructor")
    driver.find_element(By.ID, "btn-register-user").click()
    wait.until(ec.text_to_be_present_in_element((By.ID, "users-list"), "Prof. Karim"))

    # 2. Register Student
    driver.find_element(By.ID, "user-name").send_keys("Juhayer Tausif")
    driver.find_element(By.ID, "user-email").send_keys("juhayer@ruet.ac.bd")
    Select(driver.find_element(By.ID, "user-role")).select_by_value("student")
    driver.find_element(By.ID, "btn-register-user").click()
    wait.until(ec.text_to_be_present_in_element((By.ID, "users-list"), "Juhayer Tausif"))

    # 3. Create Course & Add Video Lesson
    driver.find_element(By.ID, "tab-btn-courses").click()
    wait.until(ec.visibility_of_element_located((By.ID, "course-title"))).send_keys(
        "CSE 3206 Software Engineering"
    )
    driver.find_element(By.ID, "course-desc").send_keys("Full SDLC, Patterns, TDD, CI/CD")
    driver.find_element(By.ID, "btn-create-course").click()
    wait.until(
        ec.text_to_be_present_in_element(
            (By.ID, "courses-list"), "CSE 3206 Software Engineering"
        )
    )

    driver.find_element(By.ID, "lesson-title").send_keys("Factory Method Walkthrough")
    driver.find_element(By.ID, "lesson-body").send_keys("https://cdn.eduflow.edu/factory.mp4")
    driver.find_element(By.ID, "btn-add-lesson").click()
    wait.until(
        ec.text_to_be_present_in_element(
            (By.ID, "courses-list"), "Factory Method Walkthrough"
        )
    )

    # 4. Enroll Student with 20% Discount Strategy ($100 -> $80.00)
    driver.find_element(By.ID, "tab-btn-enrollments").click()
    wait.until(ec.visibility_of_element_located((By.ID, "enroll-strategy")))
    Select(driver.find_element(By.ID, "enroll-strategy")).select_by_value("discount20")
    driver.find_element(By.ID, "btn-enroll").click()
    wait.until(ec.text_to_be_present_in_element((By.ID, "enrollments-list"), "$80.00"))

    # 5. Create Quiz, Submit Passing Attempt, Verify Certificate Code
    driver.find_element(By.ID, "tab-btn-quizzes").click()
    wait.until(ec.visibility_of_element_located((By.ID, "btn-create-quiz"))).click()
    wait.until(
        ec.text_to_be_present_in_element((By.ID, "toast"), "Created quiz")
    )
    driver.find_element(By.ID, "btn-submit-quiz").click()
    wait.until(ec.text_to_be_present_in_element((By.ID, "quiz-result"), "EDUFLOW-"))

    # 6. Verify Observer Notification Feed
    driver.find_element(By.ID, "tab-btn-notifications").click()
    wait.until(
        ec.text_to_be_present_in_element((By.ID, "notifications-list"), "certificate.issued")
    )
