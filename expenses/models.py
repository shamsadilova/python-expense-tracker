from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass(frozen=True)
class Category:
    id: int
    name: str
    monthly_budget: Optional[float] = None

    @classmethod
    def from_row(cls, row):
        return cls(id=row["id"], name=row["name"], monthly_budget=row["monthly_budget"])


@dataclass(frozen=True)
class Expense:
    id: int
    spent_on: date
    description: str
    amount: float
    category_id: int
    payment_method: str
    category_name: Optional[str] = None

    @classmethod
    def from_row(cls, row):
        keys = row.keys()
        return cls(
            id=row["id"],
            spent_on=date.fromisoformat(row["spent_on"]),
            description=row["description"],
            amount=row["amount"],
            category_id=row["category_id"],
            payment_method=row["payment_method"],
            category_name=row["category_name"] if "category_name" in keys else None,
        )

    def as_row(self) -> list[str]:
        """Used by the table printer and the CSV export."""
        return [
            str(self.id),
            self.spent_on.isoformat(),
            self.description,
            f"{self.amount:.2f}",
            self.category_name or str(self.category_id),
            self.payment_method,
        ]
