from typing import Literal

from pydantic import BaseModel

from schemas.common import Positive


class PaymentCreate(BaseModel):
    bill_id: int
    amount: Positive
    mode: Literal["cash", "upi"]


class BillReminder(BaseModel):
    bill_id: int | None = None
