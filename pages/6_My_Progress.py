import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

from modules.authentication import require_auth
from modules.employee_dashboard import get_employee_dashboard_data

# LOAD SHARED CSS

BASE_DIR = Path(__file__).resolve().parent.parent
css_path = BASE_DIR / "assets" / "styles.css"

with open(css_path, "r", encoding="utf-8") as file:
    st.html(f"<style>{file.read()}</style>")

# PAGE CONFIGURATION

st.html('<div class="home-page-marker"></div>')

# AUTHENTICATION

user = require_auth(allowed_roles=["employee"])

data = get_employee_dashboard_data(user["user_id"])

if not data:
    st.error("Unable to load your learning progress.")
    st.stop()

profile = data.get("profile") or {}
courses = data.get("courses") or []
skills = data.get("skills") or []
assessments = data.get("assessments") or []

# PAGE HEADER

st.markdown("## 📈 My Learning Progress")

st.caption(
    "Track your learning journey, course completion, "
    "assessment performance and skill development."
)

st.divider()

# PROGRESS SUMMARY

total_courses = len(courses)

completed_courses = sum(
    1 for course in courses
    if str(course.get("status", "")).lower() == "completed"
)

in_progress_courses = sum(
    1 for course in courses
    if str(course.get("status", "")).lower() in
    ["in progress", "in_progress"]
)

average_progress = (
    sum(float(course.get("progress") or 0) for course in courses)
    / total_courses
    if total_courses else 0
)

average_score = (
    sum(float(item.get("score") or 0) for item in assessments)
    / len(assessments)
    if assessments else 0
)

st.markdown("### Your Learning Overview")

kpi_data = [
    ("ENROLLED COURSES", total_courses, "📚"),
    ("COMPLETED COURSES", completed_courses, "✓"),
    ("AVERAGE COMPLETION", f"{average_progress:.0f}%", "📈"),
    (
        "AVERAGE ASSESSMENT SCORE",
        f"{average_score:.1f}%" if assessments else "N/A",
        "🎯"
    )
]

kpi_columns = st.columns(4)

for column, (label, value, icon) in zip(kpi_columns, kpi_data):
    with column:
        st.html(f"""
        <div style="
            background: #DCEBDD;
            border: 1px solid #C9DEC9;
            border-radius: 15px;
            padding: 22px 18px;
            min-height: 135px;
        ">
            <div style="font-size: 23px;">{icon}</div>
            <div style="
                color: #587A67;
                font-size: 12px;
                font-weight: 750;
                margin-top: 8px;
            ">{label}</div>
            <div style="
                color: #344F40;
                font-size: 30px;
                font-weight: 750;
                margin-top: 8px;
            ">{value}</div>
        </div>
        """)

# COURSE PROGRESS

st.markdown("### 📚 Course Progress")

if courses:

    for course in courses:

        title = course.get("course_title", "Untitled Course")
        progress = max(
            0,
            min(100, float(course.get("progress") or 0))
        )
        status = course.get("status", "Not specified")

        with st.container(border=True):

            col1, col2 = st.columns([4, 1])

            with col1:
                st.markdown(f"**{title}**")

            with col2:
                st.caption(str(status).replace("_", " ").title())

            st.progress(int(progress))

            st.caption(f"{progress:.0f}% completed")

else:
    st.info("You haven't enrolled in any courses yet.")

st.divider()

# SKILL DEVELOPMENT

st.markdown("### 🎯 My Skill Development")

if skills:

    skill_names = [
        item.get("skill_name", "Unknown")
        for item in skills
    ]

    skill_levels = [
        float(item.get("proficiency_level") or 0)
        for item in skills
    ]

    skill_df = pd.DataFrame({
        "Skill": skill_names,
        "Proficiency Level": skill_levels
    })

    fig = px.bar(
        skill_df,
        x="Proficiency Level",
        y="Skill",
        orientation="h",
        range_x=[0, 5],
        text="Proficiency Level",
        labels={
            "Proficiency Level": "Skill Level (out of 5)",
            "Skill": ""
        }
    )

    fig.update_traces(
        marker_color="#A8D5B5",
        texttemplate="%{text:.0f}/5",
        textposition="outside",
        cliponaxis=False
    )

    fig.update_layout(
    height=max(300, len(skills) * 55),
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    font=dict(
        color="#344F40",
        size=14
    ),
    xaxis=dict(
        dtick=1,
        showgrid=True,
        gridcolor="#DCEBDD",
        tickfont=dict(color="#344F40")
    ),
    yaxis=dict(
        autorange="reversed",
        tickfont=dict(
            color="#344F40",
            size=14
        )
    ),
    margin=dict(l=10, r=40, t=20, b=20)
)

    st.plotly_chart(fig, use_container_width=True)

else:
    st.info("No skill development records are available yet.")

st.divider()

# ASSESSMENT PERFORMANCE

st.markdown("### 📝 Assessment Performance")

if assessments:

    assessment_df = pd.DataFrame([
        {
            "Assessment": item.get("assessment_name", "Assessment"),
            "Skill": item.get("skill_name", "General"),
            "Score": float(item.get("score") or 0),
            "Date": item.get("assessment_date", "Not available")
        }
        for item in assessments
    ])

    st.dataframe(
        assessment_df,
        use_container_width=True,
        hide_index=True
    )

    fig = px.bar(
        assessment_df,
        x="Assessment",
        y="Score",
        color="Score",
        color_continuous_scale=["#8FBE9E", "#587A67"],
        range_y=[0, 100],
        text="Score"
    )

    fig.update_traces(
        texttemplate="%{text:.0f}%",
        textposition="outside"
    )

    fig.update_layout(
    height=max(300, len(skills) * 55),
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    font=dict(
        color="#344F40",
        size=14
    ),
    xaxis=dict(
        dtick=1,
        showgrid=True,
        gridcolor="#DCEBDD",
        tickfont=dict(color="#344F40")
    ),
    yaxis=dict(
        autorange="reversed",
        showticklabels=True,
        automargin=True,
        tickfont=dict(
            color="#344F40",
            size=14
        )
    ),
    margin=dict(
        l=160,
        r=50,
        t=30,
        b=30
    )
)

    st.plotly_chart(fig, use_container_width=True)

else:
    st.info("No assessment results are available yet.")

# PAGE FOOTER

st.divider()

st.caption(
    "🌱 GrowWise AI · Every step forward is progress."
)
