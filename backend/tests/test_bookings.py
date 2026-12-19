from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from config import IST
from core.security import create_token
from services.notifications import trigger_repair_alerts, trigger_straw_reaper_suggestion
from services.sms import receive_sms
from services.sms_commands import REPLIES

ADMIN = "9826000001"
OWNER = "9826000002"
STAFF = "9826000003"
OPERATOR = "9826000004"
FARMER = "9826011001"
OTHER = "9826011002"

DAY = (datetime.now(IST) + timedelta(days=3)).date()
SMS_DAY = f"{DAY:%d-%m}"


@pytest.fixture
def demo(client, seeded):
    people = {row["phone"]: row["id"] for row in seeded.execute("SELECT id, phone FROM users")}
    types = {row["name"]: row["id"] for row in seeded.execute("SELECT id, name FROM machine_types")}

    def call(phone, method, path, json=None):
        headers = {"Authorization": f"Bearer {create_token(people[phone])}"}
        return client.request(method, f"/api{path}", headers=headers, json=json)

    def rows(query, *values):
        return seeded.execute(query, values).fetchall()

    def book(phone, machine, hour=8, farmer=None, **extra):
        farmer_id = people[farmer or phone]
        field = rows("SELECT id FROM fields WHERE farmer_id = %s ORDER BY id", farmer_id)[0]
        return call(phone, "POST", "/bookings", {
            "farmer_id": farmer_id, "field_id": field["id"], "machine_type_id": types[machine],
            "start_at": f"{DAY}T{hour:02d}:00:00", "end_at": f"{DAY}T{hour + 2:02d}:00:00", **extra,
        })

    def outgoing_sms():
        return rows("SELECT phone, text, user_id FROM sms_messages WHERE direction = 'out' ORDER BY id")

    with seeded.transaction(force_rollback=True):
        yield SimpleNamespace(
            conn=seeded, people=people, types=types, call=call, rows=rows, book=book,
            outgoing_sms=outgoing_sms,
        )


def test_a_booking_is_really_saved(demo):
    response = demo.book(FARMER, "Tractor + Rotavator", crop="Wheat")
    assert response.status_code == 201
    booking = response.json()
    assert (booking["rate"], booking["status"], booking["queue_no"]) == (1000, "booked", 1)

    listed = demo.call(FARMER, "GET", "/bookings?status=booked").json()
    assert [row["id"] for row in listed] == [booking["id"]]
    notification = demo.call(FARMER, "GET", "/notifications").json()[0]
    assert (notification["type"], notification["booking_id"]) == ("confirm", booking["id"])
    log = demo.rows("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 1")[0]
    assert (log["module"], log["action"], log["record_id"]) == ("bookings", "create", booking["id"])
    assert demo.outgoing_sms() == [
        {"phone": FARMER, "text": notification["text_hi"], "user_id": demo.people[FARMER]}
    ]


def test_a_seed_drill_also_blocks_its_tractor(demo):
    drill = demo.book(FARMER, "Seed Drill").json()
    assert drill["tractor_id"] is not None
    tractor = demo.book(OTHER, "Tractor + Rotavator").json()
    assert tractor["machine_id"] != drill["tractor_id"]
    assert tractor["operator_id"] != drill["operator_id"]

    board = demo.call(STAFF, "GET", f"/bookings/schedule-board?date={DAY}").json()
    shown_under = [m["machine_id"] for m in board["by_machine"]
                   if drill["id"] in [b["id"] for b in m["bookings"]]]
    assert sorted(shown_under) == sorted([drill["machine_id"], drill["tractor_id"]])
    assert [b["id"] for b in board["queue"]] == [drill["id"], tractor["id"]]


def test_a_taken_slot_is_refused_with_the_next_free_one(demo):
    assert demo.book(FARMER, "Combine Harvester").status_code == 201
    refused = demo.book(OTHER, "Combine Harvester")
    assert refused.status_code == 409
    body = refused.json()
    assert body["detail"] == "Slot already taken"
    assert body["next_free_slot"]["start_at"] == f"{DAY}T11:00:00+05:30"
    assert demo.book(OTHER, "Combine Harvester", hour=11).status_code == 201


def test_a_farmer_reaches_only_their_own_bookings(demo):
    booking = demo.book(FARMER, "Tractor + Rotavator").json()
    times = {"start_at": f"{DAY}T12:00:00", "end_at": f"{DAY}T14:00:00"}
    farmer_id = demo.people[FARMER]
    for path in ("/bookings", f"/bookings?farmer_id={farmer_id}"):
        assert booking["id"] not in [b["id"] for b in demo.call(OTHER, "GET", path).json()]
    assert demo.call(OTHER, "PATCH", f"/bookings/{booking['id']}/cancel").status_code == 404
    path = f"/bookings/{booking['id']}/reschedule"
    assert demo.call(OTHER, "PATCH", path, times).status_code == 404

    someone_elses_field = {"farmer": FARMER, "farmer_id": farmer_id}
    assert demo.book(OTHER, "Tractor + Rotavator", **someone_elses_field).status_code == 404


def test_an_operator_sees_their_own_jobs_but_not_the_farmers_code(demo):
    jobs = demo.call(OPERATOR, "GET", "/bookings").json()
    assert len(jobs) == 3
    assert {job["operator_id"] for job in jobs} == {demo.people[OPERATOR]}
    assert {job["job_code"] for job in jobs} == {None}
    day = jobs[0]["start_at"][:10]
    board = demo.call(OPERATOR, "GET", f"/bookings/schedule-board?date={day}").json()
    assert {b["job_code"] for b in board["queue"]} == {None}
    assert all(b["job_code"] for b in demo.call(FARMER, "GET", "/bookings").json())
    assert all(b["job_code"] for b in demo.call(STAFF, "GET", "/bookings").json())


def test_reschedule_then_cancel(demo):
    booking = demo.book(FARMER, "Combine Harvester").json()
    times = {"start_at": f"{DAY}T15:00:00", "end_at": f"{DAY}T17:00:00"}
    moved = demo.call(STAFF, "PATCH", f"/bookings/{booking['id']}/reschedule", times).json()
    assert moved["start_at"] == f"{DAY}T15:00:00+05:30"
    assert demo.book(OTHER, "Combine Harvester").status_code == 201

    path = f"/bookings/{booking['id']}/cancel"
    assert demo.call(FARMER, "PATCH", path).json()["status"] == "cancelled"
    assert demo.call(FARMER, "PATCH", path).status_code == 400
    assert demo.call(FARMER, "PATCH", f"/bookings/{booking['id']}/reschedule", times).status_code == 400
    assert demo.book(STAFF, "Combine Harvester", hour=15, farmer=FARMER).status_code == 201
    assert all(len(sms["text"]) < 70 for sms in demo.outgoing_sms())


def test_only_future_slots_are_offered(demo):
    field = demo.rows("SELECT id FROM fields WHERE farmer_id = %s", demo.people[FARMER])[0]["id"]
    query = f"machine_type_id={demo.types['Seed Drill']}&field_id={field}"
    path = f"/availability?{query}&date="
    assert len(demo.call(FARMER, "GET", f"{path}{DAY}").json()["slots"]) == 13

    now = datetime.now(IST)
    today = demo.call(FARMER, "GET", f"{path}{now.date()}").json()["slots"]
    assert all(datetime.fromisoformat(slot["start_at"]) > now for slot in today)
    assert demo.call(FARMER, "GET", f"{path}2020-01-01").json()["slots"] == []
    assert demo.call(OTHER, "GET", f"{path}{DAY}").status_code == 404


def test_staff_book_from_a_callback(demo):
    callback = demo.call(STAFF, "POST", "/callbacks", {"phone": "+91 98260 11001"}).json()
    assert (callback["phone"], callback["farmer_id"]) == (FARMER, demo.people[FARMER])
    path = f"/callbacks/{callback['id']}"
    assert demo.call(STAFF, "PATCH", path, {"action": "not_reachable"}).json()["tries"] == 1

    booking = demo.book(STAFF, "Straw Reaper", farmer=FARMER, callback_id=callback["id"]).json()
    assert demo.call(STAFF, "GET", "/callbacks").json() == []
    saved = demo.rows("SELECT status, booking_id FROM callbacks")[0]
    assert saved == {"status": "done", "booking_id": booking["id"]}


def test_callbacks_follow_the_permission_grid(demo):
    mine = demo.call(STAFF, "POST", "/callbacks", {"phone": "9999900001"}).json()
    other = demo.call(ADMIN, "POST", "/callbacks", {"phone": "9999900002"}).json()
    assert len(demo.call(STAFF, "GET", "/callbacks").json()) == 2
    demo.conn.execute(
        "UPDATE permissions SET scope = 'own' WHERE module = 'callbacks' "
        "AND role_id = (SELECT id FROM roles WHERE name = 'staff')"
    )
    assert [row["id"] for row in demo.call(STAFF, "GET", "/callbacks").json()] == [mine["id"]]
    close = {"action": "no_booking"}
    assert demo.call(STAFF, "PATCH", f"/callbacks/{other['id']}", close).status_code == 404
    assert demo.call(STAFF, "PATCH", f"/callbacks/{mine['id']}", close).json()["status"] == "done"


def test_fields(demo):
    village = demo.rows("SELECT id FROM villages WHERE name = 'Depalpur'")[0]["id"]
    new = {"farmer_id": demo.people[OTHER], "village_id": village, "name": "New", "size": 4,
           "unit": "bigha"}
    field = demo.call(FARMER, "POST", "/fields", new).json()
    assert (field["acres"], field["farmer_id"]) == (2.5, demo.people[FARMER])
    assert field["id"] in [row["id"] for row in demo.call(FARMER, "GET", "/fields").json()]
    assert field["id"] not in [row["id"] for row in demo.call(OTHER, "GET", "/fields").json()]
    assert demo.call(ADMIN, "DELETE", f"/fields/{field['id']}").status_code == 204


def test_broken_links_get_a_clear_message(demo):
    village = demo.rows("SELECT id FROM villages LIMIT 1")[0]["id"]
    new = {"farmer_id": 2147483647, "village_id": village, "name": "New", "size": 1}
    unknown_farmer = demo.call(STAFF, "POST", "/fields", new)
    used_field = demo.rows("SELECT field_id FROM bookings LIMIT 1")[0]["field_id"]
    still_used = demo.call(ADMIN, "DELETE", f"/fields/{used_field}")
    for response in (unknown_farmer, still_used):
        assert response.status_code == 409
        assert isinstance(response.json()["detail"], str)


@pytest.fixture
def alert(demo):
    booking = demo.book(FARMER, "Tractor + Rotavator").json()
    village = demo.rows("SELECT id FROM villages WHERE name = 'Depalpur'")[0]["id"]
    rain = {"village_ids": [village], "date": str(DAY)}
    assert demo.call(FARMER, "POST", "/alerts/rain", rain).status_code == 403
    assert demo.call(STAFF, "POST", "/alerts/rain", rain).json() == {"notified_count": 1}
    received = demo.call(FARMER, "GET", "/notifications").json()
    notification = next(row for row in received if row["type"] == "rain")
    assert notification["booking_id"] == booking["id"]
    return notification


def booking_status(demo, booking_id):
    return demo.rows("SELECT status FROM bookings WHERE id = %s", booking_id)[0]["status"]


def test_rain_alert_answers(demo, alert):
    path = f"/notifications/{alert['id']}/respond"
    status_path = f"/alerts/rain/status?date={DAY}"
    assert demo.call(FARMER, "GET", status_path).status_code == 403
    assert len(demo.call(STAFF, "GET", status_path).json()["pending"]) == 1
    assert demo.call(OTHER, "PATCH", path, {"response": "keep"}).status_code == 404

    assert demo.call(FARMER, "PATCH", path, {"response": "keep"}).json()["is_read"] is True
    assert booking_status(demo, alert["booking_id"]) == "booked"
    assert len(demo.call(STAFF, "GET", status_path).json()["replied"]) == 1

    assert demo.call(FARMER, "PATCH", path, {"response": "cancel"}).status_code == 200
    assert booking_status(demo, alert["booking_id"]) == "cancelled"


def test_notifications_are_private(demo, alert):
    assert demo.call(OTHER, "GET", "/notifications").json() == []
    assert alert["id"] in [row["id"] for row in demo.call(STAFF, "GET", "/notifications").json()]


def test_sms_book_makes_a_real_booking(demo):
    receive_sms("book-1", "+919826011001", f"book rota {SMS_DAY}")
    booking = demo.call(FARMER, "GET", "/bookings?status=booked").json()[0]
    assert booking["start_at"] == f"{DAY}T06:00:00+05:30"
    replies = demo.outgoing_sms()
    assert len(replies) == 1
    assert f"#{booking['queue_no']}" in replies[0]["text"]
    assert booking["job_code"] in replies[0]["text"]
    assert demo.rows("SELECT id FROM callbacks") == []


def test_sms_book_takes_the_next_slot_and_then_says_no(demo):
    for number in range(6):
        receive_sms(f"harv-{number}", FARMER, f"BOOK HARV {SMS_DAY}")
    starts = [b["start_at"][11:16] for b in demo.call(FARMER, "GET", "/bookings?status=booked").json()]
    assert sorted(starts) == ["06:00", "08:00", "10:00", "12:00", "14:00", "16:00"]
    receive_sms("harv-6", FARMER, f"BOOK HARV {SMS_DAY}")
    receive_sms("harv-7", FARMER, f"BOOK HARV {SMS_DAY}")
    assert demo.outgoing_sms()[-1]["text"] == REPLIES["no_slot"]


def test_sms_cancel_cancels_the_booking_once(demo, alert):
    sent = len(demo.outgoing_sms())
    receive_sms("cancel-1", FARMER, "cancel")
    assert booking_status(demo, alert["booking_id"]) == "cancelled"
    assert len(demo.outgoing_sms()) == sent + 1
    answer = demo.rows("SELECT response FROM notifications WHERE id = %s", alert["id"])[0]
    assert answer == {"response": "cancel"}


def test_sms_follows_the_permission_grid(demo):
    demo.conn.execute(
        "UPDATE permissions SET can_create = FALSE WHERE module = 'bookings' "
        "AND role_id = (SELECT id FROM roles WHERE name = 'farmer')"
    )
    assert demo.book(FARMER, "Tractor + Rotavator").status_code == 403
    receive_sms("book-2", FARMER, f"BOOK ROTA {SMS_DAY}")
    assert demo.call(FARMER, "GET", "/bookings?status=booked").json() == []
    assert demo.outgoing_sms()[-1]["text"] == REPLIES["call_back"]
    assert len(demo.rows("SELECT id FROM callbacks")) == 1


def test_hooks_for_member_3(demo):
    booking = demo.book(FARMER, "Seed Drill").json()
    assert trigger_repair_alerts(demo.conn, booking["tractor_id"]) == 1
    assert "KEEP / NEW / CANCEL" in demo.outgoing_sms()[-1]["text"]
    receive_sms("keep-1", FARMER, "KEEP")
    assert demo.outgoing_sms()[-1]["text"] == REPLIES["kept"]

    suggestion = trigger_straw_reaper_suggestion(demo.conn, booking["id"])
    assert (suggestion["type"], suggestion["user_id"]) == ("straw_reaper", demo.people[FARMER])
    assert all(len(sms["text"]) < 70 for sms in demo.outgoing_sms())


@pytest.mark.parametrize(
    "method, path, body",
    [
        ("POST", "/fields", {"farmer_id": 15, "village_id": 1, "name": "New", "size": 1}),
        ("POST", "/callbacks", {"phone": "9999900001"}),
        ("POST", "/bookings", {
            "farmer_id": 15, "field_id": 1, "machine_type_id": 1,
            "start_at": f"{DAY}T08:00:00", "end_at": f"{DAY}T10:00:00"}),
        ("POST", "/alerts/rain", {"village_ids": [1], "date": str(DAY)}),
        ("POST", "/users", {
            "name": "New", "phone": "9999900001", "role": "staff", "password": "password"}),
        ("PATCH", "/machine-types/1", {"rate": 5}),
        ("DELETE", "/finances/1", None),
        ("PUT", "/permissions/staff", {"permissions": [{
            "module": "users", "can_create": True, "can_read": True, "can_update": True,
            "can_delete": True, "scope": "all"}]}),
    ],
)
def test_nothing_is_saved_if_the_history_line_fails(demo, monkeypatch, method, path, body):
    def fail(*args):
        raise RuntimeError("history failed")

    tables = ("fields", "callbacks", "bookings", "notifications", "users", "machine_types",
              "finances", "permissions", "sms_messages")

    def snapshot():
        return {name: demo.rows(f"SELECT * FROM {name} ORDER BY id") for name in tables}

    if path == "/alerts/rain":
        demo.book(FARMER, "Tractor + Rotavator")
    before = snapshot()
    monkeypatch.setattr("core.audit.audit_q.insert_audit_log", fail)
    with pytest.raises(RuntimeError):
        demo.call(ADMIN, method, path, body)
    assert snapshot() == before
