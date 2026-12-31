
"""PostgreSQL connection layer for Supabase-hosted GrowWise AI."""

import os
from dotenv import load_dotenv
import streamlit as st
import psycopg2
from psycopg2.extras import DictCursor

# Load local .env settings. Streamlit Cloud can use st.secrets.
load_dotenv(override=True)


def _database_url():
    value = os.getenv("DATABASE_URL", "").strip()

    if not value:
        try:
            value = str(st.secrets.get("DATABASE_URL", "")).strip()
        except Exception:
            value = ""

    if not value:
        raise RuntimeError(
            "DATABASE_URL is not configured. Add your Supabase PostgreSQL "
            "connection string to Streamlit Cloud Secrets or your local .env file."
        )

    return value


class Connection:
    """Compatibility wrapper preserving the project's execute/fetch API."""

    def __init__(self, raw):
        self.raw = raw

    def execute(self, query, params=None):
        cursor = self.raw.cursor()
        cursor.execute(query.replace("?", "%s"), params or ())
        return cursor

    def commit(self):
        self.raw.commit()

    def rollback(self):
        self.raw.rollback()

    def close(self):
        self.raw.close()


def get_connection():
    """Open a TLS PostgreSQL connection using the Supabase connection string."""

    url = _database_url()

    if "sslmode=" not in url:
        separator = "&" if "?" in url else "?"
        url = f"{url}{separator}sslmode=require"

    raw = psycopg2.connect(
        url,
        cursor_factory=DictCursor,
        connect_timeout=15
    )

    return Connection(raw)


def initialize_database():
    """Validate connectivity; schema is installed separately in Supabase."""

    connection = get_connection()

    try:
        connection.execute("SELECT 1").fetchone()
    finally:
        connection.close()
