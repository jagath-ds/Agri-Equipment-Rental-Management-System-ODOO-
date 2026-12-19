import hashlib
import hmac
import json
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

from config import IST, settings
from queries.common import insert_row
from services import sms, sms_commands
from services.sms_commands import REPLIES, find_next_date, handle

KEY = "test-signing-key"
FARMER_PHONE = "0000000002"


@pytest.fixture
def gateway(monkeypatch):
    sent = []

    def post(url, json, auth, timeout):
        sent.append(json)
        return SimpleNamespace(raise_for_status=lambda: None)

    monkeypatch.setattr("services.sms.httpx2.post", post)
    monkeypatch.setattr(settings, "sms_gateway_url", "http://gateway.test")
    monkeypatch.setattr(settings, "sms_only_to", f"{FARMER_PHONE}, 0000000009")
    return sent


@pytest.fixture
def farmer(t):
    return {"id": t.farmer, "name": "Test Farmer"}


def count(t, table):
    return t.conn.execute(f"SELECT COUNT(*) AS total FROM {table}").fetchone()["total"]


def last(t, table):
    return t.conn.execute(f"SELECT * FROM {table} ORDER BY id DESC LIMIT 1").fetchone()


def add_alert(t):
    return insert_row(t.conn, "notifications", {
        "user_id": t.farmer, "booking_id": t.booking, "type": "rain",
        "text_hi": "x", "text_en": "x",
    })


def webhook(t, message_id, sender, text, key=KEY, event="sms:received"):
    body = json.dumps(
        {"id": message_id, "event": event, "payload": {"sender": sender, "message": text}}
    ).encode()
    signature = hmac.new(key.encode(), body + b"1700000000", hashlib.sha256).hexdigest()
    return t.client.post(
        "/api/sms/incoming", content=body,
        headers={"X-Timestamp": "1700000000", "X-Signature": signature,
                 "Content-Type": "application/json"},
    )


def test_send_sms(t, gateway):
    message = sms.send_sms("+91 00000 00002", "नमस्ते", t.farmer)
    assert message["status"] == "sent"
    assert gateway == [
        {"textMessage": {"text": "नमस्ते"}, "phoneNumbers": ["+910000000002"]}
    ]
    assert last(t, "sms_messages")["user_id"] == t.farmer


def test_send_sms_never_raises(t, gateway, monkeypatch):
    def broken_post(*args, **kwargs):
        raise TimeoutError("phone is offline")

    monkeypatch.setattr("services.sms.httpx2.post", broken_post)
    assert sms.send_sms(FARMER_PHONE, "hi")["status"] == "failed"
    assert "phone is offline" in last(t, "sms_messages")["error"]

    monkeypatch.setattr("services.sms.open_connection", lambda: 1 / 0)
    assert sms.send_sms(FARMER_PHONE, "hi")["status"] == "failed"


def test_numbers_outside_the_list_get_no_sms(t, gateway, monkeypatch):
    assert sms.send_sms("0000000003", "hi")["status"] == "failed"
    monkeypatch.setattr(settings, "sms_only_to", "")
    assert sms.send_sms(FARMER_PHONE, "hi")["status"] == "failed"
    assert gateway == []


def test_webhook_checks_the_signature(t, monkeypatch):
    before = count(t, "sms_messages")
    assert webhook(t, "test-1", FARMER_PHONE, "DUE", key="").status_code == 401
    monkeypatch.setattr(settings, "sms_webhook_key", KEY)
    assert webhook(t, "test-1", FARMER_PHONE, "DUE", key="wrong").status_code == 401
    assert t.client.post("/api/sms/incoming", json={}).status_code in (401, 422)
    assert count(t, "sms_messages") == before


def test_webhook_replies_once_even_if_the_sms_arrives_twice(t, gateway, monkeypatch):
    monkeypatch.setattr(settings, "sms_webhook_key", KEY)
    for _ in range(2):
        assert webhook(t, "test-2", "+910000000002", "due").status_code == 200
    assert [sms["textMessage"]["text"] for sms in gateway] == [REPLIES["no_due"]]
    rows = t.conn.execute(
        "SELECT direction FROM sms_messages WHERE phone = %s ORDER BY id", [FARMER_PHONE]
    ).fetchall()
    assert [row["direction"] for row in rows] == ["in", "out"]


def test_the_connection_is_given_back_before_the_reply_is_sent(t, monkeypatch):
    events = []

    @contextmanager
    def connection():
        yield t.conn
        events.append("connection given back")

    monkeypatch.setattr("services.sms.pool", SimpleNamespace(connection=connection))
    monkeypatch.setattr(sms, "send_sms", lambda *args: events.append("reply sent"))
    sms.receive_sms("test-5", FARMER_PHONE, "DUE")
    assert events == ["connection given back", "reply sent"]


def test_company_senders_and_other_events_get_no_reply(t, gateway, monkeypatch):
    monkeypatch.setattr(settings, "sms_webhook_key", KEY)
    callbacks = count(t, "callbacks")
    assert webhook(t, "test-3", "AX-MYBANK", "Your OTP is 1234").status_code == 200
    assert webhook(t, "test-4", FARMER_PHONE, "DUE", event="sms:sent").status_code == 200
    assert gateway == []
    assert count(t, "callbacks") == callbacks


def test_unknown_phone_becomes_a_callback(t):
    assert handle(t.conn, None, "0000000009", "Kal tractor?") == REPLIES["call_back"]
    callback = last(t, "callbacks")
    assert (callback["phone"], callback["note"]) == ("0000000009", "SMS: Kal tractor?")


@pytest.mark.parametrize(
    "text",
    ["", "   ", "hello", "BOOK", "BOOK ROTA", "BOOK PLANE 20-06", "BOOK ROTA 99-99",
     "BOOK ROTA tomorrow", "BOOK SPRAY 20-06", "KEEP", "NEW", "CANCEL"],
)
def test_unclear_sms_becomes_a_callback(t, farmer, text):
    before = count(t, "callbacks")
    assert handle(t.conn, farmer, FARMER_PHONE, text) == REPLIES["call_back"]
    assert count(t, "callbacks") == before + 1


@pytest.fixture
def rotavator(t):
    found = t.conn.execute(
        "SELECT id FROM machine_types WHERE name = 'Tractor + Rotavator'"
    ).fetchone()
    return found["id"] if found else insert_row(
        t.conn, "machine_types", {"name": "Tractor + Rotavator", "unit": "hour", "rate": 1000}
    )


def test_book_waits_for_staff_until_member_2_is_ready(t, farmer, rotavator):
    assert handle(t.conn, farmer, FARMER_PHONE, "BOOK ROTA 20-06") == REPLIES["call_back"]
    assert last(t, "callbacks")["note"] == "SMS: BOOK ROTA 20-06"


def test_book_with_a_working_booking_function(t, farmer, rotavator, monkeypatch):
    calls = []

    def book_first_free_slot(conn, *args):
        calls.append(args)
        return {"queue_no": 3, "job_code": "0427", "start_at": datetime(2027, 6, 20, 8, tzinfo=IST)}

    monkeypatch.setattr(sms_commands, "book_first_free_slot", book_first_free_slot)
    reply = handle(t.conn, farmer, FARMER_PHONE, "  book   Rota 20-06 ")
    assert reply == "बुकिंग पक्की। कतार 3, कोड 0427, 20-06 08:00"
    farmer_id, field_id, type_id, day = calls[0]
    assert (farmer_id, field_id, type_id) == (t.farmer, t.field, rotavator)
    assert (day.day, day.month) == (20, 6)

    monkeypatch.setattr(sms_commands, "book_first_free_slot", lambda *args: None)
    assert handle(t.conn, farmer, FARMER_PHONE, "BOOK ROTA 20-06") == REPLIES["no_slot"]


def test_status_and_due(t, farmer):
    assert handle(t.conn, farmer, FARMER_PHONE, "status") == REPLIES["no_booking"]
    start = datetime(2099, 6, 20, 8, tzinfo=IST)
    t.conn.execute(
        "UPDATE bookings SET start_at = %s, end_at = %s WHERE id = %s",
        [start, start + timedelta(hours=2), t.booking],
    )
    assert handle(t.conn, farmer, FARMER_PHONE, "Status") == "अगली बुकिंग: 20-06 08:00, मशीन TEST-01"
    insert_row(t.conn, "bills", {
        "farmer_id": t.farmer, "description": "Job", "qty": 1, "unit": "hour",
        "rate": 2700, "amount": 2700, "paid_amount": 200, "status": "partly_paid",
    })
    assert handle(t.conn, farmer, FARMER_PHONE, "DUE") == "आपका बकाया ₹2,500.00 है।"


def test_keep_and_new(t, farmer):
    for text, response, reply in (("keep", "keep", "kept"), ("NEW", "reschedule", "new_date")):
        alert = add_alert(t)
        assert handle(t.conn, farmer, FARMER_PHONE, text) == REPLIES[reply]
        saved = last(t, "notifications")
        assert (saved["id"], saved["response"]) == (alert, response)
    assert last(t, "callbacks")["note"] == f"Wants a new date for booking #{t.booking}"


def test_cancel(t, farmer, monkeypatch):
    add_alert(t)
    assert handle(t.conn, farmer, FARMER_PHONE, "CANCEL") == REPLIES["call_back"]
    assert last(t, "notifications")["response"] is None

    cancelled = []
    monkeypatch.setattr(sms_commands, "cancel_booking", lambda conn, *args: cancelled.append(args))
    assert handle(t.conn, farmer, FARMER_PHONE, "CANCEL") == REPLIES["cancelled"]
    assert cancelled == [(t.booking, t.farmer)]
    assert last(t, "notifications")["response"] == "cancel"


@pytest.mark.parametrize(
    "text, expected",
    [
        ("20-12", date(2026, 12, 20)),
        ("19-12", date(2027, 12, 19)),
        ("5-1", date(2027, 1, 5)),
        ("31-02", None),
        ("20/12", None),
    ],
)
def test_dates_mean_the_next_one(text, expected):
    assert find_next_date(text, date(2026, 12, 20)) == expected


def test_every_reply_fits_in_one_hindi_sms():
    longest = {
        "queue_no": 999, "job_code": "0000", "start_at": datetime(2026, 12, 20, 18, 30),
        "machine": "TR-01", "due": Decimal("9999999.99"),
    }
    for reply in REPLIES.values():
        assert len(reply.format(**longest)) < 70
