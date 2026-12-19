"""Persistence-free diesel records and small aggregation helpers."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Iterable


ZERO = Decimal("0")


def _identifier(value: int | str, name: str) -> int | str:
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValueError(f"{name} must be an integer or non-empty string")
    if isinstance(value, int) and value <= 0 or isinstance(value, str) and not value.strip():
        raise ValueError(f"{name} must be positive or non-empty")
    return value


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


@dataclass(frozen=True)
class DieselEntry:
    machine_id: int | str
    litres: Decimal
    cost: Decimal
    recorded_at: datetime
    booking_id: int | str | None = None


def record_diesel(
    machine_id: int | str,
    litres: Decimal | int | str,
    cost: Decimal | int | str,
    recorded_at: datetime,
    booking_id: int | str | None = None,
) -> DieselEntry:
    """Validate one fuel purchase; no booking association is required."""
    if not isinstance(recorded_at, datetime) or recorded_at.tzinfo is None or recorded_at.utcoffset() is None:
        raise ValueError("recorded_at must be timezone-aware")
    amount_litres = _decimal(litres, "litres")
    amount_cost = _decimal(cost, "cost")
    if amount_litres <= ZERO:
        raise ValueError("litres must be greater than zero")
    if amount_cost < ZERO:
        raise ValueError("cost cannot be negative")
    return DieselEntry(
        machine_id=_identifier(machine_id, "machine_id"),
        booking_id=None if booking_id is None else _identifier(booking_id, "booking_id"),
        litres=amount_litres,
        cost=amount_cost,
        recorded_at=recorded_at,
    )


def total_diesel_cost_for_machine(entries: Iterable[DieselEntry], machine_id: int | str) -> Decimal:
    """Sum fuel costs for one machine; does not build reports or persist data."""
    target = _identifier(machine_id, "machine_id")
    return sum((entry.cost for entry in entries if entry.machine_id == target), ZERO)


def total_diesel_cost_for_booking(entries: Iterable[DieselEntry], booking_id: int | str) -> Decimal:
    """Sum costs attached to one booking/job; unassociated fuel is excluded."""
    target = _identifier(booking_id, "booking_id")
    return sum((entry.cost for entry in entries if entry.booking_id == target), ZERO)
