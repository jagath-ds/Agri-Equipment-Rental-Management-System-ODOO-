from core.audit import log_action
from core.errors import Conflict, NotFound
from core.rbac import apply_scope, require_access
from queries import callbacks as callbacks_q
from queries.common import insert_row


NEW_DATE_NOTE = "Wants a new date for booking #{}"


def add_callback(conn, farmer, phone, note, user=None):
    farmer_id = farmer["id"] if farmer else None
    callback_id = insert_row(
        conn, "callbacks", {"phone": phone, "farmer_id": farmer_id, "note": note}
    )
    if farmer:
        log_action(conn, user or farmer, "callbacks", callback_id, "create", {"note": note})


def ask_for_new_date(conn, farmer, booking_id):
    note = NEW_DATE_NOTE.format(booking_id)
    if not callbacks_q.has_open_callback(conn, farmer["id"], note):
        add_callback(conn, farmer, farmer["phone"], note)


def close_new_date_callback(conn, user, booking):
    note = NEW_DATE_NOTE.format(booking["id"])
    for callback_id in callbacks_q.find_open_by_note(conn, booking["farmer_id"], note):
        close_callback(conn, user, callback_id, booking)


def lock_open_callback(conn, user, callback_id):
    access = require_access(conn, user, "callbacks", "update")
    condition, values = apply_scope("callbacks", access)
    callback = callbacks_q.lock_callback(conn, callback_id, condition, values)
    if callback is None:
        raise NotFound("Callback not found")
    if callback["status"] != "open":
        raise Conflict("This callback is already closed")
    return callback


def close_callback(conn, user, callback_id, booking):
    callbacks_q.close_with_booking(conn, callback_id, booking["id"], booking["farmer_id"])
    details = {"action": "booked", "status": "done", "booking_id": booking["id"]}
    log_action(conn, user, "callbacks", callback_id, "update", details)
