import re
import bcrypt
import psycopg2
import streamlit as st
from database.db import get_connection


def _user_payload(row):
    if row is None:
        return None
    return {
        "user_id": row["user_id"],
        "full_name": row["full_name"],
        "email": row["email"],
        "user_role": row["user_role"],
        "department": row["department_name"],
        "job_role": row["role_name"],
    }


def authenticate_user(email, password):
    connection = get_connection()
    try:
        user = connection.execute(
            """SELECT u.user_id, u.full_name, u.email, u.password_hash,
                      u.user_role, d.department_name, j.role_name
               FROM users u
               LEFT JOIN departments d ON u.department_id = d.department_id
               LEFT JOIN job_roles j ON u.role_id = j.role_id
               WHERE LOWER(u.email) = LOWER(?)""",
            (email.strip(),),
        ).fetchone()
        if user is None:
            return None
        stored_hash = user["password_hash"]
        if isinstance(stored_hash, str):
            stored_hash = stored_hash.encode("utf-8")
        if not bcrypt.checkpw(password.encode("utf-8"), stored_hash):
            return None
        return _user_payload(user)
    finally:
        connection.close()


def get_registration_options():
    connection = get_connection()
    try:
        departments = connection.execute(
            "SELECT department_id, department_name FROM departments ORDER BY department_name"
        ).fetchall()
        roles = connection.execute(
            "SELECT role_id, role_name, department_id FROM job_roles "
            "WHERE LOWER(role_name) NOT LIKE '%manager%' ORDER BY role_name"
        ).fetchall()
        return departments, roles
    finally:
        connection.close()


def register_user(full_name, email, password, department_id, role_id):
    """Public signup always creates an employee, never an HR/admin account."""
    full_name = full_name.strip()
    email = email.strip().lower()
    if len(full_name) < 2:
        raise ValueError("Please enter your full name.")
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ValueError("Please enter a valid email address.")
    if len(password) < 8:
        raise ValueError("Your password must contain at least 8 characters.")

    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    connection = get_connection()
    try:
        row = connection.execute(
            """INSERT INTO users
               (full_name, email, password_hash, user_role, department_id, role_id)
               VALUES (?, ?, ?, 'employee', ?, ?)
               RETURNING user_id, full_name, email, user_role, department_id, role_id""",
            (full_name, email, password_hash, department_id, role_id),
        ).fetchone()
        connection.commit()
        user = connection.execute(
            """SELECT u.user_id, u.full_name, u.email, u.user_role,
                      d.department_name, j.role_name
               FROM users u
               LEFT JOIN departments d ON u.department_id = d.department_id
               LEFT JOIN job_roles j ON u.role_id = j.role_id
               WHERE u.user_id = ?""",
            (row["user_id"],),
        ).fetchone()
        return _user_payload(user)
    except psycopg2.errors.UniqueViolation:
        connection.rollback()
        raise ValueError("An account with this email already exists. Please sign in instead.")
    finally:
        connection.close()


def login_user(user):
    st.session_state["authenticated"] = True
    st.session_state["user"] = user


def logout_user():
    st.session_state.pop("user", None)
    st.session_state["authenticated"] = False


def require_auth(allowed_roles=None):
    if not st.session_state.get("authenticated", False):
        st.warning("Please log in to access this page.")
        st.stop()
    user = st.session_state.get("user", {})
    if allowed_roles and user.get("user_role") not in allowed_roles:
        st.error("You don't have permission to access this page.")
        st.stop()
    return user
