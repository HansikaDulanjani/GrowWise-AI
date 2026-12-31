
import streamlit as st
from pathlib import Path
from html import escape

from modules.authentication import require_auth

from modules.gap_analyzer import (
    get_employee_profile,
    get_employee_skill_gaps,
    get_recommended_courses
)


# PAGE CONFIGURATION

st.set_page_config(
    page_title="Skills Gap Analysis | GrowWise AI",
    page_icon="📊",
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

st.html("""
<div class="home-page-marker"></div>
""")


# LOAD EMPLOYEE INFORMATION

profile = get_employee_profile(user["user_id"])

if not profile:
    st.error("Unable to load your employee profile.")
    st.stop()

role_id = profile["role_id"]

skill_gaps = get_employee_skill_gaps(
    user["user_id"],
    role_id
)

recommendations = get_recommended_courses(
    user["user_id"],
    role_id
)


# PAGE HEADER

employee_name = escape(
    profile.get("full_name") or "Employee"
)

role_name = escape(
    profile.get("role_name") or "Not assigned"
)

department_name = escape(
    profile.get("department_name") or "Not assigned"
)

st.html(
    f"""
    <div class="dashboard-welcome">

        <div class="welcome-label">
            PERSONALIZED DEVELOPMENT ANALYSIS
        </div>

        <h1>Skills Gap Analysis 📊</h1>

        <p>
            Discover the difference between your current skills
            and the proficiency levels required for your job role.
        </p>

        <div class="gap-employee-meta">
            <span>👤 {employee_name}</span>
            <span>💼 {role_name}</span>
            <span>🏢 {department_name}</span>
        </div>

    </div>
    """
)


st.divider()


# ANALYSIS OVERVIEW

st.markdown("### Your development overview")

total_required = len(skill_gaps)

high_gaps = [
    skill for skill in skill_gaps
    if skill["skill_gap"] >= 3
]

medium_gaps = [
    skill for skill in skill_gaps
    if skill["skill_gap"] == 2
]

low_gaps = [
    skill for skill in skill_gaps
    if skill["skill_gap"] == 1
]

met_requirements = [
    skill for skill in skill_gaps
    if skill["skill_gap"] == 0
]

total_gaps = len(high_gaps) + len(medium_gaps) + len(low_gaps)

columns = st.columns(4, gap="medium")

metrics = [
    (
        "SKILLS TO DEVELOP",
        total_gaps,
        "Skills below required level",
        "🎯"
    ),
    (
        "HIGH PRIORITY",
        len(high_gaps),
        "Gap of 3 or more levels",
        "🔴"
    ),
    (
        "MEDIUM PRIORITY",
        len(medium_gaps),
        "Gap of 2 levels",
        "🟠"
    ),
    (
        "REQUIREMENTS MET",
        len(met_requirements),
        "Skills meeting requirements",
        "🟢"
    )
]

for column, metric in zip(columns, metrics):

    title, value, description, icon = metric

    with column:

        st.html(
            f"""
            <div class="dashboard-info-card gap-overview-card">

                <div class="info-icon">{icon}</div>

                <div class="info-label">{title}</div>

                <div class="info-value">{value}</div>

                <div class="info-description">{description}</div>

            </div>
            """
        )


st.divider()


# CURRENT ROLE INFORMATION

st.markdown("### Your role requirements")

st.html(
    f"""
    <div class="skill-gap-role-card">

        <div class="info-label">
            CURRENT JOB ROLE
        </div>

        <div class="skill-gap-role-name">
            {role_name}
        </div>

        <div class="skill-gap-role-description">
            {department_name}
        </div>

    </div>
    """
)


st.divider()


# SKILL GAP DETAILS

st.markdown("### Detailed skill gap analysis")

st.caption(
    "Your current proficiency is compared with the required "
    "proficiency for your assigned job role."
)


if role_id is None:

    st.warning(
        "No job role is assigned to your profile. "
        "Please contact your HR administrator."
    )

elif not skill_gaps:

    st.info(
        "No required skills have been configured for this job role yet. "
        "Please contact your HR administrator."
    )

else:

    for skill in skill_gaps:

        current = int(skill["current_level"])
        required = int(skill["required_level"])
        gap = int(skill["skill_gap"])

        skill_name = escape(skill["skill_name"])
        category = escape(skill["skill_category"])

        if gap >= 3:
            priority = "High Priority"
            priority_class = "high"

        elif gap == 2:
            priority = "Medium Priority"
            priority_class = "medium"

        elif gap == 1:
            priority = "Low Priority"
            priority_class = "low"

        else:
            priority = "Requirement Met"
            priority_class = "met"

        progress = (
            min(round((current / required) * 100), 100)
            if required > 0 else 100
        )

        st.html(
            f"""
            <div class="skill-gap-card">

                <div class="skill-gap-header">

                    <div>
                        <div class="skill-gap-name">
                            {skill_name}
                        </div>

                        <div class="skill-gap-category">
                            {category}
                        </div>
                    </div>

                    <div class="skill-gap-badge {priority_class}">
                        {priority}
                    </div>

                </div>

                <div class="skill-gap-levels">

                    <div>
                        <span>Current Level</span>
                        <strong>{current}/5</strong>
                    </div>

                    <div>
                        <span>Required Level</span>
                        <strong>{required}/5</strong>
                    </div>

                    <div>
                        <span>Skill Gap</span>
                        <strong>{gap} level(s)</strong>
                    </div>

                </div>

                <div class="skill-gap-progress-track">

                    <div
                        class="skill-gap-progress-fill"
                        style="width: {progress}%;">
                    </div>

                </div>

                <div class="skill-gap-progress-label">
                    {progress}% of required proficiency achieved
                </div>

            </div>
            """
        )


st.divider()


# RECOMMENDED LEARNING OPPORTUNITIES

st.markdown("### Recommended learning opportunities")

st.caption(
    "Explore courses that can help you improve skills "
    "below the proficiency level required for your role."
)


if recommendations:

    course_columns = st.columns(2, gap="medium")

    for index, course in enumerate(recommendations):

        with course_columns[index % 2]:

            with st.container(border=True):

                st.markdown(
                    f"**{escape(course['course_title'])}**"
                )

                st.caption(
                    f"🎯 Skill: {escape(course['skill_name'])}"
                )

                description = (
                    course.get("description")
                    or "Improve your professional capabilities."
                )

                st.write(description)

                duration = float(
                    course.get("duration_hours") or 0
                )

                difficulty = escape(
                    course.get("difficulty_level") or "Not specified"
                )

                st.caption(
                    f"{difficulty} · {duration:g} hours"
                )

                if course.get("resource_url"):

                    st.link_button(
                        "Explore course ↗",
                        course["resource_url"],
                        use_container_width=True
                    )

else:

    if total_gaps == 0 and skill_gaps:

        st.success(
            "Excellent! Your recorded skills meet all "
            "the required proficiency levels for your role."
        )

    else:

        st.info(
            "No additional courses are currently available "
            "for your identified skill gaps."
        )


# PAGE FOOTER

st.html("""
<div class="dashboard-footer">
    © 2026 GrowWise AI · Intelligent Learning & Development
</div>
""")
