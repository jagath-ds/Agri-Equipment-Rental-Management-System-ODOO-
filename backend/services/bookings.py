import secrets
from datetime import datetime, time, timedelta

from config import IST
from core.audit import log_action
from core.errors import BadRequest, Conflict, NotFound
from core.rbac import apply_scope
from queries import bookings as bookings_q
from queries import notifications as notifications_q
from queries.common import update_row
from schemas.booking import BookingCreate
from services.callbacks import close_callback, close_new_date_callback, lock_open_callback
from services.scheduling import (
    MIN_DURATION,
    WORK_END,
    WORK_START,
    ensure_ist,
    find_available_slots,
    find_candidate_resources,
    find_next_free_slot,
    lock_and_verify_resources,
    working_hours,
)
from services.sms_language import choose_sms_text

SMS_BOOKING_HOURS = 2


def check_times(start_at, end_at):
    start_at, end_at = ensure_ist(start_at), ensure_ist(end_at)
    if end_at <= start_at:
        raise BadRequest("end_at must be after start_at")
    if start_at <= datetime.now(IST):
        raise BadRequest("Choose a time in the future")
    opens_at, closes_at = working_hours(start_at.date())
    if start_at < opens_at or end_at > closes_at:
        raise BadRequest(
            f"Choose a time between {WORK_START:%H:%M} and {WORK_END:%H:%M} on one day"
        )
    if end_at - start_at < MIN_DURATION:
        raise BadRequest("Book at least 30 minutes")
    return start_at, end_at


def reserve(
    conn, machine_type_id, field_id, village_id, start_at, end_at, exclude_booking_id=None,
    preferred=(None, None, None),
):
    bookings_q.lock_day(conn, start_at.date())
    found = find_candidate_resources(
        conn, machine_type_id, village_id, start_at, end_at, exclude_booking_id, preferred
    )
    if found and lock_and_verify_resources(
        conn, *found, village_id, start_at, end_at, exclude_booking_id
    ):
        return found

    next_slot = find_next_free_slot(
        conn, machine_type_id, field_id, start_at, end_at - start_at, exclude_booking_id
    )
    raise Conflict("Slot already taken", next_free_slot=next_slot)


def find_booking(conn, access, booking_id):
    condition, values = apply_scope("bookings", access)
    booking = bookings_q.get_booking_detail(conn, booking_id, condition, values)
    if not booking:
        raise NotFound("Booking not found")
    return booking


def check_time(conn, field, machine_type_id, start_at, end_at, booking_id):
    start_at, end_at = check_times(start_at, end_at)
    found = find_candidate_resources(
        conn, machine_type_id, field["village_id"], start_at, end_at, booking_id
    )
    if found is None:
        next_slot = find_next_free_slot(
            conn, machine_type_id, field["id"], start_at, end_at - start_at, booking_id
        )
        return {"available": False, "next_free_slot": next_slot}
    machine_id, tractor_id, operator_id = found
    slot = {"machine_id": machine_id, "tractor_id": tractor_id, "operator_id": operator_id}
    return {"available": True, **name_slots(conn, [slot])[0]}


def name_slots(conn, slots):
    codes = bookings_q.get_machine_codes(conn)
    operators = {row["id"]: row for row in bookings_q.get_eligible_operators(conn)}
    return [
        {
            **slot,
            "machine_code": codes[slot["machine_id"]],
            "tractor_code": codes.get(slot["tractor_id"]),
            "operator_name": operators[slot["operator_id"]]["name"],
            "operator_name_hi": operators[slot["operator_id"]]["name_hi"],
        }
        for slot in slots
    ]


def hide_job_code(access, booking):
    if access.scope == "own" and booking["farmer_id"] != access.user["id"]:
        return {**booking, "job_code": None}
    return booking


def next_queue_no(conn, start_at):
    day_start = datetime.combine(start_at.date(), time.min, tzinfo=IST)
    return bookings_q.get_next_queue_no(conn, day_start, day_start + timedelta(days=1))


def notify_farmer(conn, booking, text_hi, text_en):
    notifications_q.insert_notification(
        conn, booking["farmer_id"], booking["id"], "confirm", text_hi, text_en
    )
    return choose_sms_text(conn, booking["farmer_id"], text_hi, text_en)


def save_sms_language(conn, user, farmer, lang):
    if lang is None or lang == farmer["preferred_lang"]:
        return
    update_row(conn, "users", farmer["id"], {"preferred_lang": lang})
    changes = {"preferred_lang": {"from": farmer["preferred_lang"], "to": lang}}
    log_action(conn, user, "users", farmer["id"], "update", changes)


def create_booking(conn, access, data):
    start_at, end_at = check_times(data.start_at, data.end_at)
    farmer_id = access.user["id"] if access.scope == "own" else data.farmer_id
    if farmer_id is None:
        raise BadRequest("Choose a farmer")

    with conn.transaction():
        if data.callback_id is not None:
            lock_open_callback(conn, access.user, data.callback_id)
        farmer = bookings_q.get_active_farmer(conn, farmer_id)
        if not farmer:
            raise NotFound("Farmer not found")
        field = bookings_q.get_field_by_id(conn, data.field_id)
        if not field or field["farmer_id"] != farmer_id:
            raise NotFound("Field not found for farmer")
        machine_type = bookings_q.get_machine_type(conn, data.machine_type_id)
        if not machine_type or machine_type["is_small_tool"]:
            raise BadRequest("Invalid machine type for slot booking")

        machine_id, tractor_id, operator_id = reserve(
            conn, machine_type["id"], field["id"], field["village_id"], start_at, end_at
        )
        queue_no = next_queue_no(conn, start_at)
        job_code = f"{secrets.randbelow(9000) + 1000}"
        booking = bookings_q.insert_booking(
            conn,
            farmer_id=farmer_id,
            field_id=field["id"],
            machine_type_id=machine_type["id"],
            machine_id=machine_id,
            tractor_id=tractor_id,
            operator_id=operator_id,
            crop=data.crop,
            start_at=start_at,
            end_at=end_at,
            rate=machine_type["rate"],
            group_discount_pct=farmer["group_discount_pct"],
            job_code=job_code,
            queue_no=queue_no,
            created_by=access.user["id"],
        )
        if data.callback_id is not None:
            close_callback(conn, access.user, data.callback_id, booking)

        save_sms_language(conn, access.user, farmer, data.preferred_lang)
        when = f"{start_at:%d-%m %H:%M}"
        text_hi = f"बुकिंग पक्की! क्यू #{queue_no}, कोड {job_code} ({when})"
        text_en = f"Booking confirmed! Queue #{queue_no}, Job Code {job_code} on {when}."
        sms_text = notify_farmer(conn, booking, text_hi, text_en)
        if booking["operator_id"]:
            tell_operator(conn, booking)
        details = {"machine_id": machine_id, "tractor_id": tractor_id, "queue_no": queue_no}
        log_action(conn, access.user, "bookings", booking["id"], "create", details)
    return booking, sms_text


def reschedule_booking(conn, access, booking_id, start_at, end_at):
    with conn.transaction():
        bookings_q.lock_booking(conn, booking_id)
        existing = find_booking(conn, access, booking_id)
        if existing["status"] != "booked":
            raise BadRequest("Only upcoming booked jobs can be rescheduled")
        start_at, end_at = check_times(start_at, end_at)

        resources = reserve(
            conn, existing["machine_type_id"], existing["field_id"], existing["village_id"],
            start_at, end_at, booking_id,
        )
        queue_no = existing["queue_no"]
        if start_at.date() != ensure_ist(existing["start_at"]).date():
            queue_no = next_queue_no(conn, start_at)
        notifications_q.settle_alerts(conn, booking_id, "reschedule")
        booking = bookings_q.update_booking_schedule(
            conn, booking_id, *resources, start_at, end_at, queue_no
        )

        close_new_date_callback(conn, access.user, booking)

        when = f"{start_at:%d-%m %H:%M}"
        text_hi = f"बुकिंग #{booking_id} का नया समय: {when}, क्यू #{queue_no}।"
        text_en = f"Booking #{booking_id} rescheduled to {when}. Queue #{queue_no}."
        sms_text = notify_farmer(conn, booking, text_hi, text_en)
        if existing["operator_id"] and existing["operator_id"] != resources[2]:
            tell_operator_removed(conn, existing)
        if booking["operator_id"]:
            tell_operator(conn, booking)
        details = {"rescheduled_to": start_at.isoformat(), "queue_no": queue_no}
        log_action(conn, access.user, "bookings", booking_id, "update", details)
    return booking, sms_text


def move_booking(conn, access, booking_id):
    with conn.transaction():
        bookings_q.lock_booking(conn, booking_id)
        existing = find_booking(conn, access, booking_id)
        start_at, end_at = ensure_ist(existing["start_at"]), ensure_ist(existing["end_at"])
        if existing["status"] != "booked" or end_at <= datetime.now(IST):
            raise BadRequest("Only upcoming booked jobs can be moved")

        current = (existing["machine_id"], existing["tractor_id"], existing["operator_id"])
        resources = reserve(
            conn, existing["machine_type_id"], existing["field_id"], existing["village_id"],
            start_at, end_at, booking_id, preferred=current,
        )
        if resources == current:
            raise BadRequest("The machine and the operator of this booking are already free")
        notifications_q.settle_alerts(conn, booking_id, "keep", ["repair"])
        booking = bookings_q.update_booking_schedule(
            conn, booking_id, *resources, start_at, end_at, existing["queue_no"]
        )

        machines = " + ".join(filter(None, (booking["machine_code"], booking["tractor_code"])))
        when = f"{start_at:%d-%m %H:%M}"
        text_hi = f"बुकिंग #{booking_id}: अब मशीन {machines}। समय वही: {when}।"
        text_en = (
            f"Booking #{booking_id} now has {machines} with {booking['operator_name']}. "
            f"Same time: {when}."
        )
        sms_text = notify_farmer(conn, booking, text_hi, text_en)
        if resources[2] != current[2]:
            if current[2]:
                tell_operator_removed(conn, existing)
            tell_operator(conn, booking)
        details = {"moved_from": current, "moved_to": resources}
        log_action(conn, access.user, "bookings", booking_id, "update", details)
    return booking, sms_text


def tell_operator(conn, booking):
    when = f"{ensure_ist(booking['start_at']):%d-%m %H:%M}"
    notifications_q.insert_notification(
        conn, booking["operator_id"], booking["id"], "change",
        f"आपको नया काम मिला: {booking['farmer_name']}, {booking['village_name']}, {when}",
        f"You have a new job: {booking['farmer_name']}, {booking['village_name']}, {when}",
    )


def tell_operator_removed(conn, booking):
    when = f"{ensure_ist(booking['start_at']):%d-%m %H:%M}"
    notifications_q.insert_notification(
        conn, booking["operator_id"], booking["id"], "change",
        f"बुकिंग #{booking['id']} ({when}) अब आपके काम में नहीं है।",
        f"Booking #{booking['id']} ({when}) is no longer assigned to you.",
    )


def cancel_booking(conn, access, booking_id):
    with conn.transaction():
        bookings_q.lock_booking(conn, booking_id)
        existing = find_booking(conn, access, booking_id)
        if existing["status"] != "booked":
            raise BadRequest(f"Cannot cancel booking with status '{existing['status']}'")
        notifications_q.settle_alerts(conn, booking_id, "cancel")
        booking = bookings_q.cancel_booking(conn, booking_id)
        close_new_date_callback(conn, access.user, booking)

        text_hi = f"बुकिंग #{booking_id} रद्द कर दी गई है।"
        text_en = f"Booking #{booking_id} has been cancelled."
        sms_text = notify_farmer(conn, booking, text_hi, text_en)
        if booking["operator_id"]:
            tell_operator_removed(conn, booking)
        log_action(conn, access.user, "bookings", booking_id, "update", {"status": "cancelled"})
    return booking, sms_text


def book_first_free_slot(conn, access, field_id, machine_type_id, day):
    for slot in find_available_slots(conn, machine_type_id, field_id, day, SMS_BOOKING_HOURS):
        data = BookingCreate(
            farmer_id=access.user["id"],
            field_id=field_id,
            machine_type_id=machine_type_id,
            start_at=slot["start_at"],
            end_at=slot["end_at"],
        )
        try:
            _, sms_text = create_booking(conn, access, data)
            return sms_text
        except Conflict:
            continue
    return None
