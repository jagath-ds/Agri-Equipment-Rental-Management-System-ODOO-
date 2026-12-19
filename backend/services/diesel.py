from core.audit import log_action
from core.errors import BadRequest, Conflict, InvalidInput, NotFound, rule_errors_as
from queries import bookings as bookings_q
from queries import diesel as diesel_q
from queries import master_data as master_data_q
from rules.diesel import record_diesel
from services.entry_times import choose_entry_time
from services.jobs import used_machines


def list_diesel_entries(conn, operator_id):
    return diesel_q.list_diesel(conn, operator_id)


def create_diesel_entry(conn, user, operator_id, data):
    recorded_at = choose_entry_time(data.recorded_at, operator_id is not None)
    with rule_errors_as(InvalidInput):
        entry = record_diesel(
            data.machine_id, data.litres, data.cost, recorded_at, data.booking_id
        )
    machine = master_data_q.find_machine(conn, data.machine_id)
    if machine and machine["is_tool"]:
        raise BadRequest("Small tools do not use diesel")
    if data.booking_id is not None:
        booking = bookings_q.get_booking_detail(conn, data.booking_id)
        if booking is None or operator_id not in (None, booking["operator_id"]):
            raise NotFound("Job not found")
        if booking["status"] == "cancelled":
            raise BadRequest("Cannot log diesel for a cancelled booking")
        if data.machine_id not in used_machines(booking):
            raise Conflict("This machine was not used in that job")

    with conn.transaction():
        row = diesel_q.insert_diesel(conn, entry, user["id"])
        details = {"machine_id": entry.machine_id, "litres": entry.litres, "cost": entry.cost}
        log_action(conn, user, "diesel", row["id"], "create", details)
    return row
