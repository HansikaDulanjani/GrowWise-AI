
import streamlit as st
from html import escape

from database.db import get_connection


# GET EMPLOYEE PROFILE

def get_employee_profile(user_id):

    connection = get_connection()

    try:
        result = connection.execute(
            """
            SELECT
                u.user_id,
                u.full_name,
                u.email,
                u.user_role,
                d.department_name,
                j.role_name,
                j.role_id
            FROM users u
            LEFT JOIN departments d
                ON u.department_id = d.department_id
            LEFT JOIN job_roles j
                ON u.role_id = j.role_id
            WHERE u.user_id = ?
            """,
            (user_id,)
        ).fetchone()

        return dict(result) if result else None

    finally:
        connection.close()


# GET ENROLLED COURSES

def get_employee_courses(user_id):

    connection = get_connection()

    try:
        results = connection.execute(
            """
            SELECT
                c.course_id,
                c.course_title,
                c.description,
                c.difficulty_level,
                c.duration_hours,
                c.resource_url,
                s.skill_name,
                e.progress,
                e.status,
                e.enrolled_at,
                e.completed_at
            FROM enrollments e
            JOIN courses c
                ON e.course_id = c.course_id
            LEFT JOIN skills s
                ON c.skill_id = s.skill_id
            WHERE e.user_id = ?
            ORDER BY e.enrolled_at DESC
            """,
            (user_id,)
        ).fetchall()

        return [dict(row) for row in results]

    finally:
        connection.close()


# GET EMPLOYEE SKILLS

def get_employee_skills(user_id):

    connection = get_connection()

    try:
        results = connection.execute(
            """
            SELECT
                s.skill_id,
                s.skill_name,
                s.skill_category,
                es.proficiency_level
            FROM employee_skills es
            JOIN skills s
                ON es.skill_id = s.skill_id
            WHERE es.user_id = ?
            ORDER BY s.skill_category, s.skill_name
            """,
            (user_id,)
        ).fetchall()

        return [dict(row) for row in results]

    finally:
        connection.close()


# GET SKILL GAPS

def get_employee_skill_gaps(user_id, role_id):

    if role_id is None:
        return []

    connection = get_connection()

    try:
        results = connection.execute(
            """
            SELECT
                s.skill_id,
                s.skill_name,
                s.skill_category,
                rrs.required_level,
                COALESCE(es.proficiency_level, 0) AS current_level,
                rrs.required_level -
                    COALESCE(es.proficiency_level, 0) AS skill_gap
            FROM role_required_skills rrs
            JOIN skills s
                ON rrs.skill_id = s.skill_id
            LEFT JOIN employee_skills es
                ON es.skill_id = rrs.skill_id
                AND es.user_id = ?
            WHERE rrs.role_id = ?
            AND COALESCE(es.proficiency_level, 0)
                < rrs.required_level
            ORDER BY skill_gap DESC, s.skill_name
            """,
            (user_id, role_id)
        ).fetchall()

        return [dict(row) for row in results]

    finally:
        connection.close()


# GET PERSONALIZED COURSE RECOMMENDATIONS

def get_recommended_courses(user_id, role_id):

    if role_id is None:
        return []

    connection = get_connection()

    try:
        results = connection.execute(
            """
            SELECT
                c.course_id,
                c.course_title,
                c.description,
                c.difficulty_level,
                c.duration_hours,
                c.resource_url,
                s.skill_name,
                s.skill_category
            FROM courses c
            JOIN skills s
                ON c.skill_id = s.skill_id
            WHERE c.skill_id IN (
                SELECT rrs.skill_id
                FROM role_required_skills rrs
                LEFT JOIN employee_skills es
                    ON es.skill_id = rrs.skill_id
                    AND es.user_id = ?
                WHERE rrs.role_id = ?
                AND COALESCE(es.proficiency_level, 0)
                    < rrs.required_level
            )
            AND c.course_id NOT IN (
                SELECT course_id
                FROM enrollments
                WHERE user_id = ?
            )
            ORDER BY c.course_title
            """,
            (user_id, role_id, user_id)
        ).fetchall()

        return [dict(row) for row in results]

    finally:
        connection.close()


# GET ASSESSMENT RESULTS

def get_employee_assessments(user_id):

    connection = get_connection()

    try:
        results = connection.execute(
            """
            SELECT
                a.assessment_name,
                s.skill_name,
                ar.score,
                ar.assessment_date
            FROM assessment_results ar
            JOIN assessments a
                ON ar.assessment_id = a.assessment_id
            LEFT JOIN skills s
                ON a.skill_id = s.skill_id
            WHERE ar.user_id = ?
            ORDER BY ar.assessment_date DESC
            """,
            (user_id,)
        ).fetchall()

        return [dict(row) for row in results]

    finally:
        connection.close()


# LOAD ALL DASHBOARD DATA

def get_employee_dashboard_data(user_id):

    profile = get_employee_profile(user_id)

    if not profile:
        return None

    courses = get_employee_courses(user_id)
    skills = get_employee_skills(user_id)

    skill_gaps = get_employee_skill_gaps(
        user_id,
        profile["role_id"]
    )

    recommendations = get_recommended_courses(
        user_id,
        profile["role_id"]
    )

    assessments = get_employee_assessments(user_id)

    return {
        "profile": profile,
        "courses": courses,
        "skills": skills,
        "skill_gaps": skill_gaps,
        "recommendations": recommendations,
        "assessments": assessments
    }


# DASHBOARD METRIC CARD

def display_metric(title, value, description, icon):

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


# DISPLAY COURSE CARD

def display_course(course):

    with st.container(border=True):

        st.markdown(f"**{course['course_title']}**")

        skill = course.get("skill_name") or "General"

        difficulty = course.get("difficulty_level") or "Not specified"

        duration = float(course.get("duration_hours") or 0)

        st.caption(
            f"{skill} · {difficulty} · {duration:g} hours"
        )

        progress = max(
            0,
            min(100, int(course.get("progress") or 0))
        )

        st.progress(progress / 100)

        st.caption(f"{progress}% completed")

        if course.get("resource_url"):

            st.link_button(
                "Continue learning ↗",
                course["resource_url"],
                use_container_width=True
            )


# EMPLOYEE DASHBOARD

def render_employee_dashboard(user):

    data = get_employee_dashboard_data(user["user_id"])

    if not data:
        st.error("Unable to load your employee profile.")
        return

    profile = data["profile"]
    courses = data["courses"]
    skills = data["skills"]
    skill_gaps = data["skill_gaps"]
    recommendations = data["recommendations"]
    assessments = data["assessments"]

    # CALCULATE LEARNING METRICS

    total_courses = len(courses)

    completed_courses = [
        course for course in courses
        if (course["status"] or "").lower() == "completed"
    ]

    active_courses = [
        course for course in courses
        if (course["status"] or "").lower() != "completed"
    ]

    average_progress = (
        round(
            sum(course["progress"] or 0 for course in courses)
            / total_courses
        )
        if total_courses else 0
    )

    first_name = escape(
        profile["full_name"].split()[0]
    )

    # WELCOME SECTION

    st.html(
        f"""
        <div class="dashboard-welcome">
            <div class="welcome-label">
                YOUR PERSONAL LEARNING SPACE
            </div>

            <h1>Welcome back, {first_name}! 👋</h1>

            <p>
                Keep learning, strengthen your skills and
                take the next step in your career.
            </p>
        </div>
        """
    )

    # EMPLOYEE INFORMATION

    st.caption(
        f"💼 {profile.get('role_name') or 'Employee'}"
        f"  ·  🏢 {profile.get('department_name') or 'Department not assigned'}"
    )

    st.divider()

    # LEARNING OVERVIEW

    st.markdown("### Your learning overview")

    columns = st.columns(4, gap="medium")

    metrics = [
        (
            "ENROLLED COURSES",
            total_courses,
            "Courses in your learning plan",
            "📚"
        ),
        (
            "IN PROGRESS",
            len(active_courses),
            "Courses you are currently learning",
            "📖"
        ),
        (
            "COMPLETED",
            len(completed_courses),
            "Successfully completed courses",
            "🏆"
        ),
        (
            "AVERAGE PROGRESS",
            f"{average_progress}%",
            "Overall learning progress",
            "📈"
        )
    ]

    for column, metric in zip(columns, metrics):
        with column:
            display_metric(*metric)

    st.divider()

    # CURRENT LEARNING

    st.markdown("### Continue your learning")

    if active_courses:

        course_columns = st.columns(2, gap="medium")

        for index, course in enumerate(active_courses):

            with course_columns[index % 2]:
                display_course(course)

    elif completed_courses:

        st.success(
            "Congratulations! You have completed all your enrolled courses."
        )

    else:

        st.info(
            "You have not enrolled in any courses yet. "
            "Explore your recommended courses below."
        )

    if completed_courses:

        with st.expander(
            f"View completed courses ({len(completed_courses)})"
        ):

            for course in completed_courses:
                st.markdown(f"✓ {course['course_title']}")

    st.divider()

    # PERSONALIZED RECOMMENDATIONS

    st.markdown("### Recommended for you")

    st.caption(
        "Learning opportunities based on the skills required "
        "for your current job role."
    )

    if recommendations:

        recommendation_columns = st.columns(2, gap="medium")

        for index, course in enumerate(recommendations[:6]):

            with recommendation_columns[index % 2]:

                with st.container(border=True):

                    st.markdown(
                        f"**{course['course_title']}**"
                    )

                    st.caption(
                        f"🎯 Develop: {course.get('skill_name') or 'General skill'}"
                    )

                    st.write(
                        course.get("description") or
                        "Develop your professional capabilities."
                    )

                    duration = float(
                        course.get("duration_hours") or 0
                    )

                    st.caption(
                        f"{course.get('difficulty_level') or 'Level not specified'}"
                        f" · {duration:g} hours"
                    )

                    if course.get("resource_url"):

                        st.link_button(
                            "Explore course ↗",
                            course["resource_url"],
                            use_container_width=True
                        )

    else:

        st.info(
            "No additional course recommendations are available "
            "for your current skill gaps."
        )

    st.divider()

    # SKILLS AND DEVELOPMENT

    left_column, right_column = st.columns(
        [1, 1],
        gap="large"
    )

    with left_column:

        st.markdown("### My skills")

        if skills:

            for skill in skills:

                st.markdown(
                    f"**{skill['skill_name']}**"
                )

                level = skill["proficiency_level"]

                st.progress(level / 5)

                st.caption(
                    f"{skill['skill_category']} · Level {level}/5"
                )

        else:

            st.info("Your skill profile is not available yet.")

    with right_column:

        st.markdown("### Development opportunities")

        if skill_gaps:

            for skill in skill_gaps[:6]:

                st.markdown(
                    f"**{skill['skill_name']}**"
                )

                st.caption(
                    f"Current level: {skill['current_level']}/5"
                    f" · Required: {skill['required_level']}/5"
                )

                st.progress(
                    skill["current_level"] / 5
                )

        elif profile["role_id"] is None:

            st.info(
                "A job role has not been assigned to your profile."
            )

        else:

            st.success(
                "Your recorded skills meet your role requirements!"
            )

    st.divider()

    # ASSESSMENT RESULTS

    st.markdown("### My assessment results")

    if assessments:

        st.dataframe(
            [
                {
                    "Assessment": item["assessment_name"],
                    "Skill": item.get("skill_name") or "General",
                    "Score": f"{item['score']:g}%",
                    "Date": item["assessment_date"]
                }
                for item in assessments
            ],
            use_container_width=True,
            hide_index=True
        )

        scores = [
            float(item["score"])
            for item in assessments
        ]

        average_score = sum(scores) / len(scores)

        st.html(
            f"""
            <div class="assessment-average-card">

                <div class="assessment-average-label">
                    Average assessment score
                </div>

                <div class="assessment-average-value">
                    {average_score:.1f}%
                </div>

            </div>
            """
        )

    else:

        st.info(
            "You have not completed any assessments yet."
        )

    # DASHBOARD FOOTER

        st.html(
        """
        <div class="dashboard-footer">
            © 2026 GrowWise AI · Intelligent Learning & Development
        </div>
        """
    )
