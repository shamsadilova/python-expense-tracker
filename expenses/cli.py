"""Command line interface.

argparse subcommands. Every command goes through ExpenseService, and the only
place that catches ExpenseError is `main`, so error messages are consistent.
"""

import argparse
import sys

from . import database, display
from .errors import ExpenseError
from .service import ExpenseService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="expenses",
        description="Track personal expenses in a local SQLite database.",
    )
    parser.add_argument("--db", default=str(database.DEFAULT_DB_PATH),
                        help="path to the database file")
    subcommands = parser.add_subparsers(dest="command", required=True)

    add = subcommands.add_parser("add", help="record an expense")
    add.add_argument("description")
    add.add_argument("amount")
    add.add_argument("category")
    add.add_argument("--date", dest="spent_on", help="YYYY-MM-DD, today, yesterday")
    add.add_argument("--paid-with", dest="payment_method", choices=("card", "cash", "transfer"))

    listing = subcommands.add_parser("list", help="show expenses")
    listing.add_argument("--month", help="YYYY-MM (default: all months)")
    listing.add_argument("--category")
    listing.add_argument("--search", help="text in the description")
    listing.add_argument("--limit", type=int)

    edit = subcommands.add_parser("edit", help="change one expense")
    edit.add_argument("expense_id")
    edit.add_argument("--description")
    edit.add_argument("--amount")
    edit.add_argument("--category")
    edit.add_argument("--date", dest="spent_on")
    edit.add_argument("--paid-with", dest="payment_method")

    delete = subcommands.add_parser("delete", help="remove one expense")
    delete.add_argument("expense_id")

    report = subcommands.add_parser("report", help="monthly summary")
    report.add_argument("--month", help="YYYY-MM (default: current month)")

    subcommands.add_parser("history", help="totals per month")

    categories = subcommands.add_parser("categories", help="list categories and budgets")
    categories.add_argument("--add", metavar="NAME")
    categories.add_argument("--budget", metavar="AMOUNT")

    export = subcommands.add_parser("export", help="write expenses to a CSV file")
    export.add_argument("path")
    export.add_argument("--month")

    return parser


def run(args, service) -> str:
    if args.command == "add":
        expense = service.add_expense(
            args.description, args.amount, args.category,
            spent_on=args.spent_on, payment_method=args.payment_method,
        )
        return (f"Added #{expense.id}: {expense.description} "
                f"{expense.amount:.2f} EUR ({expense.category_name}, {expense.spent_on})")

    if args.command == "list":
        expenses = service.list_expenses(
            month=args.month, category=args.category, search=args.search, limit=args.limit
        )
        table = display.format_table([expense.as_row() for expense in expenses])
        total = sum(expense.amount for expense in expenses)
        return f"{table}\n\n{len(expenses)} expense(s), {total:.2f} EUR"

    if args.command == "edit":
        expense = service.edit_expense(
            args.expense_id, description=args.description, amount=args.amount,
            category=args.category, spent_on=args.spent_on,
            payment_method=args.payment_method,
        )
        return f"Updated #{expense.id}: {expense.description} {expense.amount:.2f} EUR"

    if args.command == "delete":
        service.delete_expense(args.expense_id)
        return f"Deleted expense #{args.expense_id}"

    if args.command == "report":
        return display.format_report(service.monthly_report(args.month))

    if args.command == "history":
        rows = [[row["month"], row["entries"], f"{row['total']:.2f}"] for row in service.history()]
        return display.format_table(rows, headers=["Month", "Entries", "Total"])

    if args.command == "categories":
        if args.add:
            service.add_category(args.add, args.budget)
            return f"Added category '{args.add}'."
        if args.budget and not args.add:
            raise ExpenseError("Use --budget together with --add, or `categories --add NAME`.")
        rows = [
            [category.name,
             f"{category.monthly_budget:.2f}" if category.monthly_budget else "-"]
            for category in service.categories()
        ]
        return display.format_table(rows, headers=["Category", "Monthly budget"])

    if args.command == "export":
        written = service.export_csv(args.path, month=args.month)
        return f"Wrote {written} expense(s) to {args.path}"

    raise ExpenseError(f"Unknown command {args.command}")


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    conn = database.setup(args.db)
    try:
        print(run(args, ExpenseService(conn)))
        return 0
    except ExpenseError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
