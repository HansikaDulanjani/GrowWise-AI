
from database.db import get_connection


# EMPLOYEE PROFILE

def get_employee_profile(user_id):
    """Return employee role and department information."""

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT
                u.user_id,
                u.full_name,
                u.email,
                u.role_id,
                j.role_name,
                d.department_name
            FROM users u
            LEFT JOIN job_roles j
                ON u.role_id = j.role_id
            LEFT JOIN departments d
                ON u.department_id = d.department_id
            WHERE u.user_id = ?
              AND u.user_role = 'employee'
            """,
            (user_id,)
        ).fetchone()

        return dict(row) if row else None

    finally:
        connection.close()


# EMPLOYEE SKILL GAP ANALYSIS

def get_employee_skill_gaps(user_id, role_id):
    """
    Compare employee proficiency with the required proficiency
    for the employee's assigned job role.

    Employees without a recorded skill are treated as level 0.
    """

    if role_id is None:
        return []

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                s.skill_id,
                s.skill_name,
                s.skill_category,
                COALESCE(es.proficiency_level, 0) AS current_level,
                rrs.required_level,
                MAX(
                    rrs.required_level -
                    COALESCE(es.proficiency_level, 0),
                    0
                ) AS skill_gap
            FROM role_required_skills rrs

            INNER JOIN skills s
                ON rrs.skill_id = s.skill_id

            LEFT JOIN employee_skills es
                ON es.skill_id = s.skill_id
                AND es.user_id = ?

            WHERE rrs.role_id = ?

            ORDER BY
                skill_gap DESC,
                s.skill_name ASC
            """,
            (user_id, role_id)
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


# RECOMMENDED COURSES

def get_recommended_courses(user_id, role_id, limit=6):
    """
    Recommend courses that develop skills required by
    the employee's job role but not yet at the required level.
    """

    if role_id is None:
        return []

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                c.course_id,
                c.course_title,
                c.description,
                c.difficulty_level,
                c.duration_hours,
                c.resource_url,
                s.skill_id,
                s.skill_name,
                COALESCE(es.proficiency_level, 0) AS current_level,
                rrs.required_level

            FROM role_required_skills rrs

            INNER JOIN skills s
                ON rrs.skill_id = s.skill_id

            INNER JOIN courses c
                ON c.skill_id = s.skill_id

            LEFT JOIN employee_skills es
                ON es.skill_id = s.skill_id
                AND es.user_id = ?

            WHERE rrs.role_id = ?
              AND COALESCE(es.proficiency_level, 0)
                  < rrs.required_level

              AND NOT EXISTS (
                  SELECT 1
                  FROM enrollments e
                  WHERE e.user_id = ?
                    AND e.course_id = c.course_id
                    AND LOWER(e.status) IN (
                        'enrolled',
                        'in progress',
                        'completed'
                    )
              )

            ORDER BY
                (rrs.required_level -
                 COALESCE(es.proficiency_level, 0)) DESC,
                c.course_title ASC

            LIMIT ?
            """,
            (user_id, role_id, user_id, limit)
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()
