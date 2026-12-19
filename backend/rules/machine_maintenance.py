"""Persistence-free breakdown, repair, servicing, and availability rules."""

from dataclasses import dataclass, replace
from datetime import datetime
from decimal import Decimal
from typing import Literal


ZERO = Decimal("0")
WARNING_HOURS = Decimal("10")
ServiceStatus = Literal["not_configured", "ok", "warning", "due", "overdue"]


def availability_status_for_counts(
    service_status: ServiceStatus,
    unresolved_repairs: int,
    active_jobs: int,
    active_services: int = 0,
) -> str:
    """Shared availability decision for an in-memory state or DB row counts."""
    if unresolved_repairs > 0:
        return "in_repair"
    if active_services > 0:
        return "in_service"
    if active_jobs > 0:
        return "busy"
    if service_status in {"due", "overdue"}:
        return "service_due"
    return "available"


def _decimal(value: Decimal | int | str, name: str) -> Decimal:
    if isinstance(value, (bool, float)):
        raise TypeError(f"{name} must be Decimal, int, or decimal string")
    try:
        result = value if isinstance(value, Decimal) else Decimal(value)
    except (ValueError, TypeError, ArithmeticError) as exc:
        raise ValueError(f"{name} must be a valid decimal number") from exc
    if not result.is_finite():
        raise ValueError(f"{name} must be finite")
    return result


def _nonnegative(value: Decimal | int | str, name: str) -> Decimal:
    result = _decimal(value, name)
    if result < ZERO:
        raise ValueError(f"{name} cannot be negative")
    return result


def _aware(value: datetime, name: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware")
    return value


def _id(value: int | str, name: str) -> int | str:
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValueError(f"{name} must be an integer or non-empty string")
    if (isinstance(value, int) and value <= 0) or (isinstance(value, str) and not value.strip()):
        raise ValueError(f"{name} must be positive or non-empty")
    return value


@dataclass(frozen=True)
class RepairRecord:
    repair_id: int | str
    machine_id: int | str
    description: str
    reported_at: datetime
    related_job_id: int | str | None = None
    completed_at: datetime | None = None
    completion_details: str | None = None
    cost: Decimal = ZERO

    @property
    def is_open(self) -> bool:
        return self.completed_at is None


@dataclass(frozen=True)
class ServiceRecord:
    service_id: int | str
    started_at: datetime
    completed_at: datetime | None = None
    details: str | None = None
    cost: Decimal = ZERO

    @property
    def is_open(self) -> bool:
        return self.completed_at is None


@dataclass(frozen=True)
class MachineMaintenance:
    machine_id: int | str
    engine_hours: Decimal
    service_interval_hours: Decimal | None
    service_due_at_hours: Decimal | None
    active_job_count: int = 0
    repairs: tuple[RepairRecord, ...] = ()
    services: tuple[ServiceRecord, ...] = ()

    @property
    def service_status(self) -> ServiceStatus:
        due = self.service_due_at_hours
        if due is None:
            return "not_configured"
        if self.engine_hours > due:
            return "overdue"
        if self.engine_hours == due:
            return "due"
        if due - self.engine_hours <= WARNING_HOURS:
            return "warning"
        return "ok"

    @property
    def has_unresolved_repairs(self) -> bool:
        return any(repair.is_open for repair in self.repairs)

    @property
    def has_active_service(self) -> bool:
        return any(service.is_open for service in self.services)

    @property
    def availability_status(self) -> str:
        return availability_status_for_counts(
            self.service_status,
            sum(repair.is_open for repair in self.repairs),
            self.active_job_count,
            sum(service.is_open for service in self.services),
        )

    @property
    def is_available_for_booking(self) -> bool:
        return self.availability_status == "available"


def create_machine_maintenance(
    machine_id: int | str,
    engine_hours: Decimal | int | str = ZERO,
    service_interval_hours: Decimal | int | str | None = None,
    service_due_at_hours: Decimal | int | str | None = None,
    active_job_count: int = 0,
) -> MachineMaintenance:
    current = _nonnegative(engine_hours, "engine_hours")
    interval = None if service_interval_hours is None else _decimal(service_interval_hours, "service_interval_hours")
    due = None if service_due_at_hours is None else _nonnegative(service_due_at_hours, "service_due_at_hours")
    if interval is not None and interval <= ZERO:
        raise ValueError("service_interval_hours must be greater than zero")
    if (interval is None) != (due is None):
        raise ValueError("service interval and service due threshold must be configured together")
    if isinstance(active_job_count, bool) or not isinstance(active_job_count, int) or active_job_count < 0:
        raise ValueError("active_job_count must be a non-negative integer")
    return MachineMaintenance(_id(machine_id, "machine_id"), current, interval, due, active_job_count)


def record_engine_hours(
    machine: MachineMaintenance,
    engine_hours_reading: Decimal | int | str,
) -> MachineMaintenance:
    reading = _nonnegative(engine_hours_reading, "engine_hours_reading")
    if reading < machine.engine_hours:
        raise ValueError("engine_hours_reading cannot be less than the previous reading")
    return replace(machine, engine_hours=reading)


def set_active_job_count(machine: MachineMaintenance, count: int) -> MachineMaintenance:
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise ValueError("active job count must be a non-negative integer")
    return replace(machine, active_job_count=count)


def report_breakdown(
    machine: MachineMaintenance,
    repair_id: int | str,
    description: str,
    reported_at: datetime,
    related_job_id: int | str | None = None,
) -> MachineMaintenance:
    _id(repair_id, "repair_id")
    if any(item.repair_id == repair_id for item in machine.repairs):
        raise ValueError("repair_id already exists for this machine")
    if not isinstance(description, str) or not description.strip():
        raise ValueError("description is required")
    reported = _aware(reported_at, "reported_at")
    job_id = None if related_job_id is None else _id(related_job_id, "related_job_id")
    repair = RepairRecord(repair_id, machine.machine_id, description.strip(), reported, job_id)
    return replace(machine, repairs=machine.repairs + (repair,))


def complete_repair(
    machine: MachineMaintenance,
    repair_id: int | str,
    completed_at: datetime,
    completion_details: str,
    cost: Decimal | int | str = ZERO,
) -> MachineMaintenance:
    instant = _aware(completed_at, "completed_at")
    amount = _nonnegative(cost, "cost")
    if not isinstance(completion_details, str) or not completion_details.strip():
        raise ValueError("completion_details is required")
    for index, repair in enumerate(machine.repairs):
        if repair.repair_id == repair_id:
            if not repair.is_open:
                raise ValueError("repair is already completed")
            if instant < repair.reported_at:
                raise ValueError("completed_at cannot be before reported_at")
            updated = replace(
                repair,
                completed_at=instant,
                completion_details=completion_details.strip(),
                cost=amount,
            )
            repairs = machine.repairs[:index] + (updated,) + machine.repairs[index + 1 :]
            # Ordinary repair never changes service_due_at_hours.
            return replace(machine, repairs=repairs)
    raise ValueError("repair was not found")


def start_service(
    machine: MachineMaintenance,
    service_id: int | str,
    started_at: datetime,
) -> MachineMaintenance:
    _id(service_id, "service_id")
    if machine.service_interval_hours is None:
        raise ValueError("service interval is not configured")
    if machine.active_job_count:
        raise ValueError("cannot service a machine with an active job")
    if machine.has_active_service:
        raise ValueError("a service is already in progress")
    if any(item.service_id == service_id for item in machine.services):
        raise ValueError("service_id already exists for this machine")
    service = ServiceRecord(service_id, _aware(started_at, "started_at"))
    return replace(machine, services=machine.services + (service,))


def complete_service(
    machine: MachineMaintenance,
    service_id: int | str,
    completed_at: datetime,
    details: str,
    cost: Decimal | int | str = ZERO,
) -> MachineMaintenance:
    if machine.service_interval_hours is None:
        raise ValueError("service interval is not configured")
    instant = _aware(completed_at, "completed_at")
    amount = _nonnegative(cost, "cost")
    if not isinstance(details, str) or not details.strip():
        raise ValueError("service details are required")
    for index, service in enumerate(machine.services):
        if service.service_id == service_id:
            if not service.is_open:
                raise ValueError("service is already completed")
            if instant < service.started_at:
                raise ValueError("completed_at cannot be before service start")
            updated = replace(service, completed_at=instant, details=details.strip(), cost=amount)
            services = machine.services[:index] + (updated,) + machine.services[index + 1 :]
            next_due = machine.engine_hours + machine.service_interval_hours
            return replace(machine, services=services, service_due_at_hours=next_due)
    raise ValueError("service was not found or is not in progress")
