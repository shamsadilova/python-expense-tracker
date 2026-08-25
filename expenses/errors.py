class ExpenseError(Exception):
    """Anything the CLI should show as a friendly message instead of a traceback."""


class ValidationError(ExpenseError):
    pass


class NotFoundError(ExpenseError):
    pass


class DuplicateCategoryError(ExpenseError):
    pass
