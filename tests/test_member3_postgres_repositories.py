"""Repository safety checks; database values must always be bound separately."""

import inspect
from contextlib import contextmanager
from datetime import datetime, timezone

import pytest

from backend.repositories.member3 import billing, diesel, jobs, maintenance, payments, tools


class Result:
    def __init__(self, row=None):
        self.row = row

    def fetchone(self):
        return self.row

    def fetchall(self):
        return []


class RecordingConnection:
    def __init__(self, row=None):
        self.calls = []
        self.row = row

    def execute(self, statement, params=()):
        self.calls.append((statement, params))
        return Result(self.row)


def test_injection_text_is_passed_as_data_not_sql():
    payload = "x'); DROP TABLE bills; --"
    conn = RecordingConnection()
    billing.list_farmer_bills(conn, payload)
    statement, params = conn.calls[0]
    assert payload not in statement
    assert params == (payload,)
    assert "%s" in statement


def test_write_repositories_bind_all_user_supplied_values():
    payload = "meter'; DELETE FROM bookings; --"
    conn = RecordingConnection()
    jobs.insert_job_log(conn, payload, payload, payload)
    statement, params = conn.calls[0]
    assert payload not in statement
    assert params == (payload, payload, payload, payload, payload)

    conn = RecordingConnection()
    tools.insert_tool_rental(conn, (payload,) * 9)
    statement, params = conn.calls[0]
    assert payload not in statement
    assert params == (payload,) * 9


def test_sql_modules_do_not_build_statements_from_input():
    for module in (billing, diesel, jobs, maintenance, payments, tools):
        for _, value in vars(module).items():
            if isinstance(value, str) and "SQL" in value:
                assert "{" not in value
                assert "}" not in value
    for module in (billing, diesel, jobs, maintenance, payments, tools):
        for name, value in vars(module).items():
            if callable(value) and getattr(value, "__module__", None) == module.__name__:
                source = inspect.getsource(value)
                assert "f\"" not in source and "f'" not in source


def test_bill_and_tool_lock_queries_serialize_competing_writes():
    assert "FOR UPDATE" in billing.LOCK_BILL_SQL.upper()
    assert "FOR UPDATE" in tools.LOCK_TOOL_SQL.upper()
    assert "FOR UPDATE" in tools.LOCK_OPEN_TOOL_RENTAL_SQL.upper()


def test_breakdown_booking_lookup_binds_booking_id():
    payload = "8 OR 1=1; DROP TABLE bookings;--"
    conn = RecordingConnection()
    maintenance.booking_machine(conn, payload)
    statement, params = conn.calls[0]
    assert payload not in statement
    assert params == (payload,)


def test_duplicate_billing_and_checkout_have_database_constraint_proposal():
    from pathlib import Path

    migration = Path("docs/proposed_member3_migration_001.sql").read_text(encoding="utf-8")
    assert "UNIQUE INDEX" in migration.upper()
    assert "booking_id" in migration
    assert "returned_at IS NULL" in migration


def test_payment_failure_after_insert_rolls_back_entire_transaction(monkeypatch):
    from backend.services.member3 import audit_adapter
    from backend.services.member3 import payments as payment_service

    class TransactionConnection:
        def __init__(self):
            self.rolled_back = False

        @contextmanager
        def transaction(self):
            try:
                yield
            except Exception:
                self.rolled_back = True
                raise

    conn = TransactionConnection()
    monkeypatch.setattr(billing, "lock_bill", lambda *_: {"id": 1, "amount": 100, "paid_amount": 0})
    monkeypatch.setattr(payments, "insert_payment", lambda *_: {"id": 1})
    monkeypatch.setattr(payments, "update_bill_payment", lambda *_: {"id": 1})

    def fail_audit(*_args, **_kwargs):
        raise RuntimeError("simulated audit write failure")

    monkeypatch.setattr(audit_adapter, "write_member3_audit", fail_audit)
    with pytest.raises(RuntimeError, match="simulated"):
        payment_service.record_payment(conn, 1, 25, "cash", 7)
    assert conn.rolled_back is True


def test_breakdown_rejects_booking_for_a_different_machine(monkeypatch):
    from contextlib import contextmanager
    from backend.repositories.member3 import maintenance as maintenance_repo
    from backend.services.member3 import maintenance as maintenance_service
    from backend.services.member3.errors import Conflict

    class TransactionConnection:
        @contextmanager
        def transaction(self):
            yield

    monkeypatch.setattr(maintenance_repo, "booking_machine", lambda *_: {"id": 8, "machine_id": 99, "tractor_id": None, "operator_id": 2})
    monkeypatch.setattr(maintenance_repo, "lock_machine", lambda *_: pytest.fail("must validate booking first"))
    with pytest.raises(Conflict, match="do not match"):
        maintenance_service.report_machine_breakdown(
            TransactionConnection(), 7, "Broken shaft", 3,
            datetime.now(timezone.utc),
            related_booking_id=8,
        )


def test_booking_machine_link_accepts_primary_machine_and_tractor():
    from backend.services.member3.maintenance import booking_involves_machine

    booking = {"machine_id": 12, "tractor_id": 34}
    assert booking_involves_machine(booking, 12)
    assert booking_involves_machine(booking, 34)
    assert not booking_involves_machine(booking, 56)
