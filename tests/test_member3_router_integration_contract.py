from backend.routers.member3 import create_member3_router
from backend.routers.member3 import _wire_value
from backend.services.member3.audit_adapter import log_member3_action
from backend.services.member3.notifications import notify_breakdown


def test_router_requests_member1_permissions_and_v4_paths():
    requested = []

    def allow(module, action):
        requested.append((module, action))
        return lambda: {"user": {"id": 9, "role": "operator"}, "scope": "own"}

    router = create_member3_router(
        connection_dependency=lambda: None,
        allow_dependency=allow,
        shared_log_action=lambda *_: None,
        repair_notification_hook=lambda *_: 0,
    )
    paths = {route.path for route in router.routes}
    assert "/api/jobs" in paths
    assert "/api/jobs/{job_id}/end" in paths
    assert "/api/diesel" in paths
    assert "/api/repairs/{repair_id}/done" in paths
    assert "/api/tools/checkout" in paths
    assert "/api/tools/rentals/{rental_id}/checkin" in paths
    assert "/api/payments" in paths
    assert "/api/machines/{machine_id}" in paths
    assert "/api/bills/remind" in paths
    assert ("jobs", "read") in requested
    assert ("repairs", "create") in requested
    assert ("payments", "create") in requested
    assert ("repairs", "update") in requested
    assert ("bills", "update") in requested
    assert all(route.dependant.dependencies for route in router.routes)


def test_mark_serviced_and_bill_reminder_payloads_keep_explicit_record_ids():
    from backend.schemas.member3 import BillReminder, MarkServiced

    assert BillReminder(bill_id=8).bill_id == 8
    assert MarkServiced(mark_serviced=True, service_id=12).service_id == 12


def test_audit_adapter_passes_member1_log_action_user_shape():
    calls = []
    conn = object()

    def log_action(*args):
        calls.append(args)

    log_member3_action(conn, 12, "jobs", 44, "update", {"state": "done"}, shared_log_action=log_action)
    assert calls == [(conn, {"id": 12}, "jobs", 44, "update", {"state": "done"})]


def test_notification_adapter_delegates_member2_signature():
    calls = []
    conn = object()

    def trigger_repair_alerts(actual_conn, machine_id):
        calls.append((actual_conn, machine_id))
        return 3

    assert notify_breakdown(conn, 17, trigger_repair_alerts) == 3
    assert calls == [(conn, 17)]


def test_router_wire_format_keeps_decimal_strings_and_utc_timestamps():
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal

    payload = _wire_value({"amount": Decimal("1000.10"), "at": datetime(2026, 1, 1, tzinfo=timezone(timedelta(hours=5, minutes=30)))})
    assert payload == {"amount": "1000.10", "at": "2025-12-31T18:30:00Z"}
