from datetime import datetime

from config import IST
from core.audit import log_action
from core.errors import Conflict, InvalidInput, NotFound, rule_errors_as
from queries import bookings as bookings_q
from queries import diesel as diesel_q
from rules.diesel import record_diesel
from services.jobs import used_machines


def list_diesel_entries(conn, operator_id):
    return diesel_q.list_diesel(conn, operator_id)


def create_diesel_entry(conn, user, operator_id, data):
    recorded_at = data.recorded_at or datetime.now(IST)
    with rule_errors_as(InvalidInput):
        entry = record_diesel(
            data.machine_id, data.litres, data.cost, recorded_at, data.booking_id
        )
    if data.booking_id is not None:
        booking = bookings_q.get_booking_detail(conn, data.booking_id)
        if booking is None or operator_id not in (None, booking["operator_id"]):
            raise NotFound("Job not found")
        if data.machine_id not in used_machines(booking):
            raise Conflict("This machine was not used in that job")

    with conn.transaction():
        row = diesel_q.insert_diesel(conn, entry, user["id"])
        details = {"machine_id": entry.machine_id, "litres": entry.litres, "cost": entry.cost}
        log_action(conn, user, "diesel", row["id"], "create", details)
    return row
