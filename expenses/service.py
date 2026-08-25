"""What the CLI actually calls.

Validation happens here (through `validation.py`) so that adding a second
front-end later would not duplicate the rules.
"""

import csv
from pathlib import Path

from . import repository, validation
from .errors import (DuplicateCategoryError, NotFoundError, ValidationError)


class ExpenseService:
    def __init__(self, conn):
        self.conn = conn

    # --- categories --------------------------------------------------------

    def add_category(self, name, monthly_budget=None):
        name = validation.parse_description(name)
        if repository.get_category_by_name(self.conn, name) is not None:
            raise DuplicateCategoryError(f"Category '{name}' already exists.")

        budget = validation.parse_amount(monthly_budget) if monthly_budget else None
        return repository.add_category(self.conn, name, budget)

    def categories(self):
        return repository.list_categories(self.conn)

    def resolve_category(self, name):
        """Categories are typed by name on the command line, not by id."""
        category = repository.get_category_by_name(self.conn, str(name).strip())
        if category is None:
            known = ", ".join(c.name for c in self.categories())
            raise NotFoundError(f"Unknown category '{name}'. Known: {known}.")
        return category

    def set_budget(self, name, monthly_budget):
        category = self.resolve_category(name)
        budget = validation.parse_amount(monthly_budget)
        repository.set_budget(self.conn, category.id, budget)
        return budget

    # --- expenses ----------------------------------------------------------

    def add_expense(self, description, amount, category, spent_on=None, payment_method=None):
        data = {
            "description": validation.parse_description(description),
            "amount": validation.parse_amount(amount),
            "spent_on": validation.parse_date(spent_on),
            "payment_method": validation.parse_payment_method(payment_method),
        }
        category_row = self.resolve_category(category)

        expense_id = repository.add_expense(
            self.conn,
            data["spent_on"],
            data["description"],
            data["amount"],
            category_row.id,
            data["payment_method"],
        )
        return repository.get_expense(self.conn, expense_id)

    def get_expense(self, expense_id):
        expense = repository.get_expense(self.conn, self._as_id(expense_id))
        if expense is None:
            raise NotFoundError(f"No expense with id {expense_id}.")
        return expense

    def list_expenses(self, month=None, category=None, search=None, limit=None):
        category_id = self.resolve_category(category).id if category else None
        return repository.list_expenses(
            self.conn,
            month=validation.parse_month(month) if month else None,
            category_id=category_id,
            search=search,
            limit=limit,
        )

    def edit_expense(self, expense_id, description=None, amount=None,
                     category=None, spent_on=None, payment_method=None):
        expense = self.get_expense(expense_id)

        changes = {}
        if description is not None:
            changes["description"] = validation.parse_description(description)
        if amount is not None:
            changes["amount"] = validation.parse_amount(amount)
        if spent_on is not None:
            changes["spent_on"] = validation.parse_date(spent_on).isoformat()
        if payment_method is not None:
            changes["payment_method"] = validation.parse_payment_method(payment_method)
        if category is not None:
            changes["category_id"] = self.resolve_category(category).id

        if not changes:
            raise ValidationError("Nothing to change - pass at least one field.")

        repository.update_expense(self.conn, expense.id, changes)
        return self.get_expense(expense.id)

    def delete_expense(self, expense_id):
        deleted = repository.delete_expense(self.conn, self._as_id(expense_id))
        if not deleted:
            raise NotFoundError(f"No expense with id {expense_id}.")

    # --- reports -----------------------------------------------------------

    def monthly_report(self, month=None):
        month = validation.parse_month(month)
        rows = repository.totals_by_category(self.conn, month)
        total = repository.month_total(self.conn, month)

        categories = []
        for row in rows:
            budget = row["monthly_budget"]
            categories.append(
                {
                    "name": row["name"],
                    "entries": row["entries"],
                    "total": row["total"],
                    "budget": budget,
                    "over_budget": bool(budget) and row["total"] > budget,
                    "share": round(row["total"] / total * 100, 1) if total else 0.0,
                }
            )

        return {
            "month": month,
            "total": total,
            "categories": categories,
            "biggest": repository.biggest_expenses(self.conn, month),
            "by_payment_method": [dict(row) for row in
                                  repository.spending_by_payment_method(self.conn, month)],
        }

    def history(self, limit=6):
        return [dict(row) for row in repository.monthly_history(self.conn, limit)]

    def over_budget(self, month=None):
        report = self.monthly_report(month)
        return [row for row in report["categories"] if row["over_budget"]]

    # --- export ------------------------------------------------------------

    def export_csv(self, target_path, month=None):
        expenses = self.list_expenses(month=month)
        path = Path(target_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["id", "date", "description", "amount", "category", "payment_method"])
            for expense in expenses:
                writer.writerow(expense.as_row())

        return len(expenses)

    @staticmethod
    def _as_id(value):
        try:
            return int(value)
        except (TypeError, ValueError):
            raise ValidationError(f"'{value}' is not a valid id.")
