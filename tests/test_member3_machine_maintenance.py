from datetime import datetime, timedelta, timezone
from decimal import Decimal as D

import pytest

from member3.business_logic.machine_maintenance import (
    complete_repair,
    complete_service,
    create_machine_maintenance,
    record_engine_hours,
    report_breakdown,
    set_active_job_count,
    start_service,
)


NOW = datetime(2026, 12, 19, 10, tzinfo=timezone.utc)


def machine(**overrides):
    values = {"machine_id": "TR-1", "engine_hours": "90", "service_interval_hours": "100", "service_due_at_hours": "100"}
    values.update(overrides)
    return create_machine_maintenance(**values)


def test_breakdown_marks_machine_in_repair_and_repair_completion_records_cost():
    state = report_breakdown(machine(), "R-1", "Hydraulic leak", NOW, related_job_id=77)
    assert state.repairs[0].related_job_id == 77
    assert state.availability_status == "in_repair"
    fixed = complete_repair(state, "R-1", NOW + timedelta(hours=2), "Hose replaced", "450.50")
    assert fixed.repairs[0].cost == D("450.50")
    assert fixed.availability_status == "available"
    assert fixed.service_due_at_hours == D("100")  # Ordinary repairs do not reset service.


def test_duplicate_repair_completion_is_rejected():
    state = report_breakdown(machine(), 1, "Flat tire", NOW)
    state = complete_repair(state, 1, NOW + timedelta(hours=1), "Tire replaced", "100")
    with pytest.raises(ValueError, match="already completed"):
        complete_repair(state, 1, NOW + timedelta(hours=2), "Again", "0")


def test_multiple_unresolved_repairs_keep_machine_unavailable():
    state = report_breakdown(machine(), 1, "Hydraulic issue", NOW)
    state = report_breakdown(state, 2, "Broken light", NOW + timedelta(minutes=1))
    state = complete_repair(state, 1, NOW + timedelta(hours=1), "Hydraulic fixed")
    assert state.has_unresolved_repairs
    assert state.availability_status == "in_repair"
    state = complete_repair(state, 2, NOW + timedelta(hours=2), "Light fixed")
    assert state.is_available_for_booking


def test_service_warning_starts_exactly_ten_engine_hours_before_due():
    assert machine(engine_hours="89.99").service_status == "ok"
    warning = machine(engine_hours="90")
    assert warning.service_status == "warning"
    assert warning.is_available_for_booking


def test_service_threshold_is_due_then_overdue_and_blocks_booking():
    due = machine(engine_hours="100")
    assert due.service_status == "due"
    assert not due.is_available_for_booking
    overdue = record_engine_hours(due, "100.1")
    assert overdue.service_status == "overdue"
    assert overdue.availability_status == "service_due"


def test_service_completion_sets_next_threshold_from_actual_engine_hours():
    state = record_engine_hours(machine(engine_hours="100"), "105.5")
    state = start_service(state, "S-1", NOW)
    assert state.availability_status == "in_service"
    state = complete_service(state, "S-1", NOW + timedelta(hours=3), "Oil and filters replaced", "800")
    assert state.services[0].cost == D("800")
    assert state.service_due_at_hours == D("205.5")
    assert state.service_status == "ok"
    assert state.is_available_for_booking


def test_service_completion_does_not_override_other_booking_blocks():
    state = report_breakdown(machine(engine_hours="100"), 1, "Brake issue", NOW)
    state = start_service(state, "S-1", NOW + timedelta(minutes=1))
    state = complete_service(state, "S-1", NOW + timedelta(hours=2), "Preventive service")
    assert state.service_due_at_hours == D("200")
    assert state.availability_status == "in_repair"


def test_active_job_blocks_booking_and_engine_reading_must_not_decrease():
    state = set_active_job_count(machine(), 1)
    assert state.availability_status == "busy"
    assert not state.is_available_for_booking
    with pytest.raises(ValueError, match="previous reading"):
        record_engine_hours(state, "89")


@pytest.mark.parametrize("kwargs", [
    {"engine_hours": "-1"},
    {"service_interval_hours": "0", "service_due_at_hours": "100"},
    {"service_interval_hours": "100", "service_due_at_hours": None},
])
def test_invalid_machine_hours_or_service_configuration_is_rejected(kwargs):
    base = {"machine_id": 1, "engine_hours": "0", "service_interval_hours": "100", "service_due_at_hours": "100"}
    base.update(kwargs)
    with pytest.raises(ValueError):
        create_machine_maintenance(**base)


def test_service_transition_validation_rejects_duplicate_completion_and_bad_time():
    state = start_service(machine(), "S-1", NOW)
    with pytest.raises(ValueError, match="before service start"):
        complete_service(state, "S-1", NOW - timedelta(seconds=1), "Done")
    state = complete_service(state, "S-1", NOW + timedelta(hours=1), "Done")
    with pytest.raises(ValueError, match="already completed"):
        complete_service(state, "S-1", NOW + timedelta(hours=2), "Again")
