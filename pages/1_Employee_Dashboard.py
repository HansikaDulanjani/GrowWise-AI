
import streamlit as st
from pathlib import Path

from modules.authentication import require_auth
from modules.employee_dashboard import render_employee_dashboard


# PAGE CONFIGURATION

st.set_page_config(
    page_title="My Learning Dashboard | GrowWise AI",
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


# DASHBOARD MARKER

st.html("""
<div class="home-page-marker"></div>
""")


# DISPLAY EMPLOYEE DASHBOARD

render_employee_dashboard(user)
