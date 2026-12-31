
import streamlit as st
from pathlib import Path
from html import escape

from modules.authentication import require_auth
from modules.employee_dashboard import get_employee_skills


# PAGE CONFIGURATION

st.set_page_config(
    page_title="My Skills | GrowWise AI",
    page_icon="🎯",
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


# LOAD EMPLOYEE SKILLS

skills = get_employee_skills(user["user_id"])


# SKILL LEVEL DEFINITIONS

LEVEL_NAMES = {
    1: "Beginner",
    2: "Basic",
    3: "Intermediate",
    4: "Advanced",
    5: "Expert"
}


# PAGE HEADER

st.html("""
<div class="dashboard-welcome">

    <div class="welcome-label">
        PERSONAL SKILL PROFILE
    </div>

    <h1>My Skills 🎯</h1>

    <p>
        Understand your current capabilities and track
        the professional skills you have developed.
    </p>

</div>
""")


st.divider()


# SKILL OVERVIEW

st.markdown("### Your skill overview")


total_skills = len(skills)

average_level = (
    sum(skill["proficiency_level"] for skill in skills)
    / total_skills
    if total_skills else 0
)

categories = sorted({
    skill["skill_category"]
    for skill in skills
    if skill["skill_category"]
})

columns = st.columns(3, gap="medium")

overview = [
    ("TOTAL SKILLS", total_skills, "Skills in your profile", "🎯"),
    ("SKILL CATEGORIES", len(categories), "Different skill areas", "📂"),
    ("AVERAGE PROFICIENCY", f"{average_level:.1f}/5", "Across recorded skills", "📊")
]

for column, item in zip(columns, overview):

    title, value, description, icon = item

    with column:

        st.html(
            f"""
            <div class="dashboard-info-card">

                <div class="info-icon">{icon}</div>

                <div class="info-label">{title}</div>

                <div class="info-value">{value}</div>

                <div class="info-description">{description}</div>

            </div>
            """
        )


st.divider()


# SKILL PROFILE

st.markdown("### Your professional skill profile")

st.caption(
    "Your skill levels are based on the proficiency records "
    "currently stored in GrowWise AI."
)


if not skills:

    st.info(
        "No skills have been added to your profile yet. "
        "Your HR team can update your skill records."
    )

else:

    for category in categories:

        category_skills = [
            skill for skill in skills
            if skill["skill_category"] == category
        ]

        st.markdown(f"#### {escape(category)}")

        skill_columns = st.columns(2, gap="medium")

        for index, skill in enumerate(category_skills):

            with skill_columns[index % 2]:

                level = int(skill["proficiency_level"])

                level_name = LEVEL_NAMES.get(
                    level,
                    "Not specified"
                )

                skill_name = escape(skill["skill_name"])

                st.html(
                    f"""
                    <div class="my-skill-card">

                        <div class="my-skill-card-header">

                            <div class="my-skill-name">
                                {skill_name}
                            </div>

                            <div class="my-skill-level">
                                {level_name}
                            </div>

                        </div>

                        <div class="my-skill-progress-track">

                            <div
                                class="my-skill-progress-fill"
                                style="width: {level * 20}%;">
                            </div>

                        </div>

                        <div class="my-skill-card-footer">
                            Proficiency level: {level}/5
                        </div>

                    </div>
                    """
                )

        st.write("")


st.divider()


# SKILL DEVELOPMENT GUIDE

st.markdown("### Understanding your proficiency levels")

guide_columns = st.columns(5, gap="small")

for level, name in LEVEL_NAMES.items():

    with guide_columns[level - 1]:

        st.html(
            f"""
            <div class="skill-level-guide">

                <div class="skill-level-number">
                    {level}
                </div>

                <div class="skill-level-name">
                    {name}
                </div>

            </div>
            """
        )


# PAGE FOOTER

st.html("""
<div class="dashboard-footer">
    © 2026 GrowWise AI · Intelligent Learning & Development
</div>
""")
