
import streamlit as st
from pathlib import Path
from html import escape

from modules.authentication import (
    authenticate_user,
    login_user,
    logout_user,
    register_user,
    get_registration_options
)

# PAGE CONFIGURATION

st.set_page_config(
    page_title="GrowWise AI | Learning & Development",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = Path(__file__).resolve().parent

# LOAD CUSTOM CSS

css_path = BASE_DIR / "assets" / "styles.css"

with open(css_path, "r", encoding="utf-8") as file:
    st.html(f"<style>{file.read()}</style>")

# SESSION INITIALIZATION

if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False

# LOGIN AND EMPLOYEE REGISTRATION PAGES

def show_auth_branding():
    st.html("""
    <div class="login-brand">
        <div class="brand-symbol">GW</div>
        <div class="brand-name">GrowWise AI</div>
        <div class="brand-tagline">Grow Smarter. Develop Further.</div>
    </div>
    """)

def show_login_page():
    st.html('<div class="login-page-marker"></div><div class="login-spacer"></div>')
    _, center, _ = st.columns([1, 1.15, 1], gap="small")
    with center:
        with st.container(border=True, key="login_card"):
            show_auth_branding()
            st.html('<div class="login-heading">Welcome back!</div><div class="login-description">Sign in to continue your learning journey.</div>')
            with st.form("login_form"):
                email = st.text_input("Email address", placeholder="Enter your email")
                password = st.text_input("Password", placeholder="Enter your password", type="password")
                submitted = st.form_submit_button("Sign In →", use_container_width=True)
                if submitted:
                    if not email.strip() or not password:
                        st.warning("Please enter your email and password.")
                    else:
                        user = authenticate_user(email.strip(), password)
                        if user:
                            login_user(user)
                            st.rerun()
                        else:
                            st.error("Invalid email or password. Please try again.")
            st.html('<div class="login-security">🔒 Secure access to your learning workspace.</div><div class="login-powered">Powered by <strong>GrowWise AI</strong></div>')
            st.markdown("<div class='auth-switch-label'>New to GrowWise AI?</div>", unsafe_allow_html=True)
            if st.button("Create an employee account", use_container_width=True, key="open_signup"):
                st.session_state["auth_view"] = "register"
                st.rerun()
    st.html('<div class="login-footer">© 2026 GrowWise AI <span>•</span> Intelligent Learning & Development</div>')

def show_registration_page():
    st.html('<div class="login-page-marker"></div><div class="login-spacer"></div>')
    _, center, _ = st.columns([1, 1.15, 1], gap="small")
    with center:
        with st.container(border=True, key="login_card"):
            show_auth_branding()
            st.html('<div class="login-heading">Create your account</div><div class="login-description">Register as an employee to start your learning journey.</div>')
            departments, roles = get_registration_options()
            department_options = {row[1]: row[0] for row in departments}
            full_name = st.text_input("Full name", placeholder="Enter your full name", key="signup_full_name")
            email = st.text_input("Work email address", placeholder="Enter your email", key="signup_email")
            department_name = st.selectbox("Department", list(department_options.keys()), index=None, placeholder="Select your department", key="signup_department")
            role_options = [(row[1], row[0]) for row in roles if department_name and row[2] == department_options[department_name]]
            role_names = [item[0] for item in role_options]
            selected_role = st.selectbox("Job role", role_names, index=None, placeholder="Select your job role", disabled=not bool(role_names), key="signup_role")
            password = st.text_input("Create password", placeholder="At least 8 characters", type="password", key="signup_password")
            confirm_password = st.text_input("Confirm password", placeholder="Re-enter your password", type="password", key="signup_confirm_password")
            if st.button("Create Account →", use_container_width=True, key="submit_signup"):
                if not all([full_name.strip(), email.strip(), department_name, selected_role, password, confirm_password]):
                    st.warning("Please complete all fields.")
                elif password != confirm_password:
                    st.error("The passwords do not match.")
                else:
                    try:
                        new_user = register_user(full_name, email, password, department_options[department_name], dict(role_options)[selected_role])
                        login_user(new_user)
                        st.success("Your employee account has been created. Welcome to GrowWise AI!")
                        st.rerun()
                    except ValueError as error:
                        st.error(str(error))
            st.html('<div class="login-security">🔒 Your password is securely encrypted.</div>')
            st.markdown("<div class='auth-switch-label'>Already have an account?</div>", unsafe_allow_html=True)
            if st.button("Back to Sign In", use_container_width=True, key="back_to_login"):
                st.session_state["auth_view"] = "login"
                st.rerun()
    st.html('<div class="login-footer">© 2026 GrowWise AI <span>•</span> Intelligent Learning & Development</div>')

# AUTHENTICATED HOME PAGE

def show_home_page():

    user = st.session_state["user"]

    full_name = escape(
        str(user.get("full_name") or "Employee")
    )

    user_role = escape(
        str(user.get("user_role") or "employee")
    )

    department = escape(
        str(user.get("department") or "Not assigned")
    )

    # DASHBOARD MARKER

    st.html("""
    <div class="home-page-marker"></div>
    """)

    if user_role.lower() == "hr":

        st.html("""
        <div class="hr-role-marker"></div>
        <style>
        /* Hide only Employee Dashboard from the HR/Admin sidebar navigation. */
        [data-testid="stSidebarNav"] a[href*="Employee_Dashboard"],
        [data-testid="stSidebarNav"] a[href*="Employee%20Dashboard"] {
            display: none !important;
        }
        [data-testid="stSidebarNav"] li:has(a[href*="Employee_Dashboard"]),
        [data-testid="stSidebarNav"] li:has(a[href*="Employee%20Dashboard"]) {
            display: none !important;
        }
        </style>
        """)

    # SIDEBAR BRANDING

    st.sidebar.html("""
    <div class="sidebar-brand">
        <span>GW</span>
        <strong>GrowWise AI</strong>
    </div>
    """)

    st.sidebar.markdown("---")

    # SIDEBAR ACCOUNT INFORMATION

    st.sidebar.markdown("### Your Account")

    st.sidebar.markdown(
        f"**{full_name}**"
    )

    st.sidebar.caption(
        user_role.upper()
    )

    st.sidebar.markdown("---")

    st.sidebar.caption(
        "Grow Smarter. Develop Further."
    )

    # SIGN OUT

    if st.sidebar.button(
        "Sign Out",
        use_container_width=True,
        key="sign_out_button"
    ):

        logout_user()
        st.rerun()

    # DASHBOARD HEADER

    st.html(f"""
    <div class="dashboard-welcome">

        <div class="welcome-label">
            YOUR PERSONAL LEARNING SPACE
        </div>

        <h1>
            Welcome, {full_name}!
        </h1>

        <p>
            Your personalized learning and development workspace.
        </p>

    </div>
    """)

    st.divider()

    # ACCOUNT INFORMATION

    col1, col2 = st.columns(
        2,
        gap="large"
    )

    with col1:

        st.html(f"""
        <div class="dashboard-info-card">

            <div class="info-icon">👤</div>

            <div class="info-label">
                ACCOUNT TYPE
            </div>

            <div class="info-value">
                {user_role.title()}
            </div>

            <div class="info-description">
                Your registered platform role
            </div>

        </div>
        """)

    with col2:

        st.html(f"""
        <div class="dashboard-info-card">

            <div class="info-icon">🏢</div>

            <div class="info-label">
                DEPARTMENT
            </div>

            <div class="info-value">
                {department}
            </div>

            <div class="info-description">
                Your assigned department
            </div>

        </div>
        """)

    st.divider()

    # ROLE-SPECIFIC WORKSPACE

    if user_role.lower() == "hr":

        st.html("""
        <div class="workspace-heading">

            <div class="workspace-label">
                HR MANAGEMENT
            </div>

            <h2>
                HR & Learning Development Workspace
            </h2>

            <p>
                Manage employee learning, monitor workforce
                skills and support organizational development.
            </p>

        </div>
        """)

    else:

        st.html("""
        <div class="workspace-heading">

            <div class="workspace-label">
                EMPLOYEE PORTAL
            </div>

            <h2>
                Your Learning Workspace
            </h2>

            <p>
                Explore your skills, identify development
                opportunities and continue your personalized
                learning journey.
            </p>

        </div>
        """)

    # ACCOUNT STATUS

    st.html("""
    <div class="account-status-card">

        <div class="status-icon">
            ✓
        </div>

        <div>

            <div class="status-title">
                Your account is active!
            </div>

            <div class="status-description">
                You have successfully signed in to GrowWise AI.
            </div>

        </div>

    </div>
    """)

    # FOOTER

    st.html("""
    <div class="dashboard-footer">
        © 2026 GrowWise AI · Intelligent Learning & Development
    </div>
    """)

# APPLICATION ROUTING

if st.session_state["authenticated"]:

    show_home_page()

else:

    if st.session_state.get("auth_view", "login") == "register":
        show_registration_page()
    else:
        show_login_page()
