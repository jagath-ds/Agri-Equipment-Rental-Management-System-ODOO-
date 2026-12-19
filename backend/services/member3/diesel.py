"""Diesel write orchestration; reporting remains owned by the shared backend."""

from backend.repositories.member3 import diesel as diesel_repo
from backend.services.member3.audit_adapter import log_member3_action
from backend.services.member3.errors import Conflict, Forbidden, InvalidInput, NotFound
from member3.business_logic.diesel import record_diesel


def create_diesel_entry(conn, *, machine_id, litres, cost, recorded_at, actor_id, booking_id=None, allowed_operator_id=None, audit_logger=None):
    try:
        entry = record_diesel(machine_id, litres, cost, recorded_at, booking_id)
    except (ValueError, TypeError) as exc:
        raise InvalidInput(str(exc)) from exc
    with conn.transaction():
        if booking_id is not None:
            booking = diesel_repo.lock_booking_machine(conn, booking_id)
            if booking is None:
                raise NotFound("Booking was not found")
            if entry.machine_id not in {booking["machine_id"], booking["tractor_id"]}:
                raise Conflict("Diesel booking and machine do not match")
            if allowed_operator_id is not None and booking["operator_id"] != allowed_operator_id:
                raise Forbidden("Booking is not assigned to the signed-in operator")
        row = diesel_repo.insert_diesel_entry(conn, entry, actor_id)
        if row is None:
            raise Conflict("Diesel entry could not be recorded")
        log_member3_action(conn, actor_id, "diesel", row["id"], "create", {
            "machine_id": entry.machine_id,
            "booking_id": entry.booking_id,
            "litres": str(entry.litres),
            "cost": str(entry.cost),
        }, shared_log_action=audit_logger)
        return row


def list_machine_diesel(conn, machine_id: int):
    return diesel_repo.list_machine_diesel(conn, machine_id)


def list_diesel_entries(conn, operator_id: int | None = None):
    return diesel_repo.list_own_diesel(conn, operator_id) if operator_id is not None else diesel_repo.list_all_diesel(conn)
