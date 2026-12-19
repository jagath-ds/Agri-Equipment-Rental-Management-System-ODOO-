"""Persistence-free small-tool checkout, return, and settlement rules."""

from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from decimal import Decimal
from math import ceil
from typing import Literal

from .billing import Bill, DepositSettlement, calculate_tool_rental_bill, settle_deposit


ZERO = Decimal("0")
RentalState = Literal["checked_out", "returned"]


def _decimal(value: Decimal | int | str, name: str) -> Decimal:
    if isinstance(value, (bool, float)):
        raise TypeError(f"{name} must be Decimal, int, or decimal string")
    try:
        result = value if isinstance(value, Decimal) else Decimal(value)
    except (ValueError, TypeError, ArithmeticError) as exc:
        raise ValueError(f"{name} must be a valid decimal number") from exc
    if not result.is_finite():
        raise ValueError(f"{name} must be finite")
    return result


def _id(value: int | str, name: str) -> int | str:
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValueError(f"{name} must be an integer or non-empty string")
    if (isinstance(value, int) and value <= 0) or (isinstance(value, str) and not value.strip()):
        raise ValueError(f"{name} must be positive or non-empty")
    return value


def _aware(value: datetime, name: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware")
    return value


@dataclass(frozen=True)
class ToolRentalPricing:
    """Configurable rates; defaults follow the current v4 plan."""

    rental_per_day: Decimal = Decimal("300")
    late_fee_per_day: Decimal = Decimal("300")
    deposit: Decimal = Decimal("1000")

    def __post_init__(self) -> None:
        rental = _decimal(self.rental_per_day, "rental_per_day")
        late = _decimal(self.late_fee_per_day, "late_fee_per_day")
        deposit = _decimal(self.deposit, "deposit")
        if rental <= ZERO or late < ZERO or deposit < ZERO:
            raise ValueError("rental rate must be positive; late rate and deposit cannot be negative")
        object.__setattr__(self, "rental_per_day", rental)
        object.__setattr__(self, "late_fee_per_day", late)
        object.__setattr__(self, "deposit", deposit)


V4_TOOL_PRICING = ToolRentalPricing()


@dataclass(frozen=True)
class ToolRental:
    rental_id: int | str
    tool_id: int | str
    farmer_id: int | str
    checked_out_at: datetime
    expected_return_at: datetime
    booked_days: Decimal
    rental_per_day: Decimal
    late_fee_per_day: Decimal
    deposit: Decimal
    condition_out: str
    state: RentalState = "checked_out"
    checked_in_at: datetime | None = None
    condition_in: str | None = None
    late_days: Decimal = ZERO
    damage_charge: Decimal = ZERO
    bill: Bill | None = None
    settlement: DepositSettlement | None = None


@dataclass(frozen=True)
class ToolRentalRegister:
    """In-memory availability snapshot for one physical tool."""

    tool_id: int | str
    is_available: bool = True
    active_rental_id: int | str | None = None
    rentals: tuple[ToolRental, ...] = ()


def create_tool_register(tool_id: int | str, is_available: bool = True) -> ToolRentalRegister:
    if not isinstance(is_available, bool):
        raise ValueError("is_available must be a boolean")
    return ToolRentalRegister(_id(tool_id, "tool_id"), is_available)


def count_late_days(due_at: datetime, returned_at: datetime) -> int:
    """Every day that has started after the due time counts as one late day."""
    return max(0, ceil((returned_at - due_at) / timedelta(days=1)))


def set_tool_availability(register: ToolRentalRegister, is_available: bool) -> ToolRentalRegister:
    """Update availability after maintenance/inspection outside a rental."""
    if not isinstance(is_available, bool):
        raise ValueError("is_available must be a boolean")
    if register.active_rental_id is not None:
        raise ValueError("an actively rented tool cannot be marked available")
    return replace(register, is_available=is_available)


def checkout_tool(
    register: ToolRentalRegister,
    rental_id: int | str,
    farmer_id: int | str,
    checked_out_at: datetime,
    expected_return_at: datetime,
    booked_days: Decimal | int | str,
    condition_out: str,
    pricing: ToolRentalPricing = V4_TOOL_PRICING,
) -> ToolRentalRegister:
    if not register.is_available or register.active_rental_id is not None:
        raise ValueError("tool is not available for checkout")
    _id(rental_id, "rental_id")
    _id(farmer_id, "farmer_id")
    if any(rental.rental_id == rental_id for rental in register.rentals):
        raise ValueError("rental_id already exists for this tool")
    checkout = _aware(checked_out_at, "checked_out_at")
    expected = _aware(expected_return_at, "expected_return_at")
    if expected <= checkout:
        raise ValueError("expected_return_at must be after checkout")
    days = _decimal(booked_days, "booked_days")
    if days <= ZERO:
        raise ValueError("booked_days must be greater than zero")
    if not isinstance(condition_out, str) or not condition_out.strip():
        raise ValueError("condition_out is required")
    rental = ToolRental(
        rental_id=_id(rental_id, "rental_id"),
        tool_id=register.tool_id,
        farmer_id=_id(farmer_id, "farmer_id"),
        checked_out_at=checkout,
        expected_return_at=expected,
        booked_days=days,
        rental_per_day=pricing.rental_per_day,
        late_fee_per_day=pricing.late_fee_per_day,
        deposit=pricing.deposit,
        condition_out=condition_out.strip(),
    )
    return replace(
        register,
        is_available=False,
        active_rental_id=rental.rental_id,
        rentals=register.rentals + (rental,),
    )


def check_in_tool(
    register: ToolRentalRegister,
    rental_id: int | str,
    checked_in_at: datetime,
    condition_in: str,
    late_days: Decimal | int | str = ZERO,
    damage_charge: Decimal | int | str = ZERO,
    *,
    tool_cleared_for_rental: bool = True,
) -> ToolRentalRegister:
    """Return a tool, compute charges, apply the deposit, and update availability.

    `late_days` is the already assessed day count, normally from `count_late_days`.
    """
    instant = _aware(checked_in_at, "checked_in_at")
    if not isinstance(condition_in, str) or not condition_in.strip():
        raise ValueError("condition_in is required")
    if not isinstance(tool_cleared_for_rental, bool):
        raise ValueError("tool_cleared_for_rental must be a boolean")
    late = _decimal(late_days, "late_days")
    damage = _decimal(damage_charge, "damage_charge")
    if late < ZERO or damage < ZERO:
        raise ValueError("late_days and damage_charge cannot be negative")

    index = next((i for i, item in enumerate(register.rentals) if item.rental_id == rental_id), None)
    if index is None:
        raise ValueError("rental was not found")
    rental = register.rentals[index]
    if rental.state == "returned":
        raise ValueError("tool rental is already returned")
    if register.active_rental_id != rental_id:
        raise ValueError("rental is not the active checkout for this tool")
    if instant < rental.checked_out_at:
        raise ValueError("checked_in_at cannot be before checkout")
    if instant <= rental.expected_return_at and late != ZERO:
        raise ValueError("late_days must be zero for an on-time return")
    if instant > rental.expected_return_at and late <= ZERO:
        raise ValueError("late_days must be greater than zero for a late return")

    late_fee = late * rental.late_fee_per_day
    bill = calculate_tool_rental_bill(
        rental.booked_days,
        rental.rental_per_day,
        late_fee=late_fee,
        damage_charge=damage,
    )
    settlement = settle_deposit(bill.total_amount, rental.deposit)
    updated = replace(
        rental,
        state="returned",
        checked_in_at=instant,
        condition_in=condition_in.strip(),
        late_days=late,
        damage_charge=damage,
        bill=bill,
        settlement=settlement,
    )
    rentals = register.rentals[:index] + (updated,) + register.rentals[index + 1 :]
    return replace(
        register,
        is_available=tool_cleared_for_rental and damage == ZERO,
        active_rental_id=None,
        rentals=rentals,
    )
