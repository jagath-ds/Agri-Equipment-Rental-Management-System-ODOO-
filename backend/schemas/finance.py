from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from schemas.common import Number

Amount = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]
Interest = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Status = Literal["pending", "paid", "received"]


class FinanceCreate(BaseModel):
    type: Literal["loan_emi", "subsidy"]
    title: Title
    amount: Amount
    due_date: date
    machine_id: int | None = None
    interest_part: Interest | None = None
    status: Status = "pending"


class FinanceUpdate(BaseModel):
    title: Title = None
    amount: Amount = None
    due_date: date = None
    machine_id: int | None = None
    interest_part: Interest | None = None
    status: Status = None


class FinanceOut(BaseModel):
    id: int
    type: str
    machine_id: int | None
    machine_code: str | None
    title: str
    amount: Number
    interest_part: Number | None
    due_date: date
    status: str
    paid_at: datetime | None
