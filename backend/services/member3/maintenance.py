"""Breakdown, repair, availability, and service orchestration."""

from dataclasses import replace
from datetime import datetime
from decimal import Decimal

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

from backend.repositories.member3 import maintenance as maintenance_repo
from backend.services.member3.audit_adapter import log_member3_action
from backend.services.member3.errors import Conflict, Forbidden, InvalidInput, NotFound
from backend.services.member3.notifications import notify_breakdown


def booking_involves_machine(booking, machine_id: int) -> bool:
    return machine_id in {booking["machine_id"], booking["tractor_id"]}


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


def list_own_repairs(conn, reporter_id: int):
    return maintenance_repo.list_own_repairs(conn, reporter_id)


def list_repairs_for_scope(conn, *, reporter_id: int | None = None):
    return maintenance_repo.list_own_repairs(conn, reporter_id) if reporter_id is not None else maintenance_repo.list_repairs(conn)


def report_machine_breakdown(
    conn,
    machine_id: int,
    description: str,
    actor_id: int,
    reported_at: datetime,
    related_booking_id: int | None = None,
    *,
    audit_logger=None,
    notification_hook=None,
    allowed_operator_id=None,
    estimated_cost=0,
):
    with conn.transaction():
        if related_booking_id is not None:
            booking = maintenance_repo.booking_machine(conn, related_booking_id)
            if booking is None:
                raise NotFound("Related booking was not found")
            if not booking_involves_machine(booking, machine_id):
                raise Conflict("Related booking and machine/tractor do not match")
            if allowed_operator_id is not None and booking["operator_id"] != allowed_operator_id:
                raise Forbidden("Related booking is outside the signed-in operator's scope")
        machine = maintenance_repo.lock_machine(conn, machine_id)
        if machine is None:
            raise NotFound("Machine was not found")
        state = _maintenance_state(machine, maintenance_repo.count_active_jobs(conn, machine_id))
        try:
            validate_breakdown(state, "pending", description, reported_at, related_booking_id)
            breakdown_cost = Decimal(str(estimated_cost))
            if not breakdown_cost.is_finite() or breakdown_cost < 0:
                raise ValueError("cost must be finite and non-negative")
        except (ValueError, TypeError, ArithmeticError) as exc:
            raise InvalidInput(str(exc)) from exc
        row = maintenance_repo.insert_breakdown_for_booking(
            conn,
            machine_id,
            related_booking_id,
            description.strip(),
            actor_id,
            reported_at,
            breakdown_cost,
        )
        if row is None:
            raise Conflict("Breakdown could not be recorded")
        maintenance_repo.set_machine_status(conn, machine_id, "in_repair")
        affected = maintenance_repo.affected_bookings(conn, machine_id)
        notified_count = notify_breakdown(conn, machine_id, notification_hook) if notification_hook else 0
        log_member3_action(conn, actor_id, "repairs", row["id"], "create", {
            "machine_id": machine_id,
            "booking_id": related_booking_id,
            "state": "open",
        }, shared_log_action=audit_logger)
        return {"repair": row, "availability_status": "in_repair", "affected_bookings": affected, "notified_count": notified_count}


def complete_machine_repair(conn, machine_id: int | None, repair_id: int, completed_at: datetime, details: str, cost, actor_id: int, *, allowed_reporter_id=None, audit_logger=None):
    with conn.transaction():
        if machine_id is None:
            found = maintenance_repo.repair_machine(conn, repair_id)
            if found is None:
                raise NotFound("Repair was not found")
            machine_id = found["machine_id"]
        machine = maintenance_repo.lock_machine(conn, machine_id)
        if machine is None:
            raise NotFound("Machine was not found")
        repair = maintenance_repo.lock_repair(conn, machine_id, repair_id)
        if repair is None:
            raise NotFound("Repair was not found")
        if repair["type"] != "breakdown":
            raise Conflict("This record is not a breakdown repair")
        if allowed_reporter_id is not None and repair["reported_by"] != allowed_reporter_id:
            raise Forbidden("Repair is outside the signed-in operator's scope")
        cost = repair["cost"] if cost is None else cost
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
        log_member3_action(conn, actor_id, "repairs", repair_id, "update", {
            "state": "done",
            "cost": str(completed_state.repairs[0].cost),
            "availability_status": availability,
        }, shared_log_action=audit_logger)
        return {"repair": updated, "availability_status": availability}


def start_machine_service(conn, machine_id: int, started_at: datetime, actor_id: int, details: str = "Scheduled machine servicing", cost=0, *, audit_logger=None):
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
        try:
            service_cost = Decimal(str(cost))
            if not service_cost.is_finite() or service_cost < 0:
                raise ValueError("cost must be finite and non-negative")
        except (ValueError, TypeError, ArithmeticError) as exc:
            raise InvalidInput(str(exc)) from exc
        row = maintenance_repo.start_service_row(conn, machine_id, details, actor_id, service_cost)
        if row is None:
            raise Conflict("Service could not be started")
        maintenance_repo.set_machine_status(conn, machine_id, "in_repair")
        log_member3_action(conn, actor_id, "repairs", row["id"], "create", {"type": "service", "state": "open"}, shared_log_action=audit_logger)
        return {"service": row, "availability_status": "in_service"}


def complete_machine_service(conn, machine_id: int | None, service_id: int, completed_at: datetime, details: str, cost, actor_id: int, *, allowed_reporter_id=None, audit_logger=None):
    with conn.transaction():
        if machine_id is None:
            found = maintenance_repo.repair_machine(conn, service_id)
            if found is None:
                raise NotFound("Service record was not found")
            machine_id = found["machine_id"]
        machine = maintenance_repo.lock_machine(conn, machine_id)
        if machine is None:
            raise NotFound("Machine was not found")
        service = maintenance_repo.lock_repair(conn, machine_id, service_id)
        if service is None:
            raise NotFound("Service record was not found")
        if service["type"] != "service":
            raise Conflict("This record is not a service")
        if allowed_reporter_id is not None and service["reported_by"] != allowed_reporter_id:
            raise Forbidden("Service record is outside the signed-in operator's scope")
        cost = service["cost"] if cost is None else cost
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
        log_member3_action(conn, actor_id, "repairs", service_id, "update", {
            "type": "service",
            "state": "done",
            "next_service_due_at_hours": str(due["service_due_at_hours"]),
            "availability_status": availability,
        }, shared_log_action=audit_logger)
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
