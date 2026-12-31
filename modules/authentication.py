import re
import sqlite3
import bcrypt
from pathlib import Path
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "growwise.db"


def authenticate_user(email, password):
    """Verify login credentials and return user information."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    try:
        user = connection.execute(
            """
            SELECT u.user_id, u.full_name, u.email, u.password_hash,
                   u.user_role, d.department_name, j.role_name
            FROM users u
            LEFT JOIN departments d ON u.department_id = d.department_id
            LEFT JOIN job_roles j ON u.role_id = j.role_id
            WHERE LOWER(u.email) = LOWER(?)
            """,
            (email.strip(),)
        ).fetchone()
        if user is None:
            return None
        if not bcrypt.checkpw(password.encode("utf-8"), user["password_hash"].encode("utf-8")):
            return None
        return {
            "user_id": user["user_id"],
            "full_name": user["full_name"],
            "email": user["email"],
            "user_role": user["user_role"],
            "department": user["department_name"],
            "job_role": user["role_name"]
        }
    finally:
        connection.close()


def get_registration_options():
    """Return available departments and employee job roles."""
    connection = sqlite3.connect(DB_PATH)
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
    """Create a self-registered employee account. Public signup cannot create HR users."""
    full_name = full_name.strip()
    email = email.strip().lower()

    if len(full_name) < 2:
        raise ValueError("Please enter your full name.")
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ValueError("Please enter a valid email address.")
    if len(password) < 8:
        raise ValueError("Your password must contain at least 8 characters.")

    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    try:
        existing = connection.execute(
            "SELECT user_id FROM users WHERE LOWER(email) = LOWER(?)", (email,)
        ).fetchone()
        if existing:
            raise ValueError("An account with this email already exists. Please sign in instead.")

        cursor = connection.execute(
            """INSERT INTO users
               (full_name, email, password_hash, user_role, department_id, role_id)
               VALUES (?, ?, ?, 'employee', ?, ?)""",
            (full_name, email, password_hash, department_id, role_id)
        )
        user_id = cursor.lastrowid
        user = connection.execute(
            """SELECT u.user_id, u.full_name, u.email, u.user_role,
                      d.department_name, j.role_name
               FROM users u
               LEFT JOIN departments d ON u.department_id = d.department_id
               LEFT JOIN job_roles j ON u.role_id = j.role_id
               WHERE u.user_id = ?""",
            (user_id,)
        ).fetchone()
        connection.commit()
        return {
            "user_id": user["user_id"],
            "full_name": user["full_name"],
            "email": user["email"],
            "user_role": "employee",
            "department": user["department_name"],
            "job_role": user["role_name"]
        }
    except sqlite3.IntegrityError:
        connection.rollback()
        raise ValueError("This email is already registered. Please sign in instead.")
    finally:
        connection.close()


def login_user(user):
    """Store authenticated user information in session."""
    st.session_state["authenticated"] = True
    st.session_state["user"] = user


def logout_user():
    """Clear the current authenticated session."""
    st.session_state.pop("user", None)
    st.session_state["authenticated"] = False


def require_auth(allowed_roles=None):
    """Protect pages from unauthorized access."""
    if not st.session_state.get("authenticated", False):
        st.warning("Please log in to access this page.")
        st.stop()
    user = st.session_state.get("user", {})
    if allowed_roles and user.get("user_role") not in allowed_roles:
        st.error("You don't have permission to access this page.")
        st.stop()
    return user
