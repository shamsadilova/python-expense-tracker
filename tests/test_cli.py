"""The CLI is thin, but these tests catch argument wiring mistakes."""

import pytest

from expenses import cli
from expenses.display import bar, format_table


@pytest.fixture
def db_file(tmp_path):
    return str(tmp_path / "test.db")


def test_add_and_list_through_the_cli(db_file, capsys):
    assert cli.main(["--db", db_file, "add", "Coffee", "2.40", "Eating out"]) == 0
    assert cli.main(["--db", db_file, "list"]) == 0

    output = capsys.readouterr().out
    assert "Added #1: Coffee 2.40 EUR" in output
    assert "Eating out" in output
    assert "1 expense(s), 2.40 EUR" in output


def test_bad_amount_exits_with_1_and_writes_to_stderr(db_file, capsys):
    exit_code = cli.main(["--db", db_file, "add", "Coffee", "two euros", "Eating out"])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert "Error:" in captured.err
    assert captured.out == ""


def test_unknown_category_exits_with_1(db_file):
    assert cli.main(["--db", db_file, "add", "Ticket", "10", "Concerts"]) == 1


def test_export_writes_a_csv(db_file, tmp_path, capsys):
    cli.main(["--db", db_file, "add", "Bread", "1.50", "Groceries", "--date", "2024-03-01"])
    target = tmp_path / "out" / "march.csv"

    assert cli.main(["--db", db_file, "export", str(target), "--month", "2024-03"]) == 0

    lines = target.read_text(encoding="utf-8").strip().splitlines()
    assert lines[0] == "id,date,description,amount,category,payment_method"
    assert lines[1].startswith("1,2024-03-01,Bread,1.50,Groceries,card")
    assert "Wrote 1 expense(s)" in capsys.readouterr().out


def test_report_command_runs_on_an_empty_database(db_file, capsys):
    assert cli.main(["--db", db_file, "report", "--month", "2024-01"]) == 0
    assert "No expenses recorded" in capsys.readouterr().out


def test_categories_command_shows_budgets(db_file, capsys):
    cli.main(["--db", db_file, "categories"])
    output = capsys.readouterr().out

    assert "Groceries" in output
    assert "350.00" in output
    assert "-" in output  # Rent has no budget


def test_format_table_pads_columns():
    table = format_table([["1", "short"], ["2", "a much longer value"]], headers=["ID", "Text"])
    lines = table.splitlines()

    assert lines[0].startswith("ID  Text")
    assert len(lines) == 4


def test_format_table_with_no_rows():
    assert format_table([]) == "(nothing to show)"


def test_bar_scales_and_handles_zero():
    assert bar(50, 100, width=10) == "#" * 5
    assert bar(0, 100) == ""
    assert bar(10, 0) == ""
