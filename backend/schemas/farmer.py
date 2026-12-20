from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from schemas.common import Name, Number, Phone


class FarmerCreate(BaseModel):
    name: Name
    name_hi: Name | None = None
    phone: Phone
    village_id: int
    field_name: Name | None = None
    size: Decimal | None = Field(default=None, gt=0, lt=100000)
    unit: Literal["bigha", "acre"] = "bigha"
    preferred_lang: Literal["hi", "en"] = "hi"

    @model_validator(mode="after")
    def field_is_complete(self):
        if (self.field_name is None) != (self.size is None):
            raise ValueError("Give both the field name and its size, or neither")
        return self


class FarmerOut(BaseModel):
    id: int
    name: str
    name_hi: str | None
    phone: str
    village_id: int | None
    village_name: str | None
    group_discount_pct: Number
    preferred_lang: str


class NewFarmerOut(FarmerOut):
    pin: str
