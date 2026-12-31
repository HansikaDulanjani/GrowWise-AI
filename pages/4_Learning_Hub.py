
import streamlit as st
from pathlib import Path
from html import escape

from modules.authentication import require_auth
from modules.employee_dashboard import (
    get_employee_profile,
    get_recommended_courses
)

# PAGE CONFIGURATION

st.set_page_config(
    page_title="Learning Hub | GrowWise AI",
    page_icon="📚",
    layout="wide"
)

# LOAD CUSTOM CSS

BASE_DIR = Path(__file__).resolve().parent.parent
css_path = BASE_DIR / "assets" / "styles.css"

with open(css_path, "r", encoding="utf-8") as file:
    st.html(f"<style>{file.read()}</style>")

# AUTHENTICATION

user = require_auth(allowed_roles=["employee"])

# PAGE MARKER

st.html('<div class="home-page-marker"></div>')

# LOAD EMPLOYEE DATA

profile = get_employee_profile(user["user_id"])

if not profile:
    st.error("Unable to load your employee profile.")
    st.stop()

courses = get_recommended_courses(
    user["user_id"],
    profile["role_id"]
)

courses = courses or []

# PAGE HEADER

st.html(f"""
<div class="dashboard-welcome">
    <div class="welcome-label">YOUR PERSONAL LEARNING SPACE</div>
    <h1>Learning Hub 📚</h1>
    <p>Discover learning opportunities and build the skills
    you need to grow in your career.</p>
</div>
""")

st.divider()

# LEARNING OVERVIEW

st.markdown("### Explore your learning opportunities")

total_courses = len(courses)

high_level = sum(
    1 for course in courses
    if str(course.get("difficulty_level", "")).lower() == "advanced"
)

beginner_level = sum(
    1 for course in courses
    if str(course.get("difficulty_level", "")).lower() == "beginner"
)

col1, col2, col3 = st.columns(3)

metrics = [
    ("AVAILABLE COURSES", total_courses, "Courses recommended for you", "📚"),
    ("BEGINNER COURSES", beginner_level, "Start with the fundamentals", "🌱"),
    ("ADVANCED COURSES", high_level, "Develop advanced capabilities", "🚀")
]

for column, metric in zip([col1, col2, col3], metrics):
    title, value, description, icon = metric

    with column:
        st.html(f"""
        <div class="dashboard-info-card">
            <div class="info-icon">{icon}</div>
            <div class="info-label">{title}</div>
            <div class="info-value">{value}</div>
            <div class="info-description">{description}</div>
        </div>
        """)

st.divider()

# SEARCH AND FILTERS

st.markdown("### Find your next learning opportunity")

search_col, level_col = st.columns([2, 1])

with search_col:
    search_text = st.text_input(
        "Search courses",
        placeholder="Search by course title or skill..."
    )

with level_col:
    selected_level = st.selectbox(
        "Difficulty level",
        ["All Levels", "Beginner", "Intermediate", "Advanced"]
    )

filtered_courses = []

for course in courses:
    title = str(course.get("course_title") or "")
    skill = str(course.get("skill_name") or "")
    level = str(course.get("difficulty_level") or "")

    matches_search = (
        search_text.strip().lower() in
        f"{title} {skill}".lower()
    )

    matches_level = (
        selected_level == "All Levels"
        or level.lower() == selected_level.lower()
    )

    if matches_search and matches_level:
        filtered_courses.append(course)

st.divider()

# COURSE LIST

st.markdown("### Recommended courses")

if filtered_courses:

    st.caption(
        f"Showing {len(filtered_courses)} learning opportunities"
    )

    course_columns = st.columns(2, gap="large")

    for index, course in enumerate(filtered_courses):

        with course_columns[index % 2]:

            with st.container(border=True):

                st.markdown(
                    f"#### 📘 {course.get('course_title') or 'Untitled Course'}"
                )

                st.markdown(
                    f"**Related skill:** "
                    f"{course.get('skill_name') or 'General Development'}"
                )

                st.write(
                    course.get("description")
                    or "Develop your professional knowledge and skills."
                )

                duration = float(
                    course.get("duration_hours") or 0
                )

                level = course.get("difficulty_level") or "Not specified"

                st.caption(
                    f"📊 {level}  ·  ⏱️ {duration:g} hours"
                )

                resource_url = course.get("resource_url")

                if resource_url:
                    st.link_button(
                        "Start Learning ↗",
                        resource_url,
                        use_container_width=True
                    )
                else:
                    st.info(
                        "Learning resource link is not available yet."
                    )

else:

    if courses:
        st.info(
            "No courses match your search. Try another keyword or level."
        )
    else:
        st.info(
            "No recommended courses are currently available. "
            "Check back when HR adds more learning opportunities."
        )

# PAGE FOOTER

st.html("""
<div class="dashboard-footer">
    © 2026 GrowWise AI · Intelligent Learning & Development
</div>
""")
