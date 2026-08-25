"""All the SQL.

Every query is parameterised. The month filters use `strftime` so they work on
the ISO date strings sqlite stores.
"""

import sqlite3

from .models import Category, Expense

EXPENSE_SELECT = """
    SELECT e.*, c.name AS category_name
    FROM expenses e
    JOIN categories c ON c.id = e.category_id
"""


# --- categories ------------------------------------------------------------

def add_category(conn, name: str, monthly_budget=None) -> int:
    cursor = conn.execute(
        "INSERT INTO categories (name, monthly_budget) VALUES (?, ?)",
        (name, monthly_budget),
    )
    conn.commit()
    return cursor.lastrowid


def get_category_by_name(conn, name: str):
    row = conn.execute(
        "SELECT * FROM categories WHERE name = ? COLLATE NOCASE", (name,)
    ).fetchone()
    return Category.from_row(row) if row else None


def get_category(conn, category_id: int):
    row = conn.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
    return Category.from_row(row) if row else None


def list_categories(conn) -> list[Category]:
    rows = conn.execute("SELECT * FROM categories ORDER BY name").fetchall()
    return [Category.from_row(row) for row in rows]


def set_budget(conn, category_id: int, monthly_budget) -> None:
    conn.execute(
        "UPDATE categories SET monthly_budget = ? WHERE id = ?",
        (monthly_budget, category_id),
    )
    conn.commit()


# --- expenses --------------------------------------------------------------

def add_expense(conn, spent_on, description, amount, category_id, payment_method) -> int:
    cursor = conn.execute(
        """
        INSERT INTO expenses (spent_on, description, amount, category_id, payment_method)
        VALUES (?, ?, ?, ?, ?)
        """,
        (spent_on.isoformat(), description, amount, category_id, payment_method),
    )
    conn.commit()
    return cursor.lastrowid


def get_expense(conn, expense_id: int):
    row = conn.execute(EXPENSE_SELECT + " WHERE e.id = ?", (expense_id,)).fetchone()
    return Expense.from_row(row) if row else None


def list_expenses(conn, month=None, category_id=None, search=None, limit=None) -> list[Expense]:
    clauses, params = [], []
    if month:
        clauses.append("strftime('%Y-%m', e.spent_on) = ?")
        params.append(month)
    if category_id:
        clauses.append("e.category_id = ?")
        params.append(category_id)
    if search:
        clauses.append("e.description LIKE ?")
        params.append(f"%{search}%")

    sql = EXPENSE_SELECT
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY e.spent_on DESC, e.id DESC"
    if limit:
        sql += " LIMIT ?"
        params.append(limit)

    return [Expense.from_row(row) for row in conn.execute(sql, params).fetchall()]


def update_expense(conn, expense_id: int, changes: dict) -> int:
    """Partial update - only the keys present in `changes` are written."""
    assignments = ", ".join(f"{column} = :{column}" for column in changes)
    cursor = conn.execute(
        f"UPDATE expenses SET {assignments} WHERE id = :expense_id",
        {**changes, "expense_id": expense_id},
    )
    conn.commit()
    return cursor.rowcount


def delete_expense(conn, expense_id: int) -> int:
    cursor = conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    return cursor.rowcount


def count_expenses_in_category(conn, category_id: int) -> int:
    return conn.execute(
        "SELECT COUNT(*) AS n FROM expenses WHERE category_id = ?", (category_id,)
    ).fetchone()["n"]


# --- reporting queries -----------------------------------------------------

def month_total(conn, month: str) -> float:
    row = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM expenses WHERE strftime('%Y-%m', spent_on) = ?",
        (month,),
    ).fetchone()
    return round(row["total"], 2)


def totals_by_category(conn, month: str) -> list[sqlite3.Row]:
    """LEFT JOIN from categories so a category with no spending still shows up
    with 0 - that is what makes the budget report useful."""
    return conn.execute(
        """
        SELECT c.id,
               c.name,
               c.monthly_budget,
               COUNT(e.id)                    AS entries,
               ROUND(COALESCE(SUM(e.amount), 0), 2) AS total
        FROM categories c
        LEFT JOIN expenses e
               ON e.category_id = c.id
              AND strftime('%Y-%m', e.spent_on) = ?
        GROUP BY c.id
        ORDER BY total DESC, c.name
        """,
        (month,),
    ).fetchall()


def monthly_history(conn, limit=6) -> list[sqlite3.Row]:
    return conn.execute(
        """
        SELECT strftime('%Y-%m', spent_on) AS month,
               COUNT(*)                    AS entries,
               ROUND(SUM(amount), 2)       AS total
        FROM expenses
        GROUP BY month
        ORDER BY month DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()


def biggest_expenses(conn, month: str, limit=5) -> list[Expense]:
    rows = conn.execute(
        EXPENSE_SELECT
        + """
        WHERE strftime('%Y-%m', e.spent_on) = ?
        ORDER BY e.amount DESC
        LIMIT ?
        """,
        (month, limit),
    ).fetchall()
    return [Expense.from_row(row) for row in rows]


def spending_by_payment_method(conn, month: str) -> list[sqlite3.Row]:
    return conn.execute(
        """
        SELECT payment_method,
               COUNT(*)              AS entries,
               ROUND(SUM(amount), 2) AS total
        FROM expenses
        WHERE strftime('%Y-%m', spent_on) = ?
        GROUP BY payment_method
        ORDER BY total DESC
        """,
        (month,),
    ).fetchall()
