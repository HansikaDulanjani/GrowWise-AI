"""One-time import of the existing GrowWise SQLite data into Supabase Postgres.

Run from the project root after applying database/schema_postgres.sql in Supabase:
    python scripts/migrate_sqlite_to_supabase.py
Set DATABASE_URL in .env first. The script never prints credentials or password hashes.
"""
import os
import sqlite3
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from psycopg2 import sql

ROOT = Path(__file__).resolve().parents[1]
SQLITE_PATH = ROOT / "database" / "growwise.db"
TABLES = [
    "departments", "job_roles", "users", "skills", "employee_skills",
    "role_required_skills", "courses", "enrollments", "learning_programs",
    "program_courses", "assessments", "assessment_results",
]
PRIMARY_KEYS = {
    "departments": "department_id", "job_roles": "role_id", "users": "user_id",
    "skills": "skill_id", "employee_skills": "employee_skill_id",
    "role_required_skills": "id", "courses": "course_id",
    "enrollments": "enrollment_id", "learning_programs": "program_id",
    "program_courses": "id", "assessments": "assessment_id",
    "assessment_results": "result_id",
}


def main():
    load_dotenv(ROOT / ".env")
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise SystemExit("DATABASE_URL is missing from the project .env file.")
    if not SQLITE_PATH.exists():
        raise SystemExit(f"SQLite source database not found: {SQLITE_PATH}")

    source = sqlite3.connect(SQLITE_PATH)
    source.row_factory = sqlite3.Row
    target = psycopg2.connect(database_url, sslmode="require", connect_timeout=20)
    try:
        with target:
            with target.cursor() as cursor:
                for table in TABLES:
                    rows = source.execute(f'SELECT * FROM "{table}"').fetchall()
                    if not rows:
                        print(f"{table}: 0 rows")
                        continue
                    columns = list(rows[0].keys())
                    statement = sql.SQL("INSERT INTO {} ({}) VALUES ({}) ON CONFLICT DO NOTHING").format(
                        sql.Identifier(table),
                        sql.SQL(", ").join(map(sql.Identifier, columns)),
                        sql.SQL(", ").join(sql.Placeholder() for _ in columns),
                    )
                    cursor.executemany(statement, [tuple(row[column] for column in columns) for row in rows])
                    print(f"{table}: {len(rows)} source rows processed")

                for table, primary_key in PRIMARY_KEYS.items():
                    cursor.execute(
                        "SELECT setval(pg_get_serial_sequence(%s, %s), "
                        "GREATEST(COALESCE((SELECT MAX(" + primary_key + ") FROM " + table + "), 1), 1), "
                        "EXISTS (SELECT 1 FROM " + table + "))",
                        (table, primary_key),
                    )
        print("Migration completed. Verify the row counts in Supabase before deploying.")
    finally:
        source.close()
        target.close()


if __name__ == "__main__":
    main()
