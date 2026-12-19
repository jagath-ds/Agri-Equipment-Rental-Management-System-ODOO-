"""Persistence-free operator job lifecycle and completion rules.

This module accepts identifiers and values supplied by a future shared API. It
does not read or write database records. The caller must persist each returned
immutable state in the same transaction as any associated bill.
"""

from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta, timezone, tzinfo
from decimal import Decimal
from typing import Literal

from .billing import Bill, calculate_acreage_bill, calculate_hourly_bill


JobState = Literal["assigned", "in_progress", "paused", "completed"]
PauseReason = Literal["stuck", "breakdown"]
BillingMode = Literal["hourly", "acreage"]
ZERO = Decimal("0")
IST = timezone(timedelta(hours=5, minutes=30), "Asia/Kolkata")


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


def _nonnegative(value: Decimal | int | str, name: str) -> Decimal:
    result = _decimal(value, name)
    if result < ZERO:
        raise ValueError(f"{name} cannot be negative")
    return result


def _aware(value: datetime, name: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be a timezone-aware datetime")
    return value


def _four_digit_code(value: str, name: str) -> str:
    if not isinstance(value, str) or len(value) != 4 or not value.isascii() or not value.isdigit():
        raise ValueError(f"{name} must be exactly four digits as text")
    return value


@dataclass(frozen=True)
class JobAssignment:
    """Minimum schedule data needed to construct an operator day plan."""

    job_id: int | str
    operator_id: int | str | None
    scheduled_start: datetime
    queue_no: int = 0
    status: str = "booked"

    def __post_init__(self) -> None:
        _aware(self.scheduled_start, "scheduled_start")


def get_operator_day_plan(
    assignments: list[JobAssignment] | tuple[JobAssignment, ...],
    operator_id: int | str,
    work_day: date,
    *,
    timezone_for_day: tzinfo = IST,
) -> tuple[JobAssignment, ...]:
    """Return this operator's jobs scheduled on a local calendar date."""
    selected = [
        item
        for item in assignments
        if item.operator_id == operator_id
        and item.scheduled_start.astimezone(timezone_for_day).date() == work_day
        and item.status not in {"done", "cancelled"}
    ]
    return tuple(sorted(selected, key=lambda item: (item.scheduled_start, item.queue_no, str(item.job_id))))


@dataclass(frozen=True)
class JobExecution:
    """Immutable in-memory job state. Replace it with each successful action."""

    job_id: int | str
    operator_id: int | str
    confirmation_code: str
    booked_rate: Decimal
    max_actual_acres: Decimal | None = None
    billing_mode: BillingMode = "hourly"
    group_discount_percent: Decimal = ZERO
    state: JobState = "assigned"
    started_at: datetime | None = None
    last_event_at: datetime | None = None
    starting_meter: Decimal | None = None
    last_meter_reading: Decimal | None = None
    paused_at: datetime | None = None
    pause_reason: PauseReason | None = None
    accumulated_stuck: timedelta = timedelta(0)
    ended_at: datetime | None = None
    ending_meter: Decimal | None = None
    actual_acres: Decimal | None = None
    photo_reference: str | None = None
    engine_hours: Decimal | None = None
    billable_hours: Decimal | None = None
    bill: Bill | None = None


def create_job_execution(
    job_id: int | str,
    operator_id: int | str,
    confirmation_code: str,
    booked_rate: Decimal | int | str,
    billing_mode: BillingMode = "hourly",
    group_discount_percent: Decimal | int | str = ZERO,
    max_actual_acres: Decimal | int | str | None = None,
) -> JobExecution:
    """Create a validated assigned-job value from shared booking data."""
    if billing_mode not in {"hourly", "acreage"}:
        raise ValueError("billing_mode must be 'hourly' or 'acreage'")
    discount = _nonnegative(group_discount_percent, "group_discount_percent")
    if discount > Decimal("100"):
        raise ValueError("group_discount_percent cannot exceed 100")
    maximum_acres = None if max_actual_acres is None else _nonnegative(max_actual_acres, "max_actual_acres")
    return JobExecution(
        job_id=job_id,
        operator_id=operator_id,
        confirmation_code=_four_digit_code(confirmation_code, "confirmation_code"),
        booked_rate=_nonnegative(booked_rate, "booked_rate"),
        max_actual_acres=maximum_acres,
        billing_mode=billing_mode,
        group_discount_percent=discount,
    )


def _require_owner(job: JobExecution, operator_id: int | str) -> None:
    if operator_id != job.operator_id:
        raise PermissionError("operator does not own this assigned job")


def _require_event_time(job: JobExecution, at: datetime, name: str) -> datetime:
    instant = _aware(at, name)
    previous = job.last_event_at or job.started_at
    if previous is not None and instant < previous:
        raise ValueError(f"{name} cannot be before the previous job event")
    return instant


def _checked_meter(job: JobExecution, reading: Decimal | int | str) -> Decimal:
    meter = _nonnegative(reading, "meter_reading")
    previous = job.last_meter_reading
    if previous is not None and meter < previous:
        raise ValueError("meter_reading cannot be less than the previous reading")
    return meter


def start_job(
    job: JobExecution,
    operator_id: int | str,
    started_at: datetime,
    meter_reading: Decimal | int | str,
) -> JobExecution:
    _require_owner(job, operator_id)
    if job.state != "assigned":
        raise ValueError(f"cannot start a job in state '{job.state}'")
    instant = _aware(started_at, "started_at")
    meter = _nonnegative(meter_reading, "meter_reading")
    return replace(
        job,
        state="in_progress",
        started_at=instant,
        last_event_at=instant,
        starting_meter=meter,
        last_meter_reading=meter,
    )


def pause_job(
    job: JobExecution,
    operator_id: int | str,
    paused_at: datetime,
    meter_reading: Decimal | int | str,
    reason: PauseReason,
) -> JobExecution:
    _require_owner(job, operator_id)
    if job.state != "in_progress":
        raise ValueError(f"cannot pause a job in state '{job.state}'")
    if reason not in {"stuck", "breakdown"}:
        raise ValueError("reason must be 'stuck' or 'breakdown'")
    instant = _aware(paused_at, "paused_at")
    instant = _require_event_time(job, instant, "paused_at")
    meter = _checked_meter(job, meter_reading)
    return replace(
        job,
        state="paused",
        paused_at=instant,
        last_event_at=instant,
        pause_reason=reason,
        last_meter_reading=meter,
    )


def resume_job(
    job: JobExecution,
    operator_id: int | str,
    resumed_at: datetime,
    meter_reading: Decimal | int | str,
) -> JobExecution:
    _require_owner(job, operator_id)
    if job.state != "paused" or job.paused_at is None:
        raise ValueError(f"cannot resume a job in state '{job.state}'")
    instant = _aware(resumed_at, "resumed_at")
    instant = _require_event_time(job, instant, "resumed_at")
    meter = _checked_meter(job, meter_reading)
    pause_duration = instant - job.paused_at
    return replace(
        job,
        state="in_progress",
        paused_at=None,
        last_event_at=instant,
        pause_reason=None,
        accumulated_stuck=job.accumulated_stuck + pause_duration,
        last_meter_reading=meter,
    )


def total_stuck_duration(job: JobExecution, *, through: datetime | None = None) -> timedelta:
    """Return accumulated pauses, including an open pause through `through`."""
    total = job.accumulated_stuck
    if job.paused_at is not None:
        if through is None:
            raise ValueError("through is required while the job is paused")
        end = _aware(through, "through")
        if end < job.paused_at:
            raise ValueError("through cannot be before paused_at")
        total += end - job.paused_at
    return total


def _duration_hours(duration: timedelta) -> Decimal:
    seconds = Decimal(duration.days * 86400 + duration.seconds)
    seconds += Decimal(duration.microseconds) / Decimal("1000000")
    return seconds / Decimal("3600")


def end_job(
    job: JobExecution,
    operator_id: int | str,
    ended_at: datetime,
    meter_reading: Decimal | int | str,
    actual_acres: Decimal | int | str,
    photo_reference: str | None,
    confirmation_code: str,
) -> JobExecution:
    """Complete a started job once and calculate its bill using tested rules."""
    _require_owner(job, operator_id)
    if job.state not in {"in_progress", "paused"}:
        raise ValueError(f"cannot end a job in state '{job.state}'")
    if job.started_at is None or job.starting_meter is None:
        raise ValueError("job must be started before it can end")
    instant = _require_event_time(job, ended_at, "ended_at")
    meter = _checked_meter(job, meter_reading)
    acres = _nonnegative(actual_acres, "actual_acres")
    if job.max_actual_acres is not None and acres > job.max_actual_acres:
        raise ValueError("actual_acres cannot exceed the assigned field area")
    if photo_reference is not None and (not isinstance(photo_reference, str) or not photo_reference.strip()):
        raise ValueError("photo_reference must be a non-empty string when provided")
    supplied_code = _four_digit_code(confirmation_code, "confirmation_code")
    if supplied_code != job.confirmation_code:
        raise ValueError("job confirmation code is incorrect")

    stuck_duration = total_stuck_duration(job, through=instant if job.state == "paused" else None)
    stuck_hours = _duration_hours(stuck_duration)
    engine_hours = meter - job.starting_meter
    if job.billing_mode == "hourly":
        bill = calculate_hourly_bill(
            job.starting_meter,
            meter,
            stuck_hours,
            job.booked_rate,
            job.group_discount_percent,
        )
        billable_hours = engine_hours - stuck_hours
    else:
        bill = calculate_acreage_bill(acres, job.booked_rate, job.group_discount_percent)
        billable_hours = engine_hours - stuck_hours
        if billable_hours < ZERO:
            raise ValueError("total stuck duration cannot exceed measured engine hours")

    return replace(
        job,
        state="completed",
        ended_at=instant,
        last_event_at=instant,
        ending_meter=meter,
        last_meter_reading=meter,
        actual_acres=acres,
        photo_reference=photo_reference.strip() if photo_reference is not None else None,
        accumulated_stuck=stuck_duration,
        paused_at=None,
        pause_reason=None,
        engine_hours=engine_hours,
        billable_hours=billable_hours,
        bill=bill,
    )
