import re
from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, Field, PlainSerializer, StringConstraints


def clean_phone(phone):
    return re.sub(r"[^0-9]", "", phone)[-10:]


def check_phone(phone):
    digits = re.sub(r"[^0-9]", "", phone)
    has_prefix = (len(digits) == 12 and digits.startswith("91")) or (
        len(digits) == 11 and digits.startswith("0")
    )
    if len(digits) != 10 and not has_prefix:
        raise ValueError("Enter a 10-digit phone number.")
    return digits[-10:]


def check_password(password):
    if len(password) < 4:
        raise ValueError("Use at least 4 characters.")
    if len(password.encode("utf-8")) > 72:
        raise ValueError("This password is too long.")
    return password


Phone = Annotated[str, AfterValidator(check_phone)]
NewPassword = Annotated[str, AfterValidator(check_password)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
MessageText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)
]
Positive = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]
NotNegative = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]
Number = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]
