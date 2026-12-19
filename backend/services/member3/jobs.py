"""Job service orchestration around the existing pure execution/billing rules."""

from dataclasses import replace
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from member3.business_logic.job_execution import (
    JobAssignment,
    create_job_execution,
    end_job as calculate_completion,
    get_operator_day_plan as sort_day_plan,
    pause_job as validate_pause,
    resume_job as validate_resume,
    start_job as validate_start,
)

from backend.repositories.member3 import billing, jobs
from backend.services.member3.audit_adapter import log_member3_action
from backend.services.member3.errors import Conflict, Forbidden, InvalidInput, NotFound
from backend.services.member3 import maintenance as maintenance_service


IST = timezone(timedelta(hours=5, minutes=30), "Asia/Kolkata")
UTC = timezone.utc


def _decimal_seconds(duration: timedelta) -> Decimal:
    whole = duration.days * 86400 + duration.seconds
    return Decimal(whole) + Decimal(duration.microseconds) / Decimal("1000000")


def _duration_from_seconds(seconds) -> timedelta:
    microseconds = int(Decimal(seconds) * Decimal("1000000"))
    return timedelta(microseconds=microseconds)


def _status_for_billing_unit(unit: str) -> str:
    if unit not in {"hour", "acre"}:
        raise InvalidInput("This booking does not use an hourly or acreage job bill")
    return unit


def get_operator_day_plan(conn, operator_id: int, work_day: date):
    if isinstance(operator_id, bool) or operator_id <= 0:
        raise InvalidInput("operator_id must be positive")
    local_start = datetime.combine(work_day, time.min, tzinfo=IST)
    start_utc = local_start.astimezone(UTC)
    end_utc = (local_start + timedelta(days=1)).astimezone(UTC)
    rows = jobs.fetch_day_plan(conn, operator_id, start_utc, end_utc)
    assignments = [
        JobAssignment(
            job_id=row["booking_id"],
            operator_id=row["operator_id"],
            scheduled_start=row["start_at"],
            queue_no=row["queue_no"],
            status=row["status"],
        )
        for row in rows
    ]
    ordered_ids = [item.job_id for item in sort_day_plan(assignments, operator_id, work_day, timezone_for_day=IST)]
    by_id = {row["booking_id"]: dict(row) for row in rows}
    return [by_id[booking_id] for booking_id in ordered_ids]


def get_operator_job(conn, booking_id: int, operator_id: int, scope: str = "own"):
    row = jobs.fetch_job(conn, booking_id) if scope == "all" else jobs.fetch_operator_job(conn, booking_id, operator_id)
    if row is None:
        raise NotFound("Job was not found for this operator")
    return row


def _load_owned_execution(conn, booking_id: int, operator_id: int):
    booking = jobs.lock_booking(conn, booking_id)
    if booking is None:
        raise NotFound("Booking was not found")
    if booking["operator_id"] != operator_id:
        raise Forbidden("This booking is not assigned to the signed-in operator")
    row = jobs.lock_job_log(conn, booking_id)
    if row is None:
        raise Conflict("The job has not been started")
    if row["ended_at"] is not None or booking["status"] == "done":
        raise Conflict("The job is already completed")
    execution = create_job_execution(
        booking["id"],
        operator_id,
        booking["job_code"],
        booking["rate"],
        _status_for_billing_unit(booking["billing_unit"]),
        booking["group_discount_pct"],
        booking["field_acres"],
    )
    execution = validate_start(execution, operator_id, row["started_at"], row["start_meter"])
    execution = replace(
        execution,
        state="paused" if row["paused_at"] is not None else "in_progress",
        last_event_at=row["last_event_at"] or row["started_at"],
        last_meter_reading=row["last_meter_reading"] or row["start_meter"],
        paused_at=row["paused_at"],
        pause_reason=row["pause_reason"],
        accumulated_stuck=_duration_from_seconds(row["stuck_seconds"] or 0),
    )
    return booking, row, execution


def start_operator_job(conn, booking_id: int, operator_id: int, meter_reading, started_at: datetime, *, audit_logger=None):
    with conn.transaction():
        booking = jobs.lock_booking(conn, booking_id)
        if booking is None:
            raise NotFound("Booking was not found")
        if booking["operator_id"] != operator_id:
            raise Forbidden("This booking is not assigned to the signed-in operator")
        if booking["status"] != "booked":
            raise Conflict("Only a booked job can be started")
        if booking["machine_status"] != "available":
            raise Conflict("The assigned machine is not available")
        if booking["service_due_at_hours"] is not None and booking["engine_hours"] >= booking["service_due_at_hours"]:
            raise Conflict("The assigned machine is due for service")
        if jobs.lock_job_log(conn, booking_id) is not None:
            raise Conflict("A job log already exists for this booking")

        execution = create_job_execution(
            booking["id"],
            operator_id,
            booking["job_code"],
            booking["rate"],
            _status_for_billing_unit(booking["billing_unit"]),
            booking["group_discount_pct"],
            booking["field_acres"],
        )
        try:
            started = validate_start(execution, operator_id, started_at, meter_reading)
        except (ValueError, TypeError) as exc:
            raise InvalidInput(str(exc)) from exc
        log = jobs.insert_job_log(conn, booking_id, started_at, started.starting_meter)
        if log is None or jobs.mark_booking_in_progress(conn, booking_id) is None:
            raise Conflict("The booking changed while the job was being started")
        if jobs.mark_machine_busy(conn, booking["machine_id"]) is None:
            raise Conflict("The assigned machine became unavailable while the job was starting")
        log_member3_action(conn, operator_id, "jobs", booking_id, "update", {"state": "in_progress"}, shared_log_action=audit_logger)
        return {
            "job_id": booking_id,
            "status": "in_progress",
            "started_at": started.started_at,
            "starting_meter": started.starting_meter,
        }


def pause_operator_job(conn, booking_id: int, operator_id: int, meter_reading, reason: str, paused_at: datetime, *, audit_logger=None):
    with conn.transaction():
        _, row, execution = _load_owned_execution(conn, booking_id, operator_id)
        try:
            paused = validate_pause(execution, operator_id, paused_at, meter_reading, reason)
        except (ValueError, TypeError) as exc:
            raise InvalidInput(str(exc)) from exc
        changed = jobs.pause_job_log(conn, row["id"], paused_at, reason, paused.last_meter_reading)
        if changed is None:
            raise Conflict("The job is no longer running")
        log_member3_action(conn, operator_id, "jobs", booking_id, "update", {"state": "paused", "reason": reason}, shared_log_action=audit_logger)
        return {"job_id": booking_id, "status": "paused", "paused_at": paused_at, "meter_reading": paused.last_meter_reading}


def resume_operator_job(conn, booking_id: int, operator_id: int, meter_reading=None, resumed_at: datetime | None = None, *, audit_logger=None):
    resumed_at = resumed_at or datetime.now(UTC)
    with conn.transaction():
        _, row, execution = _load_owned_execution(conn, booking_id, operator_id)
        meter_reading = execution.last_meter_reading if meter_reading is None else meter_reading
        try:
            resumed = validate_resume(execution, operator_id, resumed_at, meter_reading)
        except (ValueError, TypeError) as exc:
            raise InvalidInput(str(exc)) from exc
        interval = resumed_at - row["paused_at"]
        changed = jobs.resume_job_log(conn, row["id"], _decimal_seconds(interval), resumed_at, resumed.last_meter_reading)
        if changed is None:
            raise Conflict("The job is no longer paused")
        log_member3_action(conn, operator_id, "jobs", booking_id, "update", {"state": "in_progress"}, shared_log_action=audit_logger)
        return {
            "job_id": booking_id,
            "status": "in_progress",
            "resumed_at": resumed_at,
            "meter_reading": resumed.last_meter_reading,
            "accumulated_stuck_seconds": changed["stuck_seconds"],
        }


def complete_operator_job(
    conn,
    booking_id: int,
    operator_id: int,
    ending_meter,
    actual_acres,
    photo_reference: str | None,
    confirmation_code: str,
    ended_at: datetime,
    *,
    audit_logger=None,
):
    """Atomically complete a job, update servicing hours, and create its bill."""
    with conn.transaction():
        booking, row, execution = _load_owned_execution(conn, booking_id, operator_id)
        try:
            completed = calculate_completion(
                execution,
                operator_id,
                ended_at,
                ending_meter,
                actual_acres,
                photo_reference,
                confirmation_code,
            )
        except (ValueError, TypeError) as exc:
            if "confirmation code" in str(exc):
                raise Forbidden("Farmer confirmation code is incorrect") from exc
            raise InvalidInput(str(exc)) from exc
        open_pause_seconds = Decimal("0")
        if row["paused_at"] is not None:
            open_pause_seconds = _decimal_seconds(ended_at - row["paused_at"])
        log = jobs.complete_job_log(
            conn,
            row["id"],
            ended_at,
            completed.ending_meter,
            completed.actual_acres,
            completed.photo_reference,
            open_pause_seconds,
            completed.billable_hours,
        )
        if log is None:
            raise Conflict("The job was already completed")
        bill_qty = completed.billable_hours if booking["billing_unit"] == "hour" else completed.actual_acres
        bill = billing.insert_booking_bill(
            conn,
            farmer_id=booking["farmer_id"],
            booking_id=booking_id,
            description="Hourly job rental" if booking["billing_unit"] == "hour" else "Acreage job rental",
            qty=bill_qty,
            unit=booking["billing_unit"],
            rate=booking["rate"],
            discount=completed.bill.discount_amount,
            amount=completed.bill.total_amount,
        )
        if bill is None:
            raise Conflict("A bill already exists for this booking")
        if jobs.mark_booking_done(conn, booking_id) is None:
            raise Conflict("The booking changed while it was being completed")
        machine = jobs.update_machine_engine_hours(conn, booking["machine_id"], completed.ending_meter)
        if machine is None:
            raise NotFound("Machine was not found")
        availability = maintenance_service.refresh_machine_availability(conn, booking["machine_id"])
        log_member3_action(
            conn,
            operator_id,
            "jobs",
            booking_id,
            "update",
            {"state": "done", "bill_id": bill["id"], "engine_hours": str(completed.engine_hours), "billable_hours": str(completed.billable_hours), "machine_availability": availability},
            shared_log_action=audit_logger,
        )
        return {
            "job_id": booking_id,
            "status": "done",
            "ending_meter": completed.ending_meter,
            "engine_hours": completed.engine_hours,
            "billable_hours": completed.billable_hours,
            "stuck_seconds": _decimal_seconds(completed.accumulated_stuck),
            "actual_acres": completed.actual_acres,
            "photo_reference": completed.photo_reference,
            "bill": bill,
        }
