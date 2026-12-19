from dataclasses import replace
from datetime import datetime, time, timedelta
from decimal import Decimal

from config import IST
from core.audit import log_action
from core.errors import BadRequest, Conflict, InvalidInput, NotFound, rule_errors_as
from queries import bills as bills_q
from queries import bookings as bookings_q
from queries import jobs as jobs_q
from queries import repairs as repairs_q
from rules.job_execution import create_job_execution, end_job, pause_job, resume_job, start_job
from services.notifications import create_notification, trigger_straw_reaper_suggestion
from services.repairs import refresh_availability
from services.scheduling import is_machine_eligible

BILLING_MODES = {"hour": "hourly", "acre": "acreage"}
HARVESTER = "Combine Harvester"


def list_todays_jobs(conn, operator_id):
    today = datetime.combine(datetime.now(IST).date(), time.min, tzinfo=IST)
    return jobs_q.find_day_plan(conn, operator_id, today, today + timedelta(days=1))


def get_job(conn, booking_id, operator_id):
    job = jobs_q.find_job(conn, booking_id, operator_id)
    if job is None:
        raise NotFound("Job not found")
    return job


def used_machines(booking):
    return [booking[key] for key in ("machine_id", "tractor_id") if booking[key]]


def lock_own_booking(conn, user, booking_id):
    booking = jobs_q.lock_booking(conn, booking_id)
    if booking is None or booking["operator_id"] != user["id"]:
        raise NotFound("Job not found")
    return booking


def new_execution(booking):
    if booking["billing_unit"] not in BILLING_MODES:
        raise InvalidInput("This booking is not billed by the hour or by the acre")
    return create_job_execution(
        booking["id"], booking["operator_id"], booking["job_code"], booking["rate"],
        BILLING_MODES[booking["billing_unit"]], booking["group_discount_pct"],
        booking["field_acres"],
    )


def load_running_job(conn, user, booking_id):
    booking = lock_own_booking(conn, user, booking_id)
    log = jobs_q.lock_job_log(conn, booking_id)
    if log is None:
        raise Conflict("The job has not been started")
    if log["ended_at"] is not None:
        raise Conflict("The job is already completed")

    job = start_job(new_execution(booking), user["id"], log["started_at"], log["start_meter"])
    job = replace(
        job,
        state="paused" if log["paused_at"] else "in_progress",
        last_event_at=log["last_event_at"],
        last_meter_reading=log["last_meter_reading"],
        paused_at=log["paused_at"],
        pause_reason=log["pause_reason"],
        paused_meter=log["paused_meter"],
        accumulated_stuck=timedelta(seconds=float(log["stuck_seconds"])),
    )
    return booking, log, job


def can_start(conn, machine):
    open_work = repairs_q.count_open_work(conn, machine["id"])
    in_repair = open_work["breakdowns"] or open_work["services"]
    return machine["status"] == "available" and is_machine_eligible(machine) and not in_repair


def seconds(duration):
    return Decimal(str(duration.total_seconds()))


def start_operator_job(conn, user, booking_id, meter):
    started_at = datetime.now(IST)
    with conn.transaction():
        booking = lock_own_booking(conn, user, booking_id)
        if booking["status"] != "booked":
            raise Conflict("Only a booked job can be started")
        machines = bookings_q.lock_machines_for_update(conn, used_machines(booking))
        if not all(can_start(conn, machine) for machine in machines):
            raise Conflict("The assigned machine is not available")

        job = start_job(new_execution(booking), user["id"], started_at, meter)
        jobs_q.insert_job_log(conn, booking_id, started_at, job.starting_meter)
        jobs_q.set_booking_status(conn, booking_id, "in_progress")
        for machine in machines:
            repairs_q.set_machine_status(conn, machine["id"], "busy")
        log_action(conn, user, "jobs", booking_id, "update", {"state": "in_progress"})
    return {
        "job_id": booking_id, "status": "in_progress",
        "started_at": started_at, "starting_meter": job.starting_meter,
    }


def pause_operator_job(conn, user, booking_id, meter, reason):
    paused_at = datetime.now(IST)
    with conn.transaction():
        booking, log, job = load_running_job(conn, user, booking_id)
        has_reading = meter is not None
        meter = meter if has_reading else job.last_meter_reading
        with rule_errors_as(Conflict):
            job = pause_job(job, user["id"], paused_at, meter, reason, has_reading=has_reading)
        jobs_q.pause_job_log(conn, log["id"], job)
        machine_ids = used_machines(booking)
        already_reported = any(
            repairs_q.count_open_work(conn, machine_id)["breakdowns"] for machine_id in machine_ids
        )
        details = {"state": "paused", "reason": reason, "meter": job.paused_meter}
        log_action(conn, user, "jobs", booking_id, "update", details)
    return {
        "job_id": booking_id, "status": "paused", "paused_at": paused_at, "reason": reason,
        "needs_breakdown_report": reason == "breakdown" and not already_reported,
        "machine_ids": machine_ids,
    }


def resume_operator_job(conn, user, booking_id, meter=None):
    resumed_at = datetime.now(IST)
    with conn.transaction():
        _, log, job = load_running_job(conn, user, booking_id)
        has_reading = meter is not None
        with rule_errors_as(Conflict):
            resumed = resume_job(
                job, user["id"], resumed_at, meter if has_reading else job.last_meter_reading,
                has_reading=has_reading,
            )
        stuck_for = seconds(resumed.accumulated_stuck - job.accumulated_stuck)
        stuck_minutes = jobs_q.resume_job_log(
            conn, log["id"], stuck_for, resumed_at, resumed.last_meter_reading
        )
        details = {"state": "in_progress", "meter": meter, "stuck_seconds": stuck_for}
        log_action(conn, user, "jobs", booking_id, "update", details)
    return {
        "job_id": booking_id, "status": "in_progress",
        "resumed_at": resumed_at, "stuck_minutes": stuck_minutes,
    }


def complete_operator_job(conn, user, booking_id, data):
    ended_at = datetime.now(IST)
    with conn.transaction():
        booking, log, job = load_running_job(conn, user, booking_id)
        if data.confirmation_code != booking["job_code"]:
            raise BadRequest("The farmer's 4-digit code is not correct")
        with rule_errors_as(InvalidInput):
            job = end_job(
                job, user["id"], ended_at, data.meter_reading, data.actual_acres,
                data.photo_reference, data.confirmation_code,
            )
        jobs_q.complete_job_log(conn, log["id"], job, seconds(job.accumulated_stuck))
        jobs_q.set_booking_status(conn, booking_id, "done")

        by_hour = booking["billing_unit"] == "hour"
        bill = bills_q.insert_bill(
            conn,
            farmer_id=booking["farmer_id"],
            booking_id=booking_id,
            description=f"{booking['machine_type']} ({booking['machine_code']})",
            qty=job.billable_hours if by_hour else job.actual_acres,
            unit=booking["billing_unit"],
            rate=booking["rate"],
            discount=job.bill.discount_amount,
            amount=job.bill.total_amount,
        )

        meter_owner = booking["tractor_id"] or booking["machine_id"]
        for machine in bookings_q.lock_machines_for_update(conn, used_machines(booking)):
            meter = job.ending_meter if machine["id"] == meter_owner else 0
            jobs_q.add_engine_hours(conn, machine["id"], job.engine_hours, meter)
            refresh_availability(conn, machine["id"])

        farmer = bookings_q.get_active_farmer(conn, booking["farmer_id"])
        messages = []
        if farmer:
            text = f"काम पूरा हुआ। आपका बिल ₹{bill['amount']:,.2f} है।"
            text_en = f"Job done. Your bill is ₹{bill['amount']:,.2f}."
            messages.append(create_notification(
                conn, farmer["id"], farmer["phone"], "bill", text, text_en, booking_id
            ))
            if booking["machine_type"] == HARVESTER:
                messages.append(trigger_straw_reaper_suggestion(conn, booking_id))
        details = {
            "state": "done", "bill_id": bill["id"], "engine_hours": job.engine_hours,
            "stuck_seconds": seconds(job.accumulated_stuck), "billable_hours": job.billable_hours,
        }
        log_action(conn, user, "jobs", booking_id, "update", details)
    return {
        "job_id": booking_id, "status": "done", "ended_at": ended_at,
        "engine_hours": job.engine_hours, "billable_hours": job.billable_hours,
        "stuck_minutes": int(job.accumulated_stuck / timedelta(minutes=1)),
        "actual_acres": job.actual_acres, "bill": bill,
    }, messages
