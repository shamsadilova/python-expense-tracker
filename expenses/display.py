"""Printing helpers. No database access here so it stays easy to test."""

HEADERS = ["ID", "Date", "Description", "Amount", "Category", "Paid with"]


def format_table(rows, headers=HEADERS) -> str:
    if not rows:
        return "(nothing to show)"

    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(str(cell)))

    def line(cells):
        return "  ".join(str(cell).ljust(widths[index]) for index, cell in enumerate(cells)).rstrip()

    separator = "  ".join("-" * width for width in widths)
    return "\n".join([line(headers), separator, *(line(row) for row in rows)])


def format_money(value) -> str:
    return f"{value:8.2f} EUR"


def bar(value, maximum, width=20) -> str:
    """Tiny text bar for the report. Empty string when there is nothing to show."""
    if not maximum or value <= 0:
        return ""
    filled = max(1, round(value / maximum * width))
    return "#" * filled


def format_report(report) -> str:
    lines = [
        f"Expenses for {report['month']}",
        f"Total: {report['total']:.2f} EUR",
        "",
    ]

    spending = [row for row in report["categories"] if row["total"] > 0]
    if not spending:
        lines.append("No expenses recorded for this month.")
        return "\n".join(lines)

    biggest_total = max(row["total"] for row in spending)
    lines.append("By category")
    for row in spending:
        flag = "  OVER BUDGET" if row["over_budget"] else ""
        budget = f" of {row['budget']:.0f}" if row["budget"] else ""
        lines.append(
            f"  {row['name']:<14}{format_money(row['total'])}{budget:>10}"
            f"  {row['share']:>5.1f}%  {bar(row['total'], biggest_total)}{flag}"
        )

    if report["biggest"]:
        lines += ["", "Biggest single expenses"]
        for expense in report["biggest"]:
            lines.append(
                f"  {expense.spent_on}  {expense.description:<28}"
                f"{format_money(expense.amount)}  ({expense.category_name})"
            )

    if report["by_payment_method"]:
        lines += ["", "By payment method"]
        for row in report["by_payment_method"]:
            lines.append(f"  {row['payment_method']:<10}{format_money(row['total'])}"
                         f"  {row['entries']} entries")

    return "\n".join(lines)
