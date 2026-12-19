from core.audit import log_action
from core.errors import Conflict
from queries import bookings as bookings_q
from queries import notifications as notifications_q
from services.bookings import tell_operator
from services.notifications import tell_office
from services.scheduling import TRAVEL_GAP, ensure_ist, pick_operator


def find_replacement(conn, job):
    start_at, end_at = ensure_ist(job["start_at"]), ensure_ist(job["end_at"])
    bookings = bookings_q.get_active_bookings_in_window(
        conn, start_at - TRAVEL_GAP, end_at + TRAVEL_GAP, job["id"]
    )
    operators = bookings_q.get_eligible_operators(conn)
    return pick_operator(operators, bookings, job["village_id"], start_at, end_at)


def tell_farmer(conn, booking):
    name_hi = booking["operator_name_hi"] or booking["operator_name"]
    notifications_q.insert_notification(
        conn, booking["farmer_id"], booking["id"], "change",
        f"बुकिंग #{booking['id']} का ऑपरेटर अब {name_hi} है। समय वही है।",
        f"Booking #{booking['id']} now has operator {booking['operator_name']}. Same time.",
    )


def take_off_duty(conn, operator, save, actor=None):
    with conn.transaction():
        jobs = bookings_q.lock_operator_bookings(conn, operator["id"])
        if any(job["status"] == "in_progress" for job in jobs):
            raise Conflict("This operator is in the middle of a job. End that job first.")
        locked_days = sorted({ensure_ist(job["start_at"]).date() for job in jobs})
        for day in locked_days:
            bookings_q.lock_day(conn, day)
        save()

        # Re-check in case a concurrent booking landed on an unlocked day before save() took the user lock.
        seen_ids = {job["id"] for job in jobs}
        extra_jobs = [
            job for job in bookings_q.lock_operator_bookings(conn, operator["id"])
            if job["id"] not in seen_ids
        ]
        if any(job["status"] == "in_progress" for job in extra_jobs):
            raise Conflict("This operator is in the middle of a job. End that job first.")

        locked_day_set = set(locked_days)
        left = []
        moved = 0
        for job in [*jobs, *extra_jobs]:
            day = ensure_ist(job["start_at"]).date()
            if day not in locked_day_set and not bookings_q.try_lock_day(conn, day):
                left.append(job["id"])
                continue
            locked_day_set.add(day)
            new_operator_id = find_replacement(conn, job)
            if new_operator_id is None:
                left.append(job["id"])
                continue
            booking = bookings_q.set_operator(conn, job["id"], new_operator_id)
            tell_farmer(conn, booking)
            tell_operator(conn, booking)
            log_action(
                conn, actor or operator, "bookings", job["id"], "update",
                {"operator_id": new_operator_id, "reason": "operator_off_duty"},
            )
            moved += 1
        if left:
            numbers = ", ".join(f"#{booking_id}" for booking_id in left)
            tell_office(
                conn, "change",
                f"{operator['name']} छुट्टी पर है। इन बुकिंग के लिए ऑपरेटर नहीं मिला: {numbers}",
                f"{operator['name']} is off duty. No free operator for bookings {numbers}.",
            )
    return {"moved_jobs": moved, "jobs_left": len(left), "left_booking_ids": left}
