"""Breakdown, repair, availability, and service orchestration."""

from dataclasses import replace
from datetime import datetime

from member3.business_logic.machine_maintenance import (
    RepairRecord,
    availability_status_for_counts,
    complete_repair as validate_repair_completion,
    complete_service as validate_service_completion,
    create_machine_maintenance,
    record_engine_hours,
    report_breakdown as validate_breakdown,
    start_service as validate_service_start,
)

from backend.repositories.member3 import audit, maintenance as maintenance_repo
from backend.services.member3.errors import Conflict, InvalidInput, NotFound


def _maintenance_state(row, active_job_count=0):
    return create_machine_maintenance(
        row["id"],
        row["engine_hours"],
        row["service_interval_hours"],
        row["service_due_at_hours"],
        active_job_count,
    )


def _sync_availability(conn, machine_row):
    open_repairs = maintenance_repo.count_open_repairs(conn, machine_row["id"])
    active_jobs = maintenance_repo.count_active_jobs(conn, machine_row["id"])
    open_services = maintenance_repo.count_open_services(conn, machine_row["id"])
    state = _maintenance_state(machine_row, active_jobs)
    availability = availability_status_for_counts(
        state.service_status,
        open_repairs - open_services,
        active_jobs,
        open_services,
    )
    db_status = "in_repair" if availability in {"in_repair", "in_service", "service_due"} else availability
    maintenance_repo.set_machine_status(conn, machine_row["id"], db_status)
    return availability


def refresh_machine_availability(conn, machine_id: int):
    """Recompute shared machine status inside the caller's transaction."""
    machine = maintenance_repo.lock_machine(conn, machine_id)
    if machine is None:
        raise NotFound("Machine was not found")
    return _sync_availability(conn, machine)


def list_machines(conn):
    return maintenance_repo.list_machines(conn)


def list_repairs(conn):
    return maintenance_repo.list_repairs(conn)


def report_machine_breakdown(
    conn,
    machine_id: int,
    description: str,
    actor_id: int,
    reported_at: datetime,
    related_booking_id: int | None = None,
):
    with conn.transaction():
        if related_booking_id is not None:
            booking = maintenance_repo.booking_machine(conn, related_booking_id)
            if booking is None:
                raise NotFound("Related booking was not found")
            if booking["machine_id"] != machine_id:
                raise Conflict("Related booking and machine do not match")
        machine = maintenance_repo.lock_machine(conn, machine_id)
        if machine is None:
            raise NotFound("Machine was not found")
        state = _maintenance_state(machine, maintenance_repo.count_active_jobs(conn, machine_id))
        try:
            validate_breakdown(state, "pending", description, reported_at, related_booking_id)
        except (ValueError, TypeError) as exc:
            raise InvalidInput(str(exc)) from exc
        row = maintenance_repo.insert_breakdown_for_booking(
            conn,
            machine_id,
            related_booking_id,
            description.strip(),
            actor_id,
            reported_at,
        )
        if row is None:
            raise Conflict("Breakdown could not be recorded")
        maintenance_repo.set_machine_status(conn, machine_id, "in_repair")
        affected = maintenance_repo.affected_bookings(conn, machine_id)
        audit.write_audit(conn, actor_id, "repairs", row["id"], "create", {
            "machine_id": machine_id,
            "booking_id": related_booking_id,
            "state": "open",
        })
        return {"repair": row, "availability_status": "in_repair", "affected_bookings": affected}


def complete_machine_repair(conn, machine_id: int, repair_id: int, completed_at: datetime, details: str, cost, actor_id: int):
    with conn.transaction():
        machine = maintenance_repo.lock_machine(conn, machine_id)
        if machine is None:
            raise NotFound("Machine was not found")
        repair = maintenance_repo.lock_repair(conn, machine_id, repair_id)
        if repair is None:
            raise NotFound("Repair was not found")
        if repair["type"] != "breakdown":
            raise Conflict("This record is not a breakdown repair")
        state = _maintenance_state(machine, maintenance_repo.count_active_jobs(conn, machine_id))
        record = RepairRecord(
            repair_id=repair["id"],
            machine_id=machine_id,
            description=repair["issue"],
            reported_at=repair["created_at"],
            related_job_id=repair["related_booking_id"],
            completed_at=repair["completed_at"],
            completion_details=repair["completion_details"],
            cost=repair["cost"],
        )
        state = replace(state, repairs=(record,))
        try:
            completed_state = validate_repair_completion(state, repair_id, completed_at, details, cost)
        except (ValueError, TypeError) as exc:
            raise Conflict(str(exc)) from exc
        updated = maintenance_repo.complete_repair_row(conn, repair_id, completed_state.repairs[0].cost, completed_at, details.strip())
        if updated is None:
            raise Conflict("Repair was already completed")
        availability = _sync_availability(conn, machine)
        audit.write_audit(conn, actor_id, "repairs", repair_id, "update", {
            "state": "done",
            "cost": str(completed_state.repairs[0].cost),
            "availability_status": availability,
        })
        return {"repair": updated, "availability_status": availability}


def start_machine_service(conn, machine_id: int, started_at: datetime, actor_id: int):
    with conn.transaction():
        machine = maintenance_repo.lock_machine(conn, machine_id)
        if machine is None:
            raise NotFound("Machine was not found")
        state = _maintenance_state(machine, maintenance_repo.count_active_jobs(conn, machine_id))
        if maintenance_repo.count_open_services(conn, machine_id):
            raise Conflict("A service is already in progress")
        try:
            validate_service_start(state, "pending-service", started_at)
        except (ValueError, TypeError) as exc:
            raise Conflict(str(exc)) from exc
        row = maintenance_repo.start_service_row(conn, machine_id, "Scheduled machine servicing", actor_id)
        if row is None:
            raise Conflict("Service could not be started")
        maintenance_repo.set_machine_status(conn, machine_id, "in_repair")
        audit.write_audit(conn, actor_id, "repairs", row["id"], "create", {"type": "service", "state": "open"})
        return {"service": row, "availability_status": "in_service"}


def complete_machine_service(conn, machine_id: int, service_id: int, completed_at: datetime, details: str, cost, actor_id: int):
    with conn.transaction():
        machine = maintenance_repo.lock_machine(conn, machine_id)
        if machine is None:
            raise NotFound("Machine was not found")
        service = maintenance_repo.lock_repair(conn, machine_id, service_id)
        if service is None:
            raise NotFound("Service record was not found")
        if service["type"] != "service":
            raise Conflict("This record is not a service")
        state = _maintenance_state(machine, maintenance_repo.count_active_jobs(conn, machine_id))
        service_state = validate_service_start(state, service_id, service["created_at"])
        try:
            completed_state = validate_service_completion(service_state, service_id, completed_at, details, cost)
        except (ValueError, TypeError) as exc:
            raise Conflict(str(exc)) from exc
        updated = maintenance_repo.complete_repair_row(
            conn,
            service_id,
            completed_state.services[0].cost,
            completed_at,
            details.strip(),
        )
        if updated is None:
            raise Conflict("Service was already completed")
        due = maintenance_repo.set_next_service_due(conn, machine_id, machine["service_interval_hours"])
        refreshed = dict(machine)
        refreshed["service_due_at_hours"] = due["service_due_at_hours"]
        availability = _sync_availability(conn, refreshed)
        audit.write_audit(conn, actor_id, "repairs", service_id, "update", {
            "type": "service",
            "state": "done",
            "next_service_due_at_hours": str(due["service_due_at_hours"]),
            "availability_status": availability,
        })
        return {"service": updated, "next_service_due_at_hours": due["service_due_at_hours"], "availability_status": availability}


def update_machine_hours_from_reading(conn, machine_id: int, reading):
    with conn.transaction():
        machine = maintenance_repo.lock_machine(conn, machine_id)
        if machine is None:
            raise NotFound("Machine was not found")
        try:
            updated_state = record_engine_hours(_maintenance_state(machine), reading)
        except (ValueError, TypeError) as exc:
            raise InvalidInput(str(exc)) from exc
        updated = maintenance_repo.update_engine_hours(conn, machine_id, updated_state.engine_hours)
        if updated is None:
            raise NotFound("Machine was not found")
        availability = _sync_availability(conn, {**machine, "engine_hours": updated_state.engine_hours})
        return {"machine": updated, "service_status": updated_state.service_status, "availability_status": availability}
