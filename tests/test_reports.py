def test_monthly_total(filled):
    report = filled.monthly_report("2024-03")
    assert report["total"] == 946.30
    assert report["month"] == "2024-03"


def test_categories_are_sorted_by_amount(filled):
    report = filled.monthly_report("2024-03")
    spending = [row for row in report["categories"] if row["total"] > 0]

    assert spending[0]["name"] == "Rent"
    assert [row["total"] for row in spending] == sorted(
        [row["total"] for row in spending], reverse=True
    )


def test_categories_without_spending_still_appear(filled):
    report = filled.monthly_report("2024-03")
    empty = [row for row in report["categories"] if row["total"] == 0]
    assert "Other" in {row["name"] for row in empty}


def test_shares_add_up_to_100(filled):
    report = filled.monthly_report("2024-03")
    total_share = sum(row["share"] for row in report["categories"])
    assert round(total_share) == 100


def test_over_budget_detection(filled):
    # Groceries budget is 350 by default, March spending is 115.40
    assert filled.over_budget("2024-03") == []

    filled.add_expense("Big grocery run", "400", "Groceries", spent_on="2024-03-25")
    over = filled.over_budget("2024-03")

    assert [row["name"] for row in over] == ["Groceries"]
    assert over[0]["total"] == 515.40


def test_biggest_expenses_are_capped_and_ordered(filled):
    biggest = filled.monthly_report("2024-03")["biggest"]

    assert len(biggest) == 5
    assert biggest[0].description == "Rent March"
    amounts = [expense.amount for expense in biggest]
    assert amounts == sorted(amounts, reverse=True)


def test_payment_method_split(filled):
    by_method = {row["payment_method"]: row["total"]
                 for row in filled.monthly_report("2024-03")["by_payment_method"]}

    assert by_method["transfer"] == 772.40
    assert by_method["cash"] == 18.50


def test_report_for_a_month_with_no_data(filled):
    report = filled.monthly_report("2023-01")

    assert report["total"] == 0
    assert report["biggest"] == []
    assert all(row["total"] == 0 for row in report["categories"])
    assert all(row["share"] == 0 for row in report["categories"])


def test_history_is_newest_first(filled):
    history = filled.history()

    assert [row["month"] for row in history] == ["2024-03", "2024-02"]
    assert history[0]["total"] == 946.30
    assert history[1]["entries"] == 2
