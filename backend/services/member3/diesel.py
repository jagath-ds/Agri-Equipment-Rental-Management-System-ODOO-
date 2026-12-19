"""Diesel write orchestration; reporting remains owned by the shared backend."""

from backend.repositories.member3 import audit, diesel as diesel_repo
from backend.services.member3.errors import Conflict, InvalidInput, NotFound
from member3.business_logic.diesel import record_diesel


def create_diesel_entry(conn, *, machine_id, litres, cost, recorded_at, actor_id, booking_id=None):
    try:
        entry = record_diesel(machine_id, litres, cost, recorded_at, booking_id)
    except (ValueError, TypeError) as exc:
        raise InvalidInput(str(exc)) from exc
    with conn.transaction():
        if booking_id is not None:
            booking = diesel_repo.lock_booking_machine(conn, booking_id)
            if booking is None:
                raise NotFound("Booking was not found")
            if booking["machine_id"] != entry.machine_id:
                raise Conflict("Diesel booking and machine do not match")
        row = diesel_repo.insert_diesel_entry(conn, entry, actor_id)
        if row is None:
            raise Conflict("Diesel entry could not be recorded")
        audit.write_audit(conn, actor_id, "diesel", row["id"], "create", {
            "machine_id": entry.machine_id,
            "booking_id": entry.booking_id,
            "litres": str(entry.litres),
            "cost": str(entry.cost),
        })
        return row


def list_machine_diesel(conn, machine_id: int):
    return diesel_repo.list_machine_diesel(conn, machine_id)
