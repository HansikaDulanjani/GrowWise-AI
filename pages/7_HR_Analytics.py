
import streamlit as st
import pandas as pd
import plotly.express as px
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

st.markdown("""
<style>
.hr-hero {
    background: linear-gradient(120deg, #E7F1E7, #F3F6F0);
    border: 1px solid #DCEBDD;
    border-radius: 18px;
    padding: 25px;
    margin-bottom: 22px;
}
.hr-hero h2 {
    color: #344F40;
    margin-bottom: 8px;
}
.hr-hero p {
    color: #587A67;
    font-size: 16px;
    margin-bottom: 0;
}
.hr-kpi-card {
    background: #DCEBDD;
    border: 1px solid #C9DEC9;
    border-radius: 15px;
    padding: 20px;
    min-height: 135px;
}
.hr-kpi-label {
    color: #587A67;
    font-size: 13px;
    font-weight: 700;
    margin-bottom: 12px;
}
.hr-kpi-value {
    color: #344F40;
    font-size: 32px;
    font-weight: 750;
}
.hr-kpi-note {
    color: #587A67;
    font-size: 12px;
    margin-top: 5px;
}
.hr-section-title {
    color: #344F40;
    font-size: 22px;
    font-weight: 700;
}
</style>
""", unsafe_allow_html=True)


# AUTHENTICATION

user = require_auth(allowed_roles=["hr"])


# DATABASE QUERIES

def get_hr_analytics():

    connection = get_connection()

    try:
        employees = connection.execute("""
            SELECT
                u.user_id,
                u.full_name,
                d.department_name,
                j.role_name
            FROM users u
            LEFT JOIN departments d
                ON u.department_id = d.department_id
            LEFT JOIN job_roles j
                ON u.role_id = j.role_id
            WHERE u.user_role = 'employee'
        """).fetchall()

        enrollments = connection.execute("""
            SELECT
                e.enrollment_id,
                e.progress,
                e.status,
                c.course_title,
                d.department_name
            FROM enrollments e
            JOIN users u
                ON e.user_id = u.user_id
            JOIN courses c
                ON e.course_id = c.course_id
            LEFT JOIN departments d
                ON u.department_id = d.department_id
            WHERE u.user_role = 'employee'
        """).fetchall()

        skills = connection.execute("""
            SELECT
                s.skill_name,
                s.skill_category,
                AVG(es.proficiency_level) AS average_level
            FROM employee_skills es
            JOIN users u
                ON es.user_id = u.user_id
            JOIN skills s
                ON es.skill_id = s.skill_id
            WHERE u.user_role = 'employee'
            GROUP BY s.skill_id, s.skill_name, s.skill_category
            ORDER BY average_level DESC
        """).fetchall()

        assessments = connection.execute("""
            SELECT
                a.assessment_name,
                s.skill_name,
                ar.score,
                ar.assessment_date,
                u.full_name
            FROM assessment_results ar
            JOIN users u
                ON ar.user_id = u.user_id
            JOIN assessments a
                ON ar.assessment_id = a.assessment_id
            LEFT JOIN skills s
                ON a.skill_id = s.skill_id
            WHERE u.user_role = 'employee'
        """).fetchall()

        departments = connection.execute("""
            SELECT
                d.department_name,
                COUNT(DISTINCT u.user_id) AS employee_count
            FROM departments d
            LEFT JOIN users u
                ON d.department_id = u.department_id
                AND u.user_role = 'employee'
            GROUP BY d.department_id, d.department_name
            ORDER BY employee_count DESC
        """).fetchall()

        return {
            "employees": [dict(row) for row in employees],
            "enrollments": [dict(row) for row in enrollments],
            "skills": [dict(row) for row in skills],
            "assessments": [dict(row) for row in assessments],
            "departments": [dict(row) for row in departments]
        }

    finally:
        connection.close()


# LOAD ANALYTICS

try:
    data = get_hr_analytics()
except Exception as error:
    st.error(f"Unable to load HR analytics: {error}")
    st.stop()

employees = data["employees"]
enrollments = data["enrollments"]
skills = data["skills"]
assessments = data["assessments"]
departments = data["departments"]

employee_df = pd.DataFrame(employees)
enrollment_df = pd.DataFrame(enrollments)
skill_df = pd.DataFrame(skills)
assessment_df = pd.DataFrame(assessments)
department_df = pd.DataFrame(departments)


# PAGE HEADER

st.markdown("""
<div class="hr-hero">
    <h2>📊 HR Analytics Dashboard</h2>
    <p>
        Monitor workforce learning, employee skill development
        and training performance across your organization.
    </p>
</div>
""", unsafe_allow_html=True)


# KPI CALCULATIONS

total_employees = len(employees)
total_departments = len([
    d for d in departments if d["employee_count"] > 0
])
total_enrollments = len(enrollments)

completed = sum(
    1 for item in enrollments
    if str(item["status"]).lower() == "completed"
)

average_progress = (
    sum(float(item["progress"] or 0) for item in enrollments)
    / total_enrollments
    if total_enrollments else 0
)

average_assessment = (
    sum(float(item["score"] or 0) for item in assessments)
    / len(assessments)
    if assessments else 0
)


# KPI CARDS

st.markdown("### Organization Overview")

kpi_columns = st.columns(4)

kpis = [
    ("Total Employees", total_employees, "Registered employees"),
    ("Departments", total_departments, "Active departments"),
    ("Course Enrollments", total_enrollments, "Total learning enrollments"),
    ("Average Progress", f"{average_progress:.0f}%", "Across enrolled courses")
]

for column, (label, value, note) in zip(kpi_columns, kpis):

    with column:
        st.markdown(f"""
        <div class="hr-kpi-card">
            <div class="hr-kpi-label">{label}</div>
            <div class="hr-kpi-value">{value}</div>
            <div class="hr-kpi-note">{note}</div>
        </div>
        """, unsafe_allow_html=True)


st.divider()


# LEARNING PERFORMANCE

st.markdown("### 📚 Learning Performance")

col1, col2 = st.columns(2, gap="large")

with col1:

    st.markdown("#### Course Completion Status")

    if enrollment_df.empty:

        st.info("No course enrollment data available.")

    else:

        status_df = (
            enrollment_df["status"]
            .fillna("Unknown")
            .str.replace("_", " ")
            .str.title()
            .value_counts()
            .reset_index()
        )

        status_df.columns = ["Status", "Employees"]

        fig = px.pie(
            status_df,
            names="Status",
            values="Employees",
            hole=0.58,
            color_discrete_sequence=[
                "#587A67",
                "#A8D5B5",
                "#DCEBDD",
                "#88A994"
            ]
        )

        fig.update_traces(
            textposition="inside",
            textinfo="percent+label"
        )

        fig.update_layout(
            height=350,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#344F40", size=13),
            legend=dict(font=dict(color="#344F40")),
            margin=dict(l=15, r=15, t=25, b=15)
        )

        st.plotly_chart(fig, use_container_width=True)


with col2:

    st.markdown("#### Employee Distribution")

    if department_df.empty or department_df["employee_count"].sum() == 0:

        st.info("No department information available.")

    else:

        chart_df = department_df[
            department_df["employee_count"] > 0
        ].copy()

        fig = px.bar(
            chart_df,
            x="department_name",
            y="employee_count",
            text="employee_count"
        )

        fig.update_traces(
            marker_color="#587A67",
            textposition="outside",
            textfont=dict(color="#344F40")
        )

        fig.update_layout(
            height=350,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#344F40", size=13),
            xaxis_title="Department",
            yaxis_title="Employees",
            xaxis=dict(tickfont=dict(color="#344F40")),
            yaxis=dict(
                gridcolor="#DCEBDD",
                tickfont=dict(color="#344F40")
            ),
            margin=dict(l=15, r=25, t=30, b=60)
        )

        st.plotly_chart(fig, use_container_width=True)


st.divider()


# SKILL ANALYTICS

st.markdown("### 🎯 Workforce Skill Development")

if skill_df.empty:

    st.info("No employee skill records available yet.")

else:

    fig = px.bar(
        skill_df.sort_values("average_level"),
        x="average_level",
        y="skill_name",
        orientation="h",
        text="average_level",
        range_x=[0, 5]
    )

    fig.update_traces(
        marker_color="#587A67",
        texttemplate="%{text:.1f}/5",
        textposition="outside",
        cliponaxis=False
    )

    fig.update_layout(
        height=max(350, len(skill_df) * 55),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#344F40", size=13),
        xaxis=dict(
            title="Average Proficiency Level",
            dtick=1,
            gridcolor="#DCEBDD"
        ),
        yaxis=dict(
            title="",
            automargin=True,
            tickfont=dict(color="#344F40", size=13)
        ),
        margin=dict(l=160, r=55, t=25, b=35)
    )

    st.plotly_chart(fig, use_container_width=True)


st.divider()


# ASSESSMENT ANALYTICS

st.markdown("### 📝 Employee Assessment Performance")

if assessment_df.empty:

    st.info("No employee assessment records available.")

else:

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("#### Overall Assessment Average")

        st.markdown(f"""
        <div class="hr-kpi-card">
            <div class="hr-kpi-label">AVERAGE ASSESSMENT SCORE</div>
            <div class="hr-kpi-value">{average_assessment:.1f}%</div>
            <div class="hr-kpi-note">
                Based on {len(assessments)} assessment results
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col2:

        st.markdown("#### Assessment Results by Skill")

        score_df = (
            assessment_df
            .groupby("skill_name", dropna=False)["score"]
            .mean()
            .reset_index()
        )

        score_df["skill_name"] = (
            score_df["skill_name"].fillna("General")
        )

        fig = px.bar(
            score_df,
            x="skill_name",
            y="score",
            text="score"
        )

        fig.update_traces(
            marker_color="#587A67",
            texttemplate="%{text:.1f}%",
            textposition="outside"
        )

        fig.update_layout(
            height=350,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#344F40", size=13),
            yaxis=dict(
                range=[0, 110],
                gridcolor="#DCEBDD"
            ),
            xaxis_title="Skill",
            yaxis_title="Average Score (%)",
            margin=dict(l=15, r=20, t=30, b=60)
        )

        st.plotly_chart(fig, use_container_width=True)


st.divider()


# EMPLOYEE DIRECTORY

st.markdown("### 👥 Employee Overview")

if employee_df.empty:

    st.info("No employee records available.")

else:

    display_df = employee_df[
        ["full_name", "department_name", "role_name"]
    ].copy()

    display_df.columns = [
        "Employee",
        "Department",
        "Job Role"
    ]

    display_df = display_df.fillna("Not assigned")

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )


# PAGE FOOTER

st.divider()

st.caption(
    "🌱 GrowWise AI · Empowering people through intelligent learning."
)
