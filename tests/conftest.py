import os
import sys
from datetime import date

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from expenses import database  # noqa: E402
from expenses.service import ExpenseService  # noqa: E402


@pytest.fixture
def conn():
    connection = database.setup(":memory:")
    yield connection
    connection.close()


@pytest.fixture
def service(conn):
    return ExpenseService(conn)


@pytest.fixture
def filled(service):
    """A small, fixed set of expenses across two months."""
    rows = [
        ("Supermarket", "54.30", "Groceries", "2024-03-02", "card"),
        ("Bus pass", "40.00", "Transport", "2024-03-03", "card"),
        ("Pizza", "18.50", "Eating out", "2024-03-08", "cash"),
        ("Supermarket", "61.10", "Groceries", "2024-03-15", "card"),
        ("Electricity", "72.40", "Utilities", "2024-03-20", "transfer"),
        ("Rent March", "700.00", "Rent", "2024-03-01", "transfer"),
        ("Supermarket", "48.00", "Groceries", "2024-02-11", "card"),
        ("Rent February", "700.00", "Rent", "2024-02-01", "transfer"),
    ]
    for description, amount, category, spent_on, method in rows:
        service.add_expense(description, amount, category,
                            spent_on=spent_on, payment_method=method)
    return service


@pytest.fixture
def today():
    return date(2024, 3, 15)
