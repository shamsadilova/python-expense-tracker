"""Turns strings from the command line into usable values."""

from datetime import date, datetime

from .errors import ValidationError

PAYMENT_METHODS = ("card", "cash", "transfer")
MAX_AMOUNT = 100_000
MAX_DESCRIPTION = 120


def parse_amount(raw) -> float:
    if raw is None or str(raw).strip() == "":
        raise ValidationError("Amount is required.")
    text = str(raw).strip().replace(",", ".").replace("EUR", "").replace("€", "").strip()
    try:
        amount = float(text)
    except ValueError:
        raise ValidationError(f"'{raw}' is not a valid amount.")

    if amount <= 0:
        raise ValidationError("Amount must be greater than zero.")
    if amount > MAX_AMOUNT:
        raise ValidationError(f"Amount looks wrong (over {MAX_AMOUNT}).")
    return round(amount, 2)


def parse_date(raw, today=None) -> date:
    """Accepts YYYY-MM-DD, DD/MM/YYYY, 'today' and 'yesterday'."""
    today = today or date.today()
    if raw is None or str(raw).strip() == "":
        return today

    text = str(raw).strip().lower()
    if text == "today":
        return today
    if text == "yesterday":
        return date.fromordinal(today.toordinal() - 1)

    for pattern in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            parsed = datetime.strptime(text, pattern).date()
        except ValueError:
            continue
        if parsed > today:
            raise ValidationError("Date cannot be in the future.")
        return parsed

    raise ValidationError(f"'{raw}' is not a date I understand (use YYYY-MM-DD).")


def parse_description(raw) -> str:
    if raw is None or not str(raw).strip():
        raise ValidationError("Description is required.")
    text = " ".join(str(raw).split())  # collapse double spaces
    if len(text) > MAX_DESCRIPTION:
        raise ValidationError(f"Description must be under {MAX_DESCRIPTION} characters.")
    return text


def parse_payment_method(raw) -> str:
    if raw is None or str(raw).strip() == "":
        return "card"
    method = str(raw).strip().lower()
    if method not in PAYMENT_METHODS:
        raise ValidationError(f"Payment method must be one of: {', '.join(PAYMENT_METHODS)}.")
    return method


def parse_month(raw, today=None) -> str:
    """Returns 'YYYY-MM'. Empty means the current month."""
    today = today or date.today()
    if raw is None or str(raw).strip() == "":
        return today.strftime("%Y-%m")

    text = str(raw).strip()
    try:
        datetime.strptime(text, "%Y-%m")
    except ValueError:
        raise ValidationError(f"'{raw}' is not a month (use YYYY-MM).")
    return text
