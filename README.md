# Expense Tracker (Python + SQLite)

A command line tool to record what I spend and get a monthly report out of it.
I built it to get comfortable with SQL: the totals, the per-category breakdown and
the budget warnings are all done with `GROUP BY`, `JOIN` and aggregate functions,
not with Python loops over every row.

```text
$ python main.py report --month 2024-03
Expenses for 2024-03
Total: 1172.80 EUR

By category
  Rent            700.00 EUR             59.7%  ####################
  Groceries       454.30 EUR    of 350   38.7%  #############  OVER BUDGET
  Eating out       18.50 EUR    of 120    1.6%  #

Biggest single expenses
  2024-03-01  Rent March                    700.00 EUR  (Rent)
  2024-03-25  Big grocery run               400.00 EUR  (Groceries)
```

## Features

- Add, list, edit and delete expenses; each one has a date, description, amount,
  category and payment method
- Categories with an optional monthly budget, and an `OVER BUDGET` flag in the
  report when spending goes past it
- Monthly report: total, per-category totals with percentage share and a text
  bar, the five biggest expenses, and a split by payment method
- `history` command with the totals of the last months
- Filters: by month, by category, by text in the description, with a `--limit`
- Export to CSV (opens straight in a spreadsheet)
- Flexible input: `12,50` and `12.50` both work, dates accept `2024-03-02`,
  `02/03/2024`, `today` or `yesterday`
- Mistakes are reported as one readable line, and the exit code is `1` so the
  command can be used in a shell script
- 50 pytest tests, run against an in-memory database

## Technologies

Python 3.10+ · SQLite (`sqlite3`) · SQL · `argparse` · `csv` · `dataclasses` ·
pytest

No third-party dependency for the tool itself - only pytest to run the tests.

## Installation

```bash
git clone https://github.com/<your-username>/python-expense-tracker.git
cd python-expense-tracker

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt  # only pytest
```

There is nothing else to set up. The database file and the default categories
(Groceries, Rent, Transport, Eating out, Utilities, Other) are created the first
time you run any command, at `data/expenses.db`. Use `--db /some/other.db` to
keep a separate one, which is what the tests do.

## Usage

```bash
# record an expense (description, amount, category)
python main.py add "Supermarket" 54,30 Groceries
python main.py add "Rent March" 700 Rent --date 2024-03-01 --paid-with transfer
python main.py add "Pizza" 18.50 "Eating out" --date yesterday --paid-with cash

# look at what is there
python main.py list                                # everything, newest first
python main.py list --month 2024-03 --limit 10
python main.py list --category Groceries --search Supermarket

# fix a mistake / remove an entry
python main.py edit 4 --amount 61.10 --category Groceries
python main.py delete 4

# reports
python main.py report                    # current month
python main.py report --month 2024-02
python main.py history

# categories and budgets
python main.py categories
python main.py categories --add Sports --budget 45

# export
python main.py export exports/march.csv --month 2024-03
```

Every command prints a single readable line or a table:

```text
$ python main.py add "Coffee" 2,40 "Eating out"
Added #12: Coffee 2.40 EUR (Eating out, 2024-03-15)

$ python main.py add "Coffee" free "Eating out"
Error: 'free' is not a valid amount.        # exit code 1

$ python main.py add "Ticket" 10 Concerts
Error: Unknown category 'Concerts'. Known: Eating out, Groceries, Other, Rent, Transport, Utilities.
```

## Project structure

```text
python-expense-tracker/
├── expenses/
│   ├── cli.py           # argparse subcommands, the only place that prints
│   ├── service.py       # ExpenseService: rules, calls validation + repository
│   ├── repository.py    # every SQL statement, including the report queries
│   ├── database.py      # connect(), create_tables(), default categories
│   ├── schema.sql       # tables, foreign key, CHECK constraints, indexes
│   ├── validation.py    # strings from argv -> float / date / enum
│   ├── models.py        # Expense and Category dataclasses
│   ├── display.py       # table + report formatting (no db access)
│   └── errors.py        # ValidationError, NotFoundError, ...
├── tests/
│   ├── conftest.py      # in-memory db + a fixed set of expenses
│   ├── test_validation.py
│   ├── test_service.py
│   ├── test_reports.py
│   └── test_cli.py
├── data/                # the database lives here (git-ignored)
├── main.py
├── requirements.txt
└── pytest.ini
```

`display.py` is separate from `cli.py` because formatting is easy to test and
printing is not.

## Database

```text
categories(id PK,
           name UNIQUE COLLATE NOCASE,
           monthly_budget CHECK (monthly_budget IS NULL OR > 0))

expenses(id PK,
         spent_on TEXT (ISO 'YYYY-MM-DD'),
         description TEXT,
         amount REAL CHECK (amount > 0),
         category_id FK -> categories(id) ON DELETE RESTRICT,
         payment_method CHECK IN ('card','cash','transfer'),
         created_at)
```

One category has many expenses. `ON DELETE RESTRICT` is deliberate: I do not want
a category to disappear while expenses still point at it. `COLLATE NOCASE` on the
name means typing `groceries` finds `Groceries`.

Dates are stored as ISO text, which sorts correctly as a string and works with
`strftime('%Y-%m', spent_on)` for the monthly grouping.

The report query that took me longest:

```sql
SELECT c.name, c.monthly_budget,
       COUNT(e.id) AS entries,
       ROUND(COALESCE(SUM(e.amount), 0), 2) AS total
FROM categories c
LEFT JOIN expenses e
       ON e.category_id = c.id
      AND strftime('%Y-%m', e.spent_on) = ?
GROUP BY c.id
ORDER BY total DESC, c.name;
```

The month condition has to be in the `ON` clause, not in `WHERE`. With `WHERE`
the `LEFT JOIN` collapses into an inner join and categories with no spending that
month vanish from the report - which is exactly the row I wanted to see.

## Testing

```bash
pytest              # 50 tests
pytest -v tests/test_reports.py
```

Tests use `sqlite3` in-memory databases, so they are fast and leave nothing
behind. Covered:

- validation: `12,50`, `15 EUR`, `today`/`yesterday`, `01/03/2024`; rejects `0`,
  negative amounts, future dates, unknown payment methods
- happy path: add an expense, read it back with the joined category name
- case-insensitive category lookup (`groceries` -> `Groceries`)
- failure: invalid amount leaves the database empty; unknown category error
  message lists the valid ones; deleting the same id twice raises
- partial edit: `edit 4 --amount 725` keeps the description and category
- reports: totals, ordering by amount, percentage shares summing to 100,
  over-budget detection after adding one big expense
- edge cases: a month with no data (total 0, no crash on the percentage
  division), `format_table([])`, `bar(10, 0)`
- CLI: exit code `0`/`1`, errors going to stderr, CSV file contents

## What I learned

- The `LEFT JOIN` + `ON` versus `WHERE` difference described above. I only found
  it because a category I expected in the report was missing.
- `COALESCE(SUM(...), 0)` - `SUM` over no rows is `NULL`, not `0`, and that
  `None` propagated all the way into the report formatting as a crash.
- Turning on `PRAGMA foreign_keys = ON` per connection, otherwise SQLite happily
  ignores `ON DELETE RESTRICT`.
- Dividing by the monthly total to get percentages blows up on an empty month, so
  now the share is `0.0` when the total is zero. That is now a test.
- Keeping parsing in one module meant I could accept `12,50` everywhere without
  touching the SQL or the CLI.
- `:memory:` databases make tests genuinely fast; I started with temp files and
  the suite was noticeably slower.

## Possible improvements

- Recurring expenses (rent every month) instead of typing them again
- `--from`/`--to` date range filters next to `--month`
- CSV import, so old spreadsheets can be brought in
- A comparison report: this month against the previous one
- Multi-currency support; right now everything is assumed to be EUR
- A small web frontend on top of the same service layer
