import sqlite3
import re
import time
import hashlib
import hmac
import secrets
from pathlib import Path

import pandas as pd
import streamlit as st

APP_TITLE = "Adaptive SQL Tutor — Advanced Edition"
DB_PATH = Path(__file__).with_name("university.db")

st.set_page_config(page_title=APP_TITLE, page_icon="🎓", layout="wide")

EXERCISES = [
    {
        "id": 1, "topic": "SELECT", "difficulty": "Beginner",
        "title": "List all students",
        "prompt": "Display every column for every student in the Students table.",
        "hints": [
            "Start with the SELECT statement and choose which columns to display.",
            "To display every column, SQL provides a special symbol that means “all columns.”",
            "Use `SELECT *` followed by `FROM Students`."
        ],
        "solution": "SELECT * FROM Students",
        "explanation": "SELECT chooses the columns to display, and FROM identifies the table."
    },
    {
        "id": 2, "topic": "SELECT", "difficulty": "Beginner",
        "title": "Show student names",
        "prompt": "Display only each student's first and last name.",
        "hints": [
            "You do not need every column. Name the two columns you want after SELECT.",
            "The relevant columns are `first_name` and `last_name` in `Students`.",
            "Select `first_name, last_name` from `Students`."
        ],
        "solution": "SELECT first_name, last_name FROM Students",
        "explanation": "Selecting specific columns keeps the result focused on the requested information."
    },
    {
        "id": 3, "topic": "WHERE", "difficulty": "Beginner",
        "title": "Find students in Computing",
        "prompt": "Display the first and last names of students whose program is 'Computing'.",
        "hints": [
            "First choose the columns you want to display.",
            "Use WHERE to keep only rows that meet a condition. The program column is `program`.",
            "Add `WHERE program = 'Computing'` to your SELECT query."
        ],
        "solution": "SELECT first_name, last_name FROM Students WHERE program = 'Computing'",
        "explanation": "WHERE filters rows. Text values in SQL are usually enclosed in single quotes."
    },
    {
        "id": 4, "topic": "WHERE", "difficulty": "Beginner",
        "title": "Find students admitted in 2025",
        "prompt": "Display the names of students admitted in 2025.",
        "hints": [
            "The `admission_year` column stores the year each student was admitted.",
            "Use WHERE to compare `admission_year` with the number 2025.",
            "Filter with `WHERE admission_year = 2025`."
        ],
        "solution": "SELECT first_name, last_name FROM Students WHERE admission_year = 2025",
        "explanation": "Numeric values do not need quotes. WHERE limits the result to rows from 2025."
    },
    {
        "id": 5, "topic": "WHERE", "difficulty": "Intermediate",
        "title": "Find students with a high GPA",
        "prompt": "Display each student's name and GPA for students whose GPA is at least 3.5.",
        "hints": [
            "You need the name columns and `gpa` in the result.",
            "The condition is “at least 3.5,” which includes 3.5 itself.",
            "Use `WHERE gpa >= 3.5`."
        ],
        "solution": "SELECT first_name, last_name, gpa FROM Students WHERE gpa >= 3.5",
        "explanation": "The >= operator means greater than or equal to."
    },
    {
        "id": 6, "topic": "JOIN", "difficulty": "Intermediate",
        "title": "Match students to courses",
        "prompt": "Show each student's first name and the course title for every course they are enrolled in.",
        "hints": [
            "The names are in `Students`, while course titles are in `Courses`. Enrolments connect them.",
            "Join Students to Enrollments using `student_id`, then join Courses using `course_id`.",
            "Use `Students.student_id = Enrollments.student_id` and `Enrollments.course_id = Courses.course_id` as the join conditions."
        ],
        "solution": "SELECT Students.first_name, Courses.title FROM Students JOIN Enrollments ON Students.student_id = Enrollments.student_id JOIN Courses ON Enrollments.course_id = Courses.course_id",
        "explanation": "JOIN combines related rows. The ON clauses specify how records in the tables match."
    },
    {
        "id": 7, "topic": "JOIN", "difficulty": "Intermediate",
        "title": "Find courses for Computing students",
        "prompt": "Show the first name of each student in Computing and the title of each course they are enrolled in.",
        "hints": [
            "You need Students, Enrollments, and Courses in one query.",
            "Use the same two join relationships as the previous exercise, then filter the student's program.",
            "Add `WHERE Students.program = 'Computing'` after the JOIN clauses."
        ],
        "solution": "SELECT Students.first_name, Courses.title FROM Students JOIN Enrollments ON Students.student_id = Enrollments.student_id JOIN Courses ON Enrollments.course_id = Courses.course_id WHERE Students.program = 'Computing'",
        "explanation": "You can combine JOIN operations with WHERE filtering in the same query."
    },
    {
        "id": 8, "topic": "JOIN", "difficulty": "Intermediate",
        "title": "List course enrolments",
        "prompt": "Show the student's full name (first and last name) and the course title for every enrolment.",
        "hints": [
            "Your result needs three columns: first name, last name, and course title.",
            "Use Students and Courses, with Enrollments connecting the two tables.",
            "Select `Students.first_name`, `Students.last_name`, and `Courses.title`, then use the two JOIN relationships from earlier."
        ],
        "solution": "SELECT Students.first_name, Students.last_name, Courses.title FROM Students JOIN Enrollments ON Students.student_id = Enrollments.student_id JOIN Courses ON Enrollments.course_id = Courses.course_id",
        "explanation": "A query can return columns from multiple joined tables."
    },
]

PRETEST = [
    {"q": "Which SQL keyword chooses the columns to display?", "options": ["WHERE", "SELECT", "JOIN", "ORDER"], "answer": "SELECT"},
    {"q": "Which clause filters rows based on a condition?", "options": ["FROM", "JOIN", "WHERE", "TABLE"], "answer": "WHERE"},
    {"q": "What is the purpose of JOIN?", "options": ["Rename a table", "Combine related rows from tables", "Delete rows", "Sort columns"], "answer": "Combine related rows from tables"},
    {"q": "Which condition selects values of 3.5 or higher?", "options": ["gpa > 3.5", "gpa = 3.5", "gpa >= 3.5", "gpa <= 3.5"], "answer": "gpa >= 3.5"},
    {"q": "Where do you specify how two tables are related in a JOIN?", "options": ["ON", "INTO", "VALUES", "SET"], "answer": "ON"},
    {"q": "Which query displays only the first_name column from Students?", "options": ["SHOW first_name Students", "SELECT first_name FROM Students", "GET Students.first_name", "SELECT Students"], "answer": "SELECT first_name FROM Students"},
]

POSTTEST = [
    {"q": "Which query displays course titles from Courses?", "options": ["SELECT title FROM Courses", "WHERE title FROM Courses", "SELECT Courses", "SHOW title"], "answer": "SELECT title FROM Courses"},
    {"q": "Which clause keeps only students in the program named Data Analytics?", "options": ["FROM program = 'Data Analytics'", "WHERE program = 'Data Analytics'", "ON program = 'Data Analytics'", "JOIN program"], "answer": "WHERE program = 'Data Analytics'"},
    {"q": "Which operator means greater than or equal to?", "options": ["=>", ">=", "<=", "=="], "answer": ">="},
    {"q": "What connects rows between Students and Enrollments when student_id matches?", "options": ["A WHERE-only clause", "A JOIN with an ON condition", "A SELECT * alone", "A DELETE statement"], "answer": "A JOIN with an ON condition"},
    {"q": "Which table links students with courses in this database?", "options": ["Programs", "Enrollments", "GradesOnly", "Departments"], "answer": "Enrollments"},
    {"q": "Which clause would filter a query to students admitted in 2024?", "options": ["WHERE admission_year = 2024", "JOIN admission_year 2024", "SELECT admission_year = 2024", "ON admission_year"], "answer": "WHERE admission_year = 2024"},
]


def initialize_auth_and_history():
    """Create student accounts and a user-scoped query history table."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            password_salt TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS attempt_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            exercise_title TEXT, topic TEXT, query_text TEXT,
            outcome TEXT, feedback TEXT, hint_count INTEGER DEFAULT 0
        )""")
        columns = {row[1] for row in conn.execute("PRAGMA table_info(attempt_history)")}
        if "user_id" not in columns:
            conn.execute("ALTER TABLE attempt_history ADD COLUMN user_id INTEGER")


def hash_password(password, salt=None):
    """Hash a password with PBKDF2-HMAC-SHA256 and a unique random salt."""
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 310000)
    return digest.hex(), salt


def create_student_account(full_name, email, password):
    full_name = full_name.strip()
    email = email.strip().lower()
    if len(full_name) < 2:
        return False, "Please enter your full name."
    if not re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", email):
        return False, "Please enter a valid email address."
    if len(password) < 8:
        return False, "Password must contain at least 8 characters."
    password_hash, salt = hash_password(password)
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "INSERT INTO users (full_name, email, password_hash, password_salt) VALUES (?, ?, ?, ?)",
                (full_name, email, password_hash, salt),
            )
        return True, "Account created successfully. You can now log in."
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists. Please log in instead."


def authenticate_student(email, password):
    email = email.strip().lower()
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT id, full_name, password_hash, password_salt FROM users WHERE email = ? COLLATE NOCASE",
            (email,),
        ).fetchone()
    if not row:
        return None
    candidate_hash, _ = hash_password(password, row[3])
    if not hmac.compare_digest(candidate_hash, row[2]):
        return None
    return {"id": row[0], "full_name": row[1], "email": email}


def save_attempt(user_id, exercise, query, outcome, feedback, hint_count):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO attempt_history (user_id, exercise_title, topic, query_text, outcome, feedback, hint_count) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, exercise['title'], exercise['topic'], query, outcome, feedback, hint_count)
        )


def read_history(user_id):
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(
            "SELECT created_at AS Time, exercise_title AS Exercise, topic AS Topic, query_text AS Query, outcome AS Outcome, feedback AS Feedback, hint_count AS Hints FROM attempt_history WHERE user_id = ? ORDER BY id DESC",
            conn, params=(user_id,)
        )


def show_authentication_page():
    """Render registration/login before exposing any learning content."""
    st.title("🎓 Adaptive SQL Tutor")
    st.subheader("Welcome! Sign in to start learning SQL")
    st.write("Create a student account or log in to access your learning activities.")
    login_tab, register_tab = st.tabs(["Student Login", "Create Account"])

    with login_tab:
        with st.form("student_login_form"):
            login_email = st.text_input("Email address", key="login_email")
            login_password = st.text_input("Password", type="password", key="login_password")
            login_submitted = st.form_submit_button("Log in", type="primary", use_container_width=True)
        if login_submitted:
            student = authenticate_student(login_email, login_password)
            if student:
                st.session_state.clear()
                st.session_state.authenticated_user_id = student["id"]
                st.session_state.authenticated_user_name = student["full_name"]
                st.session_state.authenticated_user_email = student["email"]
                initialize_state()
                st.rerun()
            else:
                st.error("Email or password is incorrect. Please try again.")

    with register_tab:
        with st.form("student_registration_form"):
            full_name = st.text_input("Full name", key="register_full_name")
            register_email = st.text_input("Email address", key="register_email")
            register_password = st.text_input("Create password (at least 8 characters)", type="password", key="register_password")
            confirm_password = st.text_input("Confirm password", type="password", key="confirm_password")
            register_submitted = st.form_submit_button("Create student account", type="primary", use_container_width=True)
        if register_submitted:
            if register_password != confirm_password:
                st.error("The passwords do not match.")
            else:
                success, message = create_student_account(full_name, register_email, register_password)
                if success:
                    st.success(message)
                    st.info("Select the Student Login tab and sign in with your new account.")
                else:
                    st.error(message)

    st.caption("Use a unique password. This is an educational prototype; do not enter sensitive personal information.")


def create_database():
    """Create sample tables only when the supplied database is empty.

    Existing university.db data is preserved across Streamlit reruns.
    """
    with sqlite3.connect(DB_PATH) as conn:
        existing_tables = {
            row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        if {"Students", "Courses", "Enrollments"}.issubset(existing_tables):
            student_count = conn.execute("SELECT COUNT(*) FROM Students").fetchone()[0]
            if student_count > 0:
                return

        conn.executescript("""
        CREATE TABLE IF NOT EXISTS Students (
            student_id INTEGER PRIMARY KEY,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            program TEXT NOT NULL,
            admission_year INTEGER NOT NULL,
            gpa REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS Courses (
            course_id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            department TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS Enrollments (
            enrollment_id INTEGER PRIMARY KEY,
            student_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            term TEXT NOT NULL,
            FOREIGN KEY(student_id) REFERENCES Students(student_id),
            FOREIGN KEY(course_id) REFERENCES Courses(course_id)
        );
        DELETE FROM Enrollments;
        DELETE FROM Courses;
        DELETE FROM Students;
        INSERT INTO Students VALUES
            (1001, 'Ava', 'Chen', 'Computing', 2025, 3.8),
            (1002, 'Noah', 'Patel', 'Data Analytics', 2024, 3.4),
            (1003, 'Mia', 'Singh', 'Computing', 2025, 3.6),
            (1004, 'Liam', 'Martin', 'Business', 2023, 3.1),
            (1005, 'Zoe', 'Wilson', 'Computing', 2024, 3.9),
            (1006, 'Ethan', 'Brown', 'Data Analytics', 2025, 3.5);
        INSERT INTO Courses VALUES
            (201, 'Introduction to Programming', 'Computing'),
            (202, 'Database Fundamentals', 'Computing'),
            (203, 'Statistics for Analytics', 'Data Analytics'),
            (204, 'Information Systems', 'Business');
        INSERT INTO Enrollments VALUES
            (1, 1001, 201, 'Fall 2025'),
            (2, 1001, 202, 'Fall 2025'),
            (3, 1002, 203, 'Fall 2024'),
            (4, 1003, 202, 'Fall 2025'),
            (5, 1003, 201, 'Fall 2025'),
            (6, 1004, 204, 'Fall 2023'),
            (7, 1005, 202, 'Fall 2024'),
            (8, 1006, 203, 'Fall 2025');
        """)


def validate_read_only_query(sql):
    """Allow a single read-only SELECT query; reject multiple statements and risky SQL."""
    cleaned = sql.strip()
    if not cleaned:
        return False, "Enter a SQL query first."
    # Permit one optional trailing semicolon, but no internal/multiple statements.
    if ";" in cleaned.rstrip(";"):
        return False, "Please run one query at a time."
    cleaned = cleaned.rstrip(";").strip()
    if not re.match(r"(?is)^SELECT\b", cleaned):
        return False, "For safety, this tutor only allows SELECT queries."
    forbidden = r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|ATTACH|DETACH|PRAGMA|VACUUM|TRIGGER|REINDEX|LOAD_EXTENSION)\b"
    if re.search(forbidden, cleaned, re.IGNORECASE):
        return False, "That statement contains a restricted SQL operation. Try a read-only SELECT query."
    if "--" in cleaned or "/*" in cleaned or "*/" in cleaned:
        return False, "SQL comments are disabled in this practice environment."
    return True, cleaned


def run_query(sql):
    valid, result = validate_read_only_query(sql)
    if not valid:
        return None, result
    try:
        # Open the database in SQLite read-only mode as an additional safeguard.
        uri = f"file:{DB_PATH.as_posix()}?mode=ro"
        with sqlite3.connect(uri, uri=True) as conn:
            conn.execute("PRAGMA query_only = ON")
            df = pd.read_sql_query(result, conn)
        return df, None
    except Exception as exc:
        return None, f"SQL error: {exc}"


def normalized_result(df):
    """Compare query output without relying on row order."""
    if df is None:
        return None
    values = []
    for row in df.itertuples(index=False, name=None):
        values.append(tuple("" if pd.isna(v) else str(v).strip() for v in row))
    return sorted(values)


def score_quiz(questions, answers):
    return sum(1 for i, question in enumerate(questions) if answers.get(str(i)) == question["answer"])


def initialize_state():
    defaults = {
        "exercise_index": 0,
        "attempts": {},
        "hints_used": {},
        "misses": {},
        "completed": set(),
        "first_try_correct": set(),
        "last_feedback": {},
        "feedback_events": [],
        "query_text": {},
        "started_at": time.time(),
        "pretest_answers": {},
        "pretest_submitted": False,
        "posttest_answers": {},
        "posttest_submitted": False,
        "reflections": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


create_database()
initialize_auth_and_history()

if "authenticated_user_id" not in st.session_state:
    show_authentication_page()
    st.stop()

initialize_state()

st.title("🎓 Adaptive SQL Tutor")
st.write("Practice introductory SQL with a fictional university database. Try a query first, then request hints when you need help.")

with st.sidebar:
    st.header("Your learning session")
    st.write(f"Signed in as **{st.session_state.authenticated_user_name}**")
    if st.button("Log out", use_container_width=True):
        st.session_state.clear()
        st.rerun()
    st.divider()
    st.write("**Topics:** SELECT · WHERE · JOIN")
    st.progress(len(st.session_state.completed) / len(EXERCISES))
    st.write(f"Exercises completed: **{len(st.session_state.completed)} / {len(EXERCISES)}**")
    total_attempts = sum(st.session_state.attempts.values())
    total_hints = sum(st.session_state.hints_used.values())
    st.metric("Query attempts", total_attempts)
    st.metric("Hints requested", total_hints)
    st.caption("Progress is stored in this browser session only and resets when the session is cleared.")
    st.divider()
    page = st.radio(
        "Go to",
        ["Learning Dashboard", "Practice", "Pre-test", "Post-test & Reflection", "Database Guide", "Advanced Learning Lab"]
    )

if page == "Learning Dashboard":
    st.header("Learning dashboard")
    st.write("A live snapshot of practice activity in this browser session.")

    total_attempts = sum(st.session_state.attempts.values())
    total_hints = sum(st.session_state.hints_used.values())
    total_misses = sum(st.session_state.misses.values())
    completed_count = len(st.session_state.completed)
    completion_rate = completed_count / len(EXERCISES)
    accuracy = (
        len(st.session_state.completed) / total_attempts * 100
        if total_attempts else 0
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Exercises completed", f"{completed_count}/{len(EXERCISES)}")
    m2.metric("Query attempts", total_attempts)
    m3.metric("Hints used", total_hints)
    m4.metric("Completion", f"{completion_rate:.0%}")

    st.progress(completion_rate)
    st.caption("Completion is based on exercises whose query output matches the expected result.")

    st.subheader("Progress by topic")
    topic_rows = []
    for topic in ["SELECT", "WHERE", "JOIN"]:
        topic_exercises = [e for e in EXERCISES if e["topic"] == topic]
        topic_done = sum(1 for e in topic_exercises if e["id"] in st.session_state.completed)
        topic_rows.append({
            "Topic": topic,
            "Completed": topic_done,
            "Total": len(topic_exercises),
            "Progress": f"{topic_done / len(topic_exercises):.0%}"
        })
    st.dataframe(pd.DataFrame(topic_rows), hide_index=True, use_container_width=True)

    st.subheader("Exercise activity")
    activity_rows = []
    for exercise in EXERCISES:
        key = str(exercise["id"])
        attempts = st.session_state.attempts.get(key, 0)
        misses = st.session_state.misses.get(key, 0)
        hints = st.session_state.hints_used.get(key, 0)
        activity_rows.append({
            "Exercise": exercise["title"],
            "Topic": exercise["topic"],
            "Status": "Completed" if exercise["id"] in st.session_state.completed else "In progress",
            "Attempts": attempts,
            "Incorrect attempts": misses,
            "Hints": hints
        })
    st.dataframe(pd.DataFrame(activity_rows), hide_index=True, use_container_width=True)

    if total_attempts:
        st.info(
            f"You have completed {completed_count} of {len(EXERCISES)} exercises. "
            f"You have made {total_misses} unsuccessful attempts and requested "
            f"{total_hints} hints. The tutor uses this activity to recommend additional support."
        )
    else:
        st.info("Start with the Practice page. Your progress will appear here as you work.")

elif page == "Database Guide":
    st.header("Fictional university database")
    st.write("Use these tables to explore the data. The database contains fictional student records.")
    with sqlite3.connect(DB_PATH) as conn:
        for table in ["Students", "Courses", "Enrollments"]:
            st.subheader(table)
            st.dataframe(pd.read_sql_query(f"SELECT * FROM {table} LIMIT 10", conn), use_container_width=True)
    st.info("Students.student_id links to Enrollments.student_id. Courses.course_id links to Enrollments.course_id.")

elif page == "Pre-test":
    st.header("Pre-test: What do you already know?")
    st.write("Answer these six questions before practice. You can submit once per session.")
    if st.session_state.pretest_submitted:
        st.success(f"Your pre-test score: {score_quiz(PRETEST, st.session_state.pretest_answers)} / {len(PRETEST)}")
        st.caption("The score is saved for this session. Try the practice exercises before taking the post-test.")
    else:
        with st.form("pretest_form"):
            for i, item in enumerate(PRETEST):
                st.radio(item["q"], item["options"], key=f"pre_{i}", index=None)
            submitted = st.form_submit_button("Submit pre-test")
        if submitted:
            answers = {}
            missing = []
            for i, item in enumerate(PRETEST):
                selected = st.session_state.get(f"pre_{i}")
                if selected is None:
                    missing.append(i + 1)
                answers[str(i)] = selected
            if missing:
                st.warning("Please answer all questions before submitting.")
            else:
                st.session_state.pretest_answers = answers
                st.session_state.pretest_submitted = True
                st.rerun()

elif page == "Post-test & Reflection":
    st.header("Independent post-test")
    st.write("Complete this after practice. These questions are different from the pre-test and do not provide hints.")
    if not st.session_state.posttest_submitted:
        with st.form("posttest_form"):
            for i, item in enumerate(POSTTEST):
                st.radio(item["q"], item["options"], key=f"post_{i}", index=None)
            submitted = st.form_submit_button("Submit post-test")
        if submitted:
            answers = {}
            missing = []
            for i, item in enumerate(POSTTEST):
                selected = st.session_state.get(f"post_{i}")
                if selected is None:
                    missing.append(i + 1)
                answers[str(i)] = selected
            if missing:
                st.warning("Please answer all questions before submitting.")
            else:
                st.session_state.posttest_answers = answers
                st.session_state.posttest_submitted = True
                st.rerun()
    else:
        post_score = score_quiz(POSTTEST, st.session_state.posttest_answers)
        st.success(f"Your post-test score: {post_score} / {len(POSTTEST)}")
        if st.session_state.pretest_submitted:
            pre_score = score_quiz(PRETEST, st.session_state.pretest_answers)
            st.metric("Score change", f"{post_score - pre_score:+d} points", delta=f"Pre-test: {pre_score}/{len(PRETEST)}")
        st.caption("This small prototype uses different quiz questions; results are preliminary and are not a validated assessment.")
    st.divider()
    st.subheader("Learning reflection")
    st.write("Which SQL concept was most difficult? What helped you understand it?")
    st.session_state.reflections = st.text_area("Your reflection", value=st.session_state.reflections, height=120)
    if st.button("Save reflection"):
        st.success("Reflection saved for this browser session.")
    st.subheader("Session summary")
    summary = pd.DataFrame([
        {"Measure": "Exercises completed", "Value": len(st.session_state.completed)},
        {"Measure": "Query attempts", "Value": sum(st.session_state.attempts.values())},
        {"Measure": "Hints requested", "Value": sum(st.session_state.hints_used.values())},
        {"Measure": "Unsuccessful attempts", "Value": sum(st.session_state.misses.values())},
        {"Measure": "Correct on first attempt without hints", "Value": len(st.session_state.first_try_correct)},
        {"Measure": "Pre-test score", "Value": f"{score_quiz(PRETEST, st.session_state.pretest_answers)}/{len(PRETEST)}" if st.session_state.pretest_submitted else "Not completed"},
        {"Measure": "Post-test score", "Value": f"{score_quiz(POSTTEST, st.session_state.posttest_answers)}/{len(POSTTEST)}" if st.session_state.posttest_submitted else "Not completed"},
    ])
    st.dataframe(summary, hide_index=True, use_container_width=True)
    st.download_button("Download session summary (CSV)", summary.to_csv(index=False), file_name="sql_tutor_session_summary.csv", mime="text/csv")

elif page == "Advanced Learning Lab":
    st.header("Advanced Learning Lab")
    st.write("Adaptive practice, saved query history, targeted recommendations, concept support, and a timed challenge.")

    # 1. Adaptive difficulty and 3. personalized recommendations
    st.subheader("1. Adaptive difficulty and personalized recommendations")
    topic_stats = []
    for topic in ["SELECT", "WHERE", "JOIN"]:
        items = [e for e in EXERCISES if e["topic"] == topic]
        done = sum(e["id"] in st.session_state.completed for e in items)
        attempts = sum(st.session_state.attempts.get(str(e["id"]), 0) for e in items)
        misses = sum(st.session_state.misses.get(str(e["id"]), 0) for e in items)
        rate = (done / len(items)) if items else 0
        performance = (done / attempts) if attempts else 0
        topic_stats.append({"Topic": topic, "Completed": f"{done}/{len(items)}", "Attempts": attempts, "Unsuccessful": misses, "Mastery": rate, "Success per attempt": performance})
    stats_df = pd.DataFrame(topic_stats)
    st.dataframe(stats_df, hide_index=True, use_container_width=True)
    weakest = min(topic_stats, key=lambda x: x["Mastery"])
    strongest = max(topic_stats, key=lambda x: x["Mastery"])
    if sum(x["Attempts"] for x in topic_stats) == 0:
        st.info("Complete a few exercises to receive a recommendation based on your results.")
    else:
        weak_topic = weakest["Topic"]
        suggestion = next((e for e in EXERCISES if e["topic"] == weak_topic and e["id"] not in st.session_state.completed), None)
        if suggestion:
            if weakest["Attempts"] >= 2 and weakest["Success per attempt"] < 0.5:
                st.warning(f"Adaptive support: slow down in {weak_topic}. Review the concept explanation and use a beginner-level exercise before moving on. Suggested exercise: {suggestion['title']} ({suggestion['difficulty']}).")
            elif strongest["Mastery"] >= 0.75 and strongest["Topic"] == weak_topic:
                st.success(f"Adaptive progression: your results in {weak_topic} are strong. Try the next unfinished exercise: {suggestion['title']}.")
            else:
                st.info(f"Recommended next: {suggestion['title']} ({suggestion['difficulty']}). This is in your least-completed topic, {weak_topic}.")
        else:
            st.success(f"You have completed all current {weak_topic} exercises. Consider reviewing {strongest['Topic']} with a harder challenge.")
        if strongest["Mastery"] >= 0.75:
            st.caption(f"Progression suggestion: your completion rate in {strongest['Topic']} is strong; move to the next available exercise or timed challenge.")

    st.divider()
    # 2. Persistent query history
    st.subheader("2. SQL query history")
    history = read_history(st.session_state.authenticated_user_id)
    if history.empty:
        st.caption("Your submitted practice queries will appear here. Your query history will appear here after you submit practice queries. It is associated with your student account.")
    else:
        st.dataframe(history, hide_index=True, use_container_width=True)
        st.download_button("Download query history (CSV)", history.to_csv(index=False), "sql_query_history.csv", "text/csv")

    st.divider()
    # 4. Concept explanations
    st.subheader("3. SQL concept explanations")
    concept = st.selectbox("Choose a SQL concept", ["SELECT", "FROM", "WHERE", "JOIN", "ON", "ORDER BY", "GROUP BY", "COUNT", "DISTINCT"])
    explanations = {
        "SELECT": ("Chooses which columns appear in the result.", "SELECT first_name, last_name FROM Students;"),
        "FROM": ("Identifies the table that supplies the rows.", "SELECT * FROM Students;"),
        "WHERE": ("Filters rows using a condition.", "SELECT * FROM Students WHERE gpa >= 3.5;"),
        "JOIN": ("Combines rows from related tables.", "SELECT Students.first_name, Courses.title FROM Students JOIN Enrollments ON Students.student_id = Enrollments.student_id JOIN Courses ON Enrollments.course_id = Courses.course_id;"),
        "ON": ("Defines the matching condition used by a JOIN.", "... JOIN Enrollments ON Students.student_id = Enrollments.student_id"),
        "ORDER BY": ("Sorts the result by one or more columns.", "SELECT first_name, gpa FROM Students ORDER BY gpa DESC;"),
        "GROUP BY": ("Groups rows that share a value, often for aggregate calculations.", "SELECT program, COUNT(*) FROM Students GROUP BY program;"),
        "COUNT": ("Counts rows or non-NULL values.", "SELECT COUNT(*) FROM Students;"),
        "DISTINCT": ("Removes duplicate values from the selected result.", "SELECT DISTINCT program FROM Students;")
    }
    explanation, example = explanations[concept]
    st.info(explanation)
    st.code(example, language="sql")

    st.divider()
    # 5. Timed challenge mode
    st.subheader("4. Timed SQL challenge")
    challenge = next(e for e in EXERCISES if e["id"] == 5)
    st.write("Challenge: " + challenge["prompt"])
    st.caption("You have 120 seconds. The timer starts when you press Start. This is a practice challenge, not a graded exam.")
    if "challenge_started" not in st.session_state:
        st.session_state.challenge_started = False
    if "challenge_start_time" not in st.session_state:
        st.session_state.challenge_start_time = None

    @st.fragment(run_every="1s")
    def timed_challenge_panel():
        if not st.session_state.challenge_started:
            if st.button("Start 120-second challenge", key="start_timed_challenge"):
                st.session_state.challenge_started = True
                st.session_state.challenge_start_time = time.time()
                st.rerun()
        else:
            remaining = max(0, 120 - int(time.time() - st.session_state.challenge_start_time))
            st.metric("Time remaining", f"{remaining // 60:02d}:{remaining % 60:02d}")
            timed_sql = st.text_area("Your timed SQL query", key="timed_sql", placeholder="SELECT ...")
            if remaining == 0:
                st.error("Time is up. Review the example and try again when ready.")
                st.session_state.challenge_started = False
            elif st.button("Check timed answer", key="check_timed_answer"):
                result, err = run_query(timed_sql)
                expected, expected_err = run_query(challenge["solution"])
                correct = not err and not expected_err and list(result.columns) == list(expected.columns) and normalized_result(result) == normalized_result(expected)
                if correct:
                    st.success("Challenge completed correctly!")
                else:
                    st.warning(err or "Not quite. Check the selected columns and GPA condition, then try again.")
                st.session_state.challenge_started = False

    timed_challenge_panel()

    st.divider()
    # 6. Visual JOIN learning
    st.subheader("5. Visual table relationships for JOIN")
    st.write("The Enrollments table acts as a bridge between Students and Courses.")
    st.graphviz_chart("""digraph G { rankdir=LR; Students [shape=box, label="Students\nstudent_id (PK)"]; Enrollments [shape=box, label="Enrollments\nstudent_id (FK)\ncourse_id (FK)"]; Courses [shape=box, label="Courses\ncourse_id (PK)"]; Students -> Enrollments [label="student_id"]; Enrollments -> Courses [label="course_id"]; }""")
    st.code("SELECT Students.first_name, Courses.title\nFROM Students\nJOIN Enrollments ON Students.student_id = Enrollments.student_id\nJOIN Courses ON Enrollments.course_id = Courses.course_id;", language="sql")

    st.divider()
    # 7. Analytics
    st.subheader("6. Learning analytics")
    attempts_total = sum(st.session_state.attempts.values())
    correct_first = len(st.session_state.first_try_correct)
    hints_total = sum(st.session_state.hints_used.values())
    misses_total = sum(st.session_state.misses.values())
    a, b, c, d = st.columns(4)
    a.metric("Exercises mastered", f"{len(st.session_state.completed)}/{len(EXERCISES)}")
    b.metric("First-try successes", correct_first)
    c.metric("Hints requested", hints_total)
    d.metric("Unsuccessful attempts", misses_total)
    if st.session_state.pretest_submitted and st.session_state.posttest_submitted:
        pre = score_quiz(PRETEST, st.session_state.pretest_answers)
        post = score_quiz(POSTTEST, st.session_state.posttest_answers)
        st.metric("Pre-test to post-test change", f"{post - pre:+d} points", delta=f"Pre {pre}/{len(PRETEST)} · Post {post}/{len(POSTTEST)}")
    else:
        st.caption("Complete both assessments to see the pre-test/post-test score comparison.")
    st.caption("Analytics are descriptive prototype measures; the short quizzes are not validated assessments.")

else:
    st.header("Practice exercises")
    idx = st.selectbox(
        "Choose an exercise",
        options=list(range(len(EXERCISES))),
        format_func=lambda i: f"{i + 1}. {EXERCISES[i]['title']} ({EXERCISES[i]['topic']})",
        index=st.session_state.exercise_index,
    )
    st.session_state.exercise_index = idx
    exercise = EXERCISES[idx]
    exercise_key = str(exercise["id"])
    st.caption(f"Exercise {idx + 1} of {len(EXERCISES)} · {exercise['topic']} · {exercise['difficulty']}")
    st.subheader(exercise["title"])
    st.write(exercise["prompt"])
    st.info("Tip: Try writing your query before asking for a hint. The tutor reveals more specific hints gradually.")

    current_misses = st.session_state.misses.get(exercise_key, 0)
    current_hints = st.session_state.hints_used.get(exercise_key, 0)
    current_attempts = st.session_state.attempts.get(exercise_key, 0)
    if exercise["id"] in st.session_state.completed:
        st.success("Adaptive recommendation: You have mastered this exercise. Try the next exercise.")
    elif current_misses >= 2:
        st.warning(
            "Adaptive recommendation: You have had multiple unsuccessful attempts. "
            "Review the next available hint and check the table/column guide before trying again."
        )
    elif current_misses == 1 or current_hints > 0:
        st.info(
            "Adaptive recommendation: Review the feedback and use the next hint only if you need more support."
        )
    else:
        st.caption("Adaptive support: The tutor starts with independent practice and increases guidance when needed.")

    with st.expander("Available tables and columns"):
        st.code(
            "Students(student_id, first_name, last_name, program, admission_year, gpa)\n"
            "Courses(course_id, title, department)\n"
            "Enrollments(enrollment_id, student_id, course_id, term)",
            language="text",
        )

    default_query = st.session_state.query_text.get(exercise_key, "")
    sql_input = st.text_area("Write your SQL query", value=default_query, height=120, key=f"sql_{exercise_key}", placeholder="SELECT ...")
    st.session_state.query_text[exercise_key] = sql_input

    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        run_clicked = st.button("▶ Run query", type="primary", use_container_width=True)
    with col2:
        hint_clicked = st.button("💡 Get a hint", use_container_width=True)
    with col3:
        if exercise["id"] in st.session_state.completed:
            st.success("Exercise completed")

    if run_clicked:
        st.session_state.attempts[exercise_key] = st.session_state.attempts.get(exercise_key, 0) + 1
        result_df, error = run_query(sql_input)

        if error:
            st.session_state.misses[exercise_key] = st.session_state.misses.get(exercise_key, 0) + 1
            st.session_state.last_feedback[exercise_key] = error
            st.session_state.feedback_events.append({
                "Exercise": exercise["title"],
                "Outcome": "SQL error",
                "Feedback": error
            })
            save_attempt(st.session_state.authenticated_user_id, exercise, sql_input, "SQL error", error, st.session_state.hints_used.get(exercise_key, 0))
            st.error(error)
            if "no such table" in error.lower() or "no such column" in error.lower():
                st.caption("Learning tip: Check the Database Guide for the exact table and column names.")
            elif "syntax" in error.lower():
                st.caption("Learning tip: Check commas, keywords, quotes, and the order of SQL clauses.")
            else:
                st.caption("Learning tip: Start with a simple SELECT statement and add one clause at a time.")
        else:
            st.subheader("Query results")
            st.dataframe(result_df, use_container_width=True)
            expected_df, expected_error = run_query(exercise["solution"])
            is_correct = (
                expected_error is None
                and list(result_df.columns) == list(expected_df.columns)
                and normalized_result(result_df) == normalized_result(expected_df)
            )

            if is_correct:
                if st.session_state.attempts[exercise_key] == 1 and st.session_state.hints_used.get(exercise_key, 0) == 0:
                    st.session_state.first_try_correct.add(exercise["id"])
                st.session_state.completed.add(exercise["id"])
                st.session_state.last_feedback[exercise_key] = "Correct"
                st.session_state.feedback_events.append({
                    "Exercise": exercise["title"],
                    "Outcome": "Correct",
                    "Feedback": "Query output matched the expected result."
                })
                save_attempt(st.session_state.authenticated_user_id, exercise, sql_input, "Correct", "Query output matched the expected result.", st.session_state.hints_used.get(exercise_key, 0))
                st.success("Correct! Your query returns the expected result.")
                st.write("**Why it works:** " + exercise["explanation"])
                st.balloons()
            else:
                st.session_state.misses[exercise_key] = st.session_state.misses.get(exercise_key, 0) + 1
                st.session_state.last_feedback[exercise_key] = "Output did not match the expected result."
                st.session_state.feedback_events.append({
                    "Exercise": exercise["title"],
                    "Outcome": "Incorrect result",
                    "Feedback": "Query ran, but its columns or rows did not match the task."
                })
                save_attempt(st.session_state.authenticated_user_id, exercise, sql_input, "Incorrect result", "Query ran, but its output did not match the task.", st.session_state.hints_used.get(exercise_key, 0))
                st.warning("Your query ran successfully, but its output does not yet match the task.")
                st.caption(
                    "Learning tip: Compare the requested columns and conditions with your result. "
                    "For JOIN exercises, check both table relationships in the ON clauses."
                )

    if hint_clicked:
        used = st.session_state.hints_used.get(exercise_key, 0)
        misses = st.session_state.misses.get(exercise_key, 0)

        # After repeated unsuccessful attempts, begin at a more specific hint.
        adaptive_start = 1 if misses >= 2 else 0
        hint_index = min(max(used, adaptive_start), len(exercise["hints"]) - 1)
        st.session_state.hints_used[exercise_key] = used + 1
        st.info(f"**Hint {hint_index + 1}:** {exercise['hints'][hint_index]}")
        if hint_index == len(exercise["hints"]) - 1:
            st.caption("This is the most specific hint. Apply it yourself before checking the solution.")
        elif misses >= 2:
            st.caption("The tutor increased the hint level because you have had repeated difficulty with this exercise.")

    last_feedback = st.session_state.last_feedback.get(exercise_key)
    if last_feedback and last_feedback != "Correct":
        st.caption(f"Most recent feedback: {last_feedback}")
    if exercise["id"] in st.session_state.completed:
        st.success("You've completed this exercise. Try the next one to keep practicing.")
    nav1, nav2, nav3 = st.columns([1, 1, 2])
    with nav1:
        if st.button("← Previous", disabled=(idx == 0), use_container_width=True):
            st.session_state.exercise_index = idx - 1
            st.rerun()
    with nav2:
        if st.button("Next →", disabled=(idx == len(EXERCISES) - 1), use_container_width=True):
            st.session_state.exercise_index = idx + 1
            st.rerun()
    with nav3:
        st.caption("Safety: only single, read-only SELECT queries are allowed. This is a learning prototype, not a production assessment system.")

with st.expander("About this prototype"):
    st.write(
        "This prototype uses predefined hints and transparent rule-based adaptation rather than a live AI model. "
        "After repeated unsuccessful attempts, it recommends additional support and begins hint delivery at a "
        "more specific level. It also tracks attempts, incorrect results, hint usage, completion, and first-try "
        "success. This makes the adaptation visible and testable during the milestone demonstration. "
        "A future version could use richer error classification or an AI-generated tutoring dialogue."
    )
