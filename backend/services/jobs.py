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
from services.notifications import create_notification, tell_office, trigger_straw_reaper_suggestion
from services.photos import remove_photo, save_photo
from services.callbacks import add_callback
from services.repairs import open_breakdown, refresh_availability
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
            raise Conflict(
                "The machine for this job is in repair or in use. Ask the office to move the job."
            )
        if bookings_q.lock_operator_for_update(conn, user["id"]) is None:
            raise Conflict("You are marked as on leave")
        if jobs_q.has_running_job(conn, user["id"]):
            raise Conflict("End your running job first")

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


def choose_broken_machine(job, machine_id):
    machine_ids = used_machines(job)
    if machine_id is None and len(machine_ids) == 1:
        return machine_ids[0]
    if machine_id not in machine_ids:
        raise InvalidInput("Choose which machine of this job broke down")
    return machine_id


def pause_operator_job(conn, user, booking_id, data):
    paused_at = datetime.now(IST)
    repair, messages = None, []
    with conn.transaction():
        if data.reason == "breakdown":
            broken_id = choose_broken_machine(
                get_job(conn, booking_id, user["id"]), data.machine_id
            )
            repairs_q.lock_affected_bookings(conn, broken_id)
        booking, log, job = load_running_job(conn, user, booking_id)
        has_reading = data.meter_reading is not None
        meter = data.meter_reading if has_reading else job.last_meter_reading
        with rule_errors_as(Conflict):
            job = pause_job(
                job, user["id"], paused_at, meter, data.reason, has_reading=has_reading
            )
        jobs_q.pause_job_log(conn, log["id"], job)
        details = {"state": "paused", "reason": data.reason, "meter": job.paused_meter}
        log_action(conn, user, "jobs", booking_id, "update", details)

        if data.reason == "breakdown":
            machine = repairs_q.lock_machine(conn, broken_id)
            if not repairs_q.count_open_work(conn, broken_id)["breakdowns"]:
                issue = (data.issue or "").strip() or f"Stopped during job #{booking_id}"
                repair, messages = open_breakdown(
                    conn, user, machine, booking_id, issue, 0, paused_at
                )
    return {
        "job_id": booking_id, "status": "paused", "paused_at": paused_at, "reason": data.reason,
        "repair_id": repair["id"] if repair else None,
    }, messages


def resume_operator_job(conn, user, booking_id, meter=None):
    resumed_at = datetime.now(IST)
    with conn.transaction():
        booking, log, job = load_running_job(conn, user, booking_id)
        machines = bookings_q.lock_machines_for_update(conn, used_machines(booking))
        if any(machine["status"] == "in_repair" for machine in machines):
            raise Conflict(
                "The machine is in repair. Wait until the office marks it done, "
                "or end the job with the work finished so far."
            )
        has_reading = meter is not None
        skip_clock_wait = job.pause_reason == "breakdown" and job.paused_meter is None
        with rule_errors_as(Conflict):
            resumed = resume_job(
                job, user["id"], resumed_at, meter if has_reading else job.last_meter_reading,
                has_reading=has_reading,
            )
        if skip_clock_wait:
            stuck_for = Decimal("0")
        else:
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


def add_job_photo(conn, user, booking_id, content):
    name = save_photo(content)
    try:
        with conn.transaction():
            _, log, _ = load_running_job(conn, user, booking_id)
            jobs_q.set_photo(conn, log["id"], name)
            log_action(conn, user, "jobs", booking_id, "update", {"photo": name})
    except Exception:
        remove_photo(name)
        raise
    remove_photo(log["photo_path"])
    return {"job_id": booking_id, "has_photo": True}


def tell_office_if_service_due(conn, machine_id):
    machine = repairs_q.lock_machine(conn, machine_id)
    open_work = repairs_q.count_open_work(conn, machine_id)
    if open_work["breakdowns"] or open_work["services"]:
        return
    tell_office(
        conn, "service",
        f"मशीन {machine['code']} की सर्विस का समय हो गया। सर्विस तक यह बुक नहीं होगी।",
        f"Machine {machine['code']} is due for service. It cannot work until it is serviced.",
    )


def complete_operator_job(conn, user, booking_id, data):
    ended_at = datetime.now(IST)
    with conn.transaction():
        booking, log, job = load_running_job(conn, user, booking_id)
        if data.confirmation_code != booking["job_code"]:
            raise BadRequest("The farmer's 4-digit code is not correct")
        if job.pause_reason == "breakdown" and job.paused_meter is None:
            # Breakdown stopped by office (or without a meter reading): don't deduct overnight repair wait.
            job = replace(job, paused_at=ended_at)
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
            if refresh_availability(conn, machine["id"]) == "in_repair":
                tell_office_if_service_due(conn, machine["id"])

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
            acres_left = booking["field_acres"] - job.actual_acres
            if log["pause_reason"] == "breakdown" and acres_left > 0:
                note = f"Breakdown stopped job #{booking_id}. {acres_left} acres left to book."
                add_callback(conn, farmer, farmer["phone"], note, user)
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
