import pytest

from expenses.errors import (DuplicateCategoryError, NotFoundError,
                             ValidationError)


def test_add_expense_returns_the_saved_row(service):
    expense = service.add_expense("Coffee", "2,40", "Eating out", spent_on="2024-03-05")

    assert expense.id == 1
    assert expense.amount == 2.40
    assert expense.category_name == "Eating out"
    assert expense.payment_method == "card"
    assert str(expense.spent_on) == "2024-03-05"


def test_category_name_is_case_insensitive(service):
    expense = service.add_expense("Bread", "1.20", "groceries")
    assert expense.category_name == "Groceries"


def test_unknown_category_lists_the_known_ones(service):
    with pytest.raises(NotFoundError) as error:
        service.add_expense("Cinema", "9.00", "Entertainment")

    assert "Unknown category" in str(error.value)
    assert "Groceries" in str(error.value)


def test_invalid_amount_saves_nothing(service):
    with pytest.raises(ValidationError):
        service.add_expense("Broken", "free", "Groceries")

    assert service.list_expenses() == []


def test_duplicate_category(service):
    with pytest.raises(DuplicateCategoryError):
        service.add_category("groceries")


def test_new_category_with_budget(service):
    service.add_category("Sports", "45")
    names = {category.name: category.monthly_budget for category in service.categories()}
    assert names["Sports"] == 45.0


def test_list_filters_by_month_and_category(filled):
    march = filled.list_expenses(month="2024-03")
    groceries = filled.list_expenses(category="Groceries")

    assert len(march) == 6
    assert len(groceries) == 3
    assert [expense.spent_on.isoformat() for expense in march] == sorted(
        [expense.spent_on.isoformat() for expense in march], reverse=True
    )


def test_search_in_description(filled):
    found = filled.list_expenses(search="Supermarket")
    assert len(found) == 3
    assert all("Supermarket" in expense.description for expense in found)


def test_edit_only_changes_what_was_passed(filled):
    original = filled.list_expenses(month="2024-03")[-1]  # Rent March
    updated = filled.edit_expense(original.id, amount="725")

    assert updated.amount == 725.0
    assert updated.description == original.description
    assert updated.category_name == original.category_name


def test_edit_without_any_field(filled):
    expense = filled.list_expenses()[0]
    with pytest.raises(ValidationError):
        filled.edit_expense(expense.id)


def test_edit_unknown_id(service):
    with pytest.raises(NotFoundError):
        service.edit_expense(77, amount="10")


def test_delete_then_delete_again(filled):
    expense = filled.list_expenses()[0]
    filled.delete_expense(expense.id)

    with pytest.raises(NotFoundError):
        filled.delete_expense(expense.id)


def test_non_numeric_id_is_a_validation_error(service):
    with pytest.raises(ValidationError):
        service.delete_expense("abc")
