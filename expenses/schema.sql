CREATE TABLE IF NOT EXISTS categories (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    monthly_budget REAL   CHECK (monthly_budget IS NULL OR monthly_budget > 0)
);

CREATE TABLE IF NOT EXISTS expenses (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    spent_on    TEXT    NOT NULL,                      -- ISO date, YYYY-MM-DD
    description TEXT    NOT NULL,
    amount      REAL    NOT NULL CHECK (amount > 0),
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    payment_method TEXT NOT NULL DEFAULT 'card'
                        CHECK (payment_method IN ('card', 'cash', 'transfer')),
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_expenses_date     ON expenses(spent_on);
CREATE INDEX IF NOT EXISTS idx_expenses_category ON expenses(category_id);
