import streamlit as st
import pandas as pd
from pathlib import Path

from database.db import get_connection
from modules.authentication import require_auth

# LOAD SHARED THEME

BASE_DIR = Path(__file__).resolve().parent.parent
css_path = BASE_DIR / "assets" / "styles.css"
with open(css_path, "r", encoding="utf-8") as file:
    st.html(f"<style>{file.read()}</style>")

# PAGE CONFIGURATION

st.html('<div class="home-page-marker"></div>')
st.html('<div class="hr-role-marker"></div>')

# AUTHENTICATION

user = require_auth(allowed_roles=["hr"])

# DATA ACCESS

def get_management_data():
    connection = get_connection()
    try:
        courses = connection.execute("""
            SELECT c.course_id, c.course_title, c.description,
                   c.difficulty_level, c.duration_hours, c.resource_url,
                   c.skill_id, s.skill_name
            FROM courses c
            LEFT JOIN skills s ON c.skill_id = s.skill_id
            ORDER BY c.course_title
        """).fetchall()

        employees = connection.execute("""
            SELECT user_id, full_name, email
            FROM users
            WHERE user_role = 'employee'
            ORDER BY full_name
        """).fetchall()

        skills = connection.execute("""
            SELECT skill_id, skill_name
            FROM skills
            ORDER BY skill_name
        """).fetchall()

        enrollments = connection.execute("""
            SELECT e.enrollment_id, e.progress, e.status, e.enrolled_at,
                   u.full_name, u.email, c.course_title
            FROM enrollments e
            JOIN users u ON e.user_id = u.user_id
            JOIN courses c ON e.course_id = c.course_id
            WHERE u.user_role = 'employee'
            ORDER BY e.enrolled_at DESC, e.enrollment_id DESC
        """).fetchall()

        programs = connection.execute("""
            SELECT lp.program_id, lp.program_name, lp.description,
                   COUNT(pc.course_id) AS course_count
            FROM learning_programs lp
            LEFT JOIN program_courses pc ON lp.program_id = pc.program_id
            GROUP BY lp.program_id, lp.program_name, lp.description
            ORDER BY lp.program_name
        """).fetchall()

        return {
            "courses": [dict(row) for row in courses],
            "employees": [dict(row) for row in employees],
            "skills": [dict(row) for row in skills],
            "enrollments": [dict(row) for row in enrollments],
            "programs": [dict(row) for row in programs],
        }
    finally:
        connection.close()


def add_course(title, description, skill_id, difficulty, duration, resource_url):
    connection = get_connection()
    try:
        connection.execute("""
            INSERT INTO courses
                (course_title, description, skill_id, difficulty_level,
                 duration_hours, resource_url)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (title.strip(), description.strip(), skill_id, difficulty,
              float(duration), resource_url.strip() or None))
        connection.commit()
    finally:
        connection.close()


def assign_course(course_id, employee_ids):
    connection = get_connection()
    added = 0
    try:
        for employee_id in employee_ids:
            exists = connection.execute("""
                SELECT 1 FROM enrollments
                WHERE user_id = ? AND course_id = ?
            """, (employee_id, course_id)).fetchone()
            if not exists:
                connection.execute("""
                    INSERT INTO enrollments (user_id, course_id, progress, status)
                    VALUES (?, ?, 0, 'Enrolled')
                """, (employee_id, course_id))
                added += 1
        connection.commit()
        return added
    finally:
        connection.close()


def create_program(name, description, course_ids, created_by):
    connection = get_connection()
    try:
        cursor = connection.execute("""
            INSERT INTO learning_programs (program_name, description, created_by)
            VALUES (?, ?, ?) RETURNING program_id
        """, (name.strip(), description.strip(), created_by))
        program_id = cursor.fetchone()["program_id"]
        for course_id in course_ids:
            connection.execute("""
                INSERT INTO program_courses (program_id, course_id)
                VALUES (?, ?)
            """, (program_id, course_id))
        connection.commit()
    finally:
        connection.close()


def add_courses_to_program(program_id, course_ids):
    connection = get_connection()
    added = 0
    try:
        for course_id in course_ids:
            exists = connection.execute("""
                SELECT 1 FROM program_courses
                WHERE program_id = ? AND course_id = ?
            """, (program_id, course_id)).fetchone()
            if not exists:
                connection.execute("""
                    INSERT INTO program_courses (program_id, course_id)
                    VALUES (?, ?)
                """, (program_id, course_id))
                added += 1
        connection.commit()
        return added
    finally:
        connection.close()

# LOAD DATA

try:
    data = get_management_data()
except Exception as error:
    st.error(f"Unable to load learning management data: {error}")
    st.stop()

courses = data["courses"]
employees = data["employees"]
skills = data["skills"]
enrollments = data["enrollments"]
programs = data["programs"]

course_options = {f"{item['course_title']} ({item['difficulty_level'] or 'Not set'})": item["course_id"] for item in courses}
employee_options = {f"{item['full_name']} · {item['email']}": item["user_id"] for item in employees}
skill_options = {item["skill_name"]: item["skill_id"] for item in skills}

# PAGE HEADER

st.markdown("""
<div class="hr-hero">
    <h2>📚 Manage Learning</h2>
    <p>Create learning courses, assign training to employees and organize structured learning programs.</p>
</div>
""", unsafe_allow_html=True)

# SUMMARY

st.markdown("### Learning Overview")
k1, k2, k3, k4 = st.columns(4)
summary = [
    ("Available Courses", len(courses)),
    ("Employees", len(employees)),
    ("Course Enrollments", len(enrollments)),
    ("Learning Programs", len(programs)),
]
for col, (label, value) in zip([k1, k2, k3, k4], summary):
    with col:
        st.markdown(f"""
        <div class="hr-kpi-card">
            <div class="hr-kpi-label">{label}</div>
            <div class="hr-kpi-value">{value}</div>
            <div class="hr-kpi-note">GrowWise learning records</div>
        </div>
        """, unsafe_allow_html=True)

st.divider()

# MANAGEMENT TABS

course_tab, assign_tab, program_tab, records_tab = st.tabs([
    "➕ Create Course", "👥 Assign Training", "🗂️ Learning Programs", "📋 Existing Records"
])

with course_tab:
    st.markdown("### Add a Learning Course")
    st.caption("Add a course to the learning catalogue for employees.")
    with st.form("create_course_form", clear_on_submit=True):
        title = st.text_input("Course title", placeholder="e.g. Advanced Excel for Analytics")
        description = st.text_area("Course description", placeholder="Describe the learning outcomes and topics.")
        skill_choice = st.selectbox("Related skill", ["Not linked"] + list(skill_options.keys()))
        difficulty = st.selectbox("Difficulty level", ["Beginner", "Intermediate", "Advanced"])
        duration = st.number_input("Duration (hours)", min_value=0.5, max_value=500.0, value=5.0, step=0.5)
        resource_url = st.text_input("Learning resource URL (optional)", placeholder="https://...")
        submitted = st.form_submit_button("Create Course", use_container_width=True)
        if submitted:
            if not title.strip():
                st.error("Please enter a course title.")
            elif resource_url.strip() and not resource_url.strip().lower().startswith(("https://", "http://")):
                st.error("Enter a valid URL starting with http:// or https://.")
            else:
                skill_id = skill_options.get(skill_choice)
                try:
                    add_course(title, description, skill_id, difficulty, duration, resource_url)
                    st.success("Course created successfully.")
                    st.rerun()
                except Exception as error:
                    st.error(f"Could not create the course: {error}")

with assign_tab:
    st.markdown("### Assign a Course to Employees")
    st.caption("Choose a course and one or more employees. Existing enrolments will not be duplicated.")
    if not courses or not employees:
        st.info("You need at least one course and one employee to assign training.")
    else:
        with st.form("assign_course_form", clear_on_submit=True):
            selected_course_label = st.selectbox("Select course", list(course_options.keys()))
            selected_employee_labels = st.multiselect("Select employees", list(employee_options.keys()))
            assigned = st.form_submit_button("Assign Course", use_container_width=True)
            if assigned:
                if not selected_employee_labels:
                    st.warning("Select at least one employee.")
                else:
                    selected_ids = [employee_options[label] for label in selected_employee_labels]
                    try:
                        count = assign_course(course_options[selected_course_label], selected_ids)
                        st.success(f"Course assigned successfully. {count} new enrolment(s) created.")
                        st.rerun()
                    except Exception as error:
                        st.error(f"Could not assign the course: {error}")

with program_tab:
    st.markdown("### Create a Learning Program")
    st.caption("Group related courses into a structured learning pathway.")
    with st.form("create_program_form", clear_on_submit=True):
        program_name = st.text_input("Program name", placeholder="e.g. Data Analytics Development")
        program_description = st.text_area("Program description")
        program_course_labels = st.multiselect("Add courses to this program", list(course_options.keys()))
        create_program_button = st.form_submit_button("Create Learning Program", use_container_width=True)
        if create_program_button:
            if not program_name.strip():
                st.error("Please enter a program name.")
            else:
                try:
                    ids = [course_options[label] for label in program_course_labels]
                    create_program(program_name, program_description, ids, user["user_id"])
                    st.success("Learning program created successfully.")
                    st.rerun()
                except Exception as error:
                    st.error(f"Could not create the program: {error}")

    if programs:
        st.markdown("#### Add courses to an existing program")
        program_map = {item["program_name"]: item["program_id"] for item in programs}
        with st.form("update_program_form", clear_on_submit=True):
            chosen_program = st.selectbox("Existing program", list(program_map.keys()))
            additional_courses = st.multiselect("Courses to add", list(course_options.keys()), key="additional_program_courses")
            update_program_button = st.form_submit_button("Add Selected Courses", use_container_width=True)
            if update_program_button:
                if not additional_courses:
                    st.warning("Select at least one course.")
                else:
                    try:
                        count = add_courses_to_program(program_map[chosen_program], [course_options[label] for label in additional_courses])
                        st.success(f"Added {count} course(s) to {chosen_program}.")
                        st.rerun()
                    except Exception as error:
                        st.error(f"Could not update the program: {error}")

with records_tab:
    st.markdown("### Course Catalogue")
    if courses:
        course_df = pd.DataFrame(courses)[["course_title", "skill_name", "difficulty_level", "duration_hours", "resource_url"]].copy()
        course_df.columns = ["Course", "Related Skill", "Level", "Duration (hours)", "Resource"]
        course_df = course_df.fillna("Not specified")
        st.dataframe(course_df, use_container_width=True, hide_index=True)
    else:
        st.info("No courses have been created yet.")

    st.markdown("### Employee Enrolments")
    if enrollments:
        enrollment_df = pd.DataFrame(enrollments)[["full_name", "course_title", "status", "progress", "enrolled_at"]].copy()
        enrollment_df.columns = ["Employee", "Course", "Status", "Progress (%)", "Enrolled At"]
        st.dataframe(enrollment_df, use_container_width=True, hide_index=True)
    else:
        st.info("No employee enrolments are available yet.")

    st.markdown("### Learning Programs")
    if programs:
        program_df = pd.DataFrame(programs)[["program_name", "description", "course_count"]].copy()
        program_df.columns = ["Program", "Description", "Courses"]
        st.dataframe(program_df, use_container_width=True, hide_index=True)
    else:
        st.info("No learning programs have been created yet.")

# PAGE FOOTER

st.divider()
st.caption("🌱 GrowWise AI · Building a culture of continuous learning.")
