import sqlite3
import bcrypt
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "database" / "growwise.db"

email = "emily@growwise.demo"
new_password = "123"

connection = sqlite3.connect(DB_PATH)

try:
    password_hash = bcrypt.hashpw(
        new_password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    cursor = connection.execute(
        """
        UPDATE users
        SET password_hash = ?
        WHERE LOWER(email) = LOWER(?)
        """,
        (password_hash, email)
    )

    connection.commit()

    if cursor.rowcount == 1:
        print("Emily's password updated successfully!")
    else:
        print("Emily's account was not found.")

finally:
    connection.close()