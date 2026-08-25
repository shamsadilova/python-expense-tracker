"""Connection helper.

Kept tiny on purpose: the rest of the package receives a connection, which is
what makes the tests able to run against an in-memory database.
"""

import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "expenses.db"
SCHEMA_FILE = Path(__file__).parent / "schema.sql"

DEFAULT_CATEGORIES = [
    ("Groceries", 350.0),
    ("Rent", None),
    ("Transport", 60.0),
    ("Eating out", 120.0),
    ("Utilities", 90.0),
    ("Other", None),
]


def connect(db_path=DEFAULT_DB_PATH) -> sqlite3.Connection:
    if db_path != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_tables(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_FILE.read_text())
    conn.commit()


def insert_default_categories(conn: sqlite3.Connection) -> None:
    conn.executemany(
        "INSERT OR IGNORE INTO categories (name, monthly_budget) VALUES (?, ?)",
        DEFAULT_CATEGORIES,
    )
    conn.commit()


def setup(db_path=DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = connect(db_path)
    create_tables(conn)
    insert_default_categories(conn)
    return conn
