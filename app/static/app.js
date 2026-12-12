const state = { users: [], courses: [], enrollments: [], quizzes: [], notifications: [] };

function showToast(msg, isError = false) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className = isError ? "toast error" : "toast";
}

async function api(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Request failed");
  return data;
}

function setupTabs() {
  document.querySelectorAll(".tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(`panel-${btn.dataset.tab}`).classList.add("active");
    });
  });
}

async function refreshAll() {
  const [stats, users, courses, enrollments, notifications] = await Promise.all([
    api("/api/stats"),
    api("/api/users"),
    api("/api/courses"),
    api("/api/enrollments"),
    api("/api/notifications"),
  ]);
  state.users = users;
  state.courses = courses;
  state.enrollments = enrollments;
  state.notifications = notifications;

  document.getElementById("stat-users").textContent = stats.users;
  document.getElementById("stat-courses").textContent = stats.courses;
  document.getElementById("stat-enrollments").textContent = stats.enrollments;
  document.getElementById("stat-notifications").textContent = stats.notifications;

  renderUsers();
  await renderCourses();
  renderEnrollments();
  await renderQuizzes();
  renderNotifications();
}

function renderUsers() {
  const list = document.getElementById("users-list");
  list.innerHTML = state.users
    .map((u) => `<li><strong>${u.name}</strong> (${u.email}) <span class="badge">${u.role}</span></li>`)
    .join("") || "<li>No users yet.</li>";

  const instructors = state.users.filter((u) => u.role === "instructor" || u.role === "admin");
  const students = state.users.filter((u) => u.role === "student");

  document.getElementById("course-instructor").innerHTML = instructors
    .map((u) => `<option value="${u.id}">${u.name} (#${u.id})</option>`)
    .join("");
  const studentOpts = students
    .map((u) => `<option value="${u.id}">${u.name} (#${u.id})</option>`)
    .join("");
  document.getElementById("enroll-student").innerHTML = studentOpts;
  document.getElementById("attempt-student").innerHTML = studentOpts;
}

async function renderCourses() {
  const search = document.getElementById("course-search").value.trim().toLowerCase();
  const filtered = state.courses.filter(
    (c) => !search || c.title.toLowerCase().includes(search) || c.category.toLowerCase().includes(search)
  );
  const container = document.getElementById("courses-list");
  const cards = [];
  for (const c of filtered) {
    const lessons = await api(`/api/courses/${c.id}/lessons`);
    const lessonHtml = lessons
      .map((l) => `<li>[${l.content_type}] ${l.title} (${l.duration_minutes}m)</li>`)
      .join("");
    cards.push(`
      <div class="course-item">
        <strong>${c.title}</strong> — $${Number(c.price).toFixed(2)}
        <span class="badge">${c.category}</span> <span class="badge">${c.level}</span>
        <p class="hint">${c.description}</p>
        <ul>${lessonHtml || "<li>No lessons yet</li>"}</ul>
      </div>
    `);
  }
  container.innerHTML = cards.join("") || "<p class='hint'>No courses yet.</p>";

  const courseOpts = state.courses
    .map((c) => `<option value="${c.id}">${c.title} ($${Number(c.price).toFixed(2)})</option>`)
    .join("");
  document.getElementById("lesson-course").innerHTML = courseOpts;
  document.getElementById("enroll-course").innerHTML = courseOpts;
  document.getElementById("quiz-course").innerHTML = courseOpts;
}

function renderEnrollments() {
  const list = document.getElementById("enrollments-list");
  list.innerHTML = state.enrollments
    .map(
      (e) =>
        `<li>Student #${e.student_id} &rarr; Course #${e.course_id} | Strategy: <strong>${e.pricing_strategy}</strong> | Paid: <strong>$${Number(e.amount_paid).toFixed(2)}</strong> | TX: <code>${e.transaction_id}</code></li>`
    )
    .join("") || "<li>No enrollments yet.</li>";
}

async function renderQuizzes() {
  const allQuizzes = [];
  for (const c of state.courses) {
    const qs = await api(`/api/courses/${c.id}/quizzes`);
    qs.forEach((q) => allQuizzes.push(q));
  }
  state.quizzes = allQuizzes;
  document.getElementById("attempt-quiz").innerHTML = allQuizzes
    .map((q) => `<option value="${q.id}">${q.title} (Course #${q.course_id})</option>`)
    .join("");
}

function renderNotifications() {
  const list = document.getElementById("notifications-list");
  list.innerHTML = state.notifications
    .map((n) => `<li><span class="badge">${n.event_type}</span> ${n.message}</li>`)
    .join("") || "<li>No events yet.</li>";
}

document.addEventListener("DOMContentLoaded", () => {
  setupTabs();
  refreshAll();

  document.getElementById("course-search").addEventListener("input", renderCourses);

  document.getElementById("user-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const user = await api("/api/users", {
        method: "POST",
        body: JSON.stringify({
          name: document.getElementById("user-name").value,
          email: document.getElementById("user-email").value,
          role: document.getElementById("user-role").value,
        }),
      });
      showToast(`Registered ${user.name} (${user.role})`);
      e.target.reset();
      await refreshAll();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("course-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const c = await api("/api/courses", {
        method: "POST",
        body: JSON.stringify({
          title: document.getElementById("course-title").value,
          description: document.getElementById("course-desc").value,
          category: document.getElementById("course-category").value,
          level: document.getElementById("course-level").value,
          price: Number(document.getElementById("course-price").value),
          instructor_id: Number(document.getElementById("course-instructor").value),
        }),
      });
      showToast(`Created course: ${c.title}`);
      e.target.reset();
      await refreshAll();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("lesson-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const courseId = Number(document.getElementById("lesson-course").value);
      const l = await api(`/api/courses/${courseId}/lessons`, {
        method: "POST",
        body: JSON.stringify({
          title: document.getElementById("lesson-title").value,
          content_type: document.getElementById("lesson-type").value,
          body: document.getElementById("lesson-body").value,
          duration_minutes: Number(document.getElementById("lesson-duration").value),
        }),
      });
      showToast(`Added ${l.content_type} lesson: ${l.title}`);
      e.target.reset();
      await refreshAll();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("enroll-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const enr = await api("/api/enrollments", {
        method: "POST",
        body: JSON.stringify({
          student_id: Number(document.getElementById("enroll-student").value),
          course_id: Number(document.getElementById("enroll-course").value),
          pricing_strategy: document.getElementById("enroll-strategy").value,
        }),
      });
      showToast(`Enrolled! Paid $${Number(enr.amount_paid).toFixed(2)} (${enr.pricing_strategy})`);
      await refreshAll();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("quiz-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const courseId = Number(document.getElementById("quiz-course").value);
      const q = await api(`/api/courses/${courseId}/quizzes`, {
        method: "POST",
        body: JSON.stringify({
          title: document.getElementById("quiz-title").value,
          passing_score: 70,
          questions: [
            { prompt: "Which pattern creates objects?", options: ["Factory", "Observer"], answer: 0 },
            { prompt: "Which swaps pricing algorithms?", options: ["Adapter", "Strategy"], answer: 1 },
          ],
        }),
      });
      showToast(`Created quiz: ${q.title}`);
      await refreshAll();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("attempt-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const quizId = Number(document.getElementById("attempt-quiz").value);
      const res = await api(`/api/quizzes/${quizId}/attempts`, {
        method: "POST",
        body: JSON.stringify({
          student_id: Number(document.getElementById("attempt-student").value),
          answers: [
            Number(document.getElementById("attempt-q1").value),
            Number(document.getElementById("attempt-q2").value),
          ],
        }),
      });
      const box = document.getElementById("quiz-result");
      box.innerHTML = res.certificate
        ? `<strong>PASSED (${res.attempt.score}%)</strong><br/>Certificate Issued: <code>${res.certificate.certificate_code}</code>`
        : `<strong>NOT PASSED (${res.attempt.score}%)</strong> — Try again!`;
      showToast(`Quiz graded: ${res.attempt.score}%`);
      await refreshAll();
    } catch (err) {
      showToast(err.message, true);
    }
  });
});
