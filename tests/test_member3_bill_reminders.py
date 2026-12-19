from contextlib import nullcontext
from decimal import Decimal

import pytest

from backend.services.member3 import payments
from backend.services.member3.errors import Conflict


class FakeConnection:
    def transaction(self):
        return nullcontext()


def test_bill_reminder_records_in_app_notification_and_audit(monkeypatch):
    conn = FakeConnection()
    bill = {"id": 3, "farmer_id": 14, "booking_id": 9, "amount": Decimal("1000"), "paid_amount": Decimal("200")}
    notification = {"id": 22, "user_id": 14, "booking_id": 9, "type": "bill_reminder"}
    monkeypatch.setattr(payments.billing, "lock_bill_for_reminder", lambda actual_conn, bill_id: bill)
    inserted = []
    monkeypatch.setattr(payments.billing, "insert_bill_reminder", lambda *args: inserted.append(args) or notification)
    audits = []

    result = payments.send_bill_reminder(conn, 3, 5, audit_logger=lambda *args: audits.append(args))

    assert result == {"bill_id": 3, "notification": notification}
    assert inserted[0][:3] == (conn, 14, 9)
    assert audits[0][1:] == ({"id": 5}, "bills", 3, "update", {"notification_id": 22, "action": "reminder"})


def test_bill_reminder_rejects_paid_bill(monkeypatch):
    conn = FakeConnection()
    bill = {"id": 3, "farmer_id": 14, "booking_id": 9, "amount": Decimal("1000"), "paid_amount": Decimal("1000")}
    monkeypatch.setattr(payments.billing, "lock_bill_for_reminder", lambda actual_conn, bill_id: bill)
    monkeypatch.setattr(payments.billing, "insert_bill_reminder", lambda *args: pytest.fail("must not notify a paid bill"))

    with pytest.raises(Conflict):
        payments.send_bill_reminder(conn, 3, 5)
