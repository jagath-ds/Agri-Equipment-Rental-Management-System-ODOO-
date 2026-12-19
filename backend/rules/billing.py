"""Standalone billing calculations for Dharti Agri Rentals.

All monetary inputs and outputs use :class:`Decimal`. Rates represent the
booked rate for the unit specified by the caller (hour, acre, or tool/day).
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal


ZERO = Decimal("0")
PaymentStatus = Literal["unpaid", "partly_paid", "paid"]


def _decimal(value: Decimal | int | str, name: str) -> Decimal:
    """Convert supported exact inputs to Decimal and reject invalid values."""
    if isinstance(value, bool) or isinstance(value, float):
        raise TypeError(f"{name} must be Decimal, int, or decimal string (not float)")
    try:
        result = value if isinstance(value, Decimal) else Decimal(value)
    except (ValueError, TypeError, ArithmeticError) as exc:
        raise ValueError(f"{name} must be a valid decimal number") from exc
    if not result.is_finite():
        raise ValueError(f"{name} must be finite")
    return result


def _nonnegative(value: Decimal | int | str, name: str) -> Decimal:
    result = _decimal(value, name)
    if result < ZERO:
        raise ValueError(f"{name} cannot be negative")
    return result


@dataclass(frozen=True)
class Bill:
    """A simple amount summary; GST is explicitly zero per current brief."""

    base_amount: Decimal
    discount_amount: Decimal
    taxable_amount: Decimal
    gst_amount: Decimal
    total_amount: Decimal


def _to_paise(amount: Decimal) -> Decimal:
    return amount.quantize(Decimal("0.01"), ROUND_HALF_UP)


def _bill(
    base: Decimal,
    group_discount_percent: Decimal | int | str = ZERO,
    *,
    discountable_amount: Decimal | None = None,
) -> Bill:
    discount_percent = _nonnegative(group_discount_percent, "group_discount_percent")
    if discount_percent > Decimal("100"):
        raise ValueError("group_discount_percent cannot exceed 100")
    discount_basis = base if discountable_amount is None else discountable_amount
    discount = _to_paise(discount_basis * discount_percent / Decimal("100"))
    base = _to_paise(base)
    after_discount = base - discount
    gst = ZERO  # Project brief specifies GST of zero.
    return Bill(base, discount, after_discount, gst, after_discount + gst)


def calculate_hourly_bill(
    starting_meter: Decimal | int | str,
    ending_meter: Decimal | int | str,
    stuck_hours: Decimal | int | str,
    booked_hourly_rate: Decimal | int | str,
    group_discount_percent: Decimal | int | str = ZERO,
) -> Bill:
    """Bill usable hours: (end meter - start meter - stuck hours) × rate."""
    start = _nonnegative(starting_meter, "starting_meter")
    end = _nonnegative(ending_meter, "ending_meter")
    stuck = _nonnegative(stuck_hours, "stuck_hours")
    rate = _nonnegative(booked_hourly_rate, "booked_hourly_rate")
    if end < start:
        raise ValueError("ending_meter cannot be less than starting_meter")
    elapsed = end - start
    if stuck > elapsed:
        raise ValueError("stuck_hours cannot exceed measured elapsed hours")
    return _bill((elapsed - stuck) * rate, group_discount_percent)


def calculate_acreage_bill(
    actual_acres: Decimal | int | str,
    booked_rate_per_acre: Decimal | int | str,
    group_discount_percent: Decimal | int | str = ZERO,
) -> Bill:
    """Bill actual completed acreage at the booked per-acre rate."""
    acres = _nonnegative(actual_acres, "actual_acres")
    rate = _nonnegative(booked_rate_per_acre, "booked_rate_per_acre")
    return _bill(acres * rate, group_discount_percent)


def calculate_tool_rental_bill(
    rental_quantity: Decimal | int | str,
    booked_rate_per_unit: Decimal | int | str,
    late_fee: Decimal | int | str = ZERO,
    damage_charge: Decimal | int | str = ZERO,
    group_discount_percent: Decimal | int | str = ZERO,
) -> Bill:
    """Calculate tool rental, late and damage charges.

    The percentage discount applies only to the rental portion. Late and
    damage charges are not discounted unless the team confirms otherwise.
    """
    quantity = _nonnegative(rental_quantity, "rental_quantity")
    rate = _nonnegative(booked_rate_per_unit, "booked_rate_per_unit")
    late = _nonnegative(late_fee, "late_fee")
    damage = _nonnegative(damage_charge, "damage_charge")
    rental_amount = quantity * rate
    total_charges = rental_amount + late + damage
    return _bill(total_charges, group_discount_percent, discountable_amount=rental_amount)


@dataclass(frozen=True)
class DepositSettlement:
    charges: Decimal
    deposit_held: Decimal
    deposit_applied: Decimal
    refund_due: Decimal
    balance_due: Decimal


def settle_deposit(charges: Decimal | int | str, deposit_held: Decimal | int | str) -> DepositSettlement:
    """Apply a held deposit to charges; report excess as refundable."""
    amount = _nonnegative(charges, "charges")
    deposit = _nonnegative(deposit_held, "deposit_held")
    applied = min(amount, deposit)
    return DepositSettlement(amount, deposit, applied, deposit - applied, amount - applied)


def payment_status(total_amount: Decimal | int | str, amount_paid: Decimal | int | str) -> PaymentStatus:
    """Return unpaid, partly_paid, or paid; reject payment over the bill total."""
    total = _nonnegative(total_amount, "total_amount")
    paid = _nonnegative(amount_paid, "amount_paid")
    if paid > total:
        raise ValueError("amount_paid cannot exceed total_amount")
    if paid == ZERO:
        return "unpaid"
    if paid < total:
        return "partly_paid"
    return "paid"


@dataclass(frozen=True)
class PaymentSummary:
    total_amount: Decimal
    amount_paid: Decimal
    balance_due: Decimal
    status: PaymentStatus


def summarize_payment(total_amount: Decimal | int | str, amount_paid: Decimal | int | str) -> PaymentSummary:
    total = _nonnegative(total_amount, "total_amount")
    paid = _nonnegative(amount_paid, "amount_paid")
    status = payment_status(total, paid)
    return PaymentSummary(total, paid, total - paid, status)
