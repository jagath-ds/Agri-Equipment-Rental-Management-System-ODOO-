import pytest

from core.security import create_token
from services import photos
from tests.conftest import ADMIN, DAY, FARMER, OPERATOR, OTHER, STAFF
from tests.test_operations import KAILASH, end, start, todays_job

JPG = b"\xff\xd8\xff\xe0" + b"0" * 100
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 100


@pytest.fixture
def uploads(tmp_path, monkeypatch):
    monkeypatch.setattr(photos, "UPLOADS", tmp_path / "uploads")
    return tmp_path / "uploads"


def village_id(demo, name="Depalpur"):
    return demo.rows("SELECT id FROM villages WHERE name = %s", name)[0]["id"]


def first_field(demo, phone):
    return demo.rows("SELECT * FROM fields WHERE farmer_id = %s ORDER BY id", demo.people[phone])[0]


def send_photo(demo, client, phone, booking_id, content):
    headers = {"Authorization": f"Bearer {create_token(demo.people[phone])}",
               "Content-Type": "image/jpeg"}
    return client.post(f"/api/jobs/{booking_id}/photo", headers=headers, content=content)


def test_the_finished_field_photo(demo, client, uploads):
    job = todays_job(demo)
    booking = {"id": job["booking_id"], "operator_id": job["operator_id"]}
    assert send_photo(demo, client, OPERATOR, booking["id"], JPG).status_code == 409
    start(demo, booking)
    assert send_photo(demo, client, "9826000006", booking["id"], JPG).status_code == 404
    assert send_photo(demo, client, STAFF, booking["id"], JPG).status_code == 403
    assert send_photo(demo, client, OPERATOR, booking["id"], b"<script>").status_code == 422
    too_big = JPG + b"0" * photos.MAX_BYTES
    assert send_photo(demo, client, OPERATOR, booking["id"], too_big).status_code == 422
    assert list(uploads.iterdir()) == []

    assert send_photo(demo, client, OPERATOR, booking["id"], JPG).status_code == 200
    assert send_photo(demo, client, OPERATOR, booking["id"], PNG).status_code == 200
    assert len(list(uploads.iterdir())) == 1
    assert end(demo, OPERATOR, booking["id"], 102, 3).status_code == 200

    path = f"/bookings/{booking['id']}"
    assert demo.call(FARMER, "GET", path).json()["has_photo"] is True
    shown = demo.call(FARMER, "GET", f"{path}/photo")
    assert (shown.content, shown.headers["content-type"]) == (PNG, "image/png")
    assert demo.call(OTHER, "GET", f"{path}/photo").status_code == 404


def test_a_typed_photo_reference_never_opens_a_file(demo, uploads):
    job = todays_job(demo)
    start(demo, {"id": job["booking_id"], "operator_id": job["operator_id"]})
    end(demo, OPERATOR, job["booking_id"], 102, 3, photo_reference="../.env")
    path = f"/bookings/{job['booking_id']}/photo"
    assert demo.call(FARMER, "GET", path).status_code == 404


def test_one_booking_has_everything_the_screen_shows(demo):
    made = demo.call(FARMER, "POST", "/bookings", {
        "field_id": first_field(demo, FARMER)["id"], "machine_type_id": demo.types["Seed Drill"],
        "start_at": f"{DAY}T08:00:00", "end_at": f"{DAY}T10:00:00",
    }).json()
    path = f"/bookings/{made['id']}"
    booking = demo.call(FARMER, "GET", path).json()
    assert (booking["machine_type_name"], booking["unit"], booking["acres"]) == ("Seed Drill", "acre", 3)
    assert booking["tractor_code"].startswith("TR-")
    assert booking["operator_name_hi"]
    assert (booking["delay_flag"], booking["has_photo"]) == (None, False)
    assert demo.call(OTHER, "GET", path).status_code == 404

    rain = {"village_ids": [village_id(demo)], "date": str(DAY)}
    demo.call(STAFF, "POST", "/alerts/rain", rain)
    assert demo.call(FARMER, "GET", path).json()["delay_flag"] == "rain"


def test_staff_must_choose_a_farmer(demo):
    body = {"field_id": 1, "machine_type_id": 1,
            "start_at": f"{DAY}T08:00:00", "end_at": f"{DAY}T10:00:00"}
    assert demo.call(STAFF, "POST", "/bookings", body).status_code == 400
    field = {"village_id": 1, "name": "New", "size": 1}
    assert demo.call(STAFF, "POST", "/fields", field).status_code == 400


def test_slots_show_codes_and_names(demo):
    query = (f"machine_type_id={demo.types['Seed Drill']}"
             f"&field_id={first_field(demo, FARMER)['id']}&date={DAY}")
    slot = demo.call(FARMER, "GET", f"/availability?{query}").json()["slots"][0]
    assert slot["machine_code"].startswith("SD-")
    assert slot["tractor_code"].startswith("TR-")
    assert slot["operator_name"] and slot["operator_name_hi"]


def test_edit_a_field(demo):
    path = f"/fields/{first_field(demo, FARMER)['id']}"
    body = {"name": "Renamed", "village_id": village_id(demo), "size": 4, "unit": "bigha"}
    assert demo.call(OTHER, "PATCH", path, body).status_code == 404
    saved = demo.call(FARMER, "PATCH", path, body).json()
    assert (saved["name"], saved["acres"], saved["village_name"]) == ("Renamed", 2.5, "Depalpur")
    assert demo.call(FARMER, "PATCH", path, {**body, "village_id": 99999}).status_code == 404


def test_a_new_farmer_can_log_in_with_the_pin(demo, client):
    body = {"name": "Naya Kisan", "phone": "9999900001", "village_id": 1,
            "field_name": "First", "size": 4, "unit": "acre"}
    farmer = demo.call(STAFF, "POST", "/farmers", body).json()
    assert len(farmer["pin"]) == 6
    login = client.post(
        "/api/auth/login", json={"phone": "9999900001", "password": farmer["pin"]}
    )
    assert login.json()["role"]["name"] == "farmer"
    fields = demo.rows("SELECT name, acres FROM fields WHERE farmer_id = %s", farmer["id"])
    assert fields == [{"name": "First", "acres": 4}]
    assert demo.call(STAFF, "POST", "/farmers", body).status_code == 409
    assert farmer["pin"] not in str(demo.rows("SELECT details FROM audit_logs WHERE module = 'users'"))
    found = demo.call(STAFF, "GET", "/farmers?search=9999900001").json()
    assert [row["id"] for row in found] == [farmer["id"]]
    assert "pin" not in found[0]


def test_a_farmer_is_not_saved_without_the_field(demo):
    body = {"name": "Naya", "phone": "9999900001", "village_id": 1, "field_name": "First"}
    assert demo.call(STAFF, "POST", "/farmers", body).status_code == 422
    demo.conn.execute("UPDATE permissions SET can_create = FALSE WHERE module = 'fields'")
    assert demo.call(STAFF, "POST", "/farmers", {**body, "size": 2}).status_code == 403
    assert demo.rows("SELECT id FROM users WHERE phone = '9999900001'") == []


def test_operator_leave(demo):
    operators = demo.call(STAFF, "GET", "/users/operators").json()
    assert len(operators) == 10
    assert "hourly_wage" not in operators[0]
    path = f"/users/{demo.people[OPERATOR]}/leave"
    assert demo.call(STAFF, "PATCH", path, {"on_leave": True}).json()["on_leave"] is True
    assert demo.book(FARMER, "Tractor + Rotavator").json()["operator_id"] != demo.people[OPERATOR]
    not_an_operator = f"/users/{demo.people[FARMER]}/leave"
    assert demo.call(STAFF, "PATCH", not_an_operator, {"on_leave": True}).status_code == 404


def test_reading_a_notification(demo):
    demo.book(FARMER, "Tractor + Rotavator")
    message = demo.call(FARMER, "GET", "/notifications").json()[0]
    path = f"/notifications/{message['id']}/read"
    assert demo.call(OTHER, "PATCH", path).status_code == 404
    assert demo.call(FARMER, "PATCH", path).json()["is_read"] is True
    assert len(demo.call(STAFF, "GET", "/notifications").json()) == 2
    assert demo.call(STAFF, "GET", "/notifications?mine=true").json() == []


def test_staff_messages(demo):
    def send(**target):
        body = {"type": "custom", "text_hi": "नमस्ते", "text_en": "Hello", **target}
        return demo.call(STAFF, "POST", "/messages/send", body)

    assert send(target_type="farmer").status_code == 422
    assert send(target_type="farmer", farmer_id=demo.people[STAFF]).status_code == 404
    assert send(target_type="booking", booking_id=99999).status_code == 404
    assert send(target_type="farmer", farmer_id=demo.people[FARMER]).json() == {"sent_count": 1}
    assert send(target_type="village", village_id=village_id(demo)).json() == {"sent_count": 2}
    booking = demo.book(OTHER, "Tractor + Rotavator").json()["id"]
    assert send(target_type="booking", booking_id=booking).json() == {"sent_count": 1}
    newest = demo.call(OTHER, "GET", "/notifications").json()[0]
    assert (newest["booking_id"], newest["text_en"]) == (booking, "Hello")
    assert [sms["phone"] for sms in demo.outgoing_sms()].count(FARMER) == 2


def test_remind_everyone_once(demo):
    owing = demo.rows("SELECT DISTINCT farmer_id FROM bills WHERE amount > paid_amount")
    assert demo.call(STAFF, "POST", "/bills/remind").json()["count"] == len(owing)
    sent = demo.rows("SELECT user_id FROM notifications WHERE type = 'reminder'")
    assert sorted(row["user_id"] for row in sent) == sorted(row["farmer_id"] for row in owing)


def test_a_bill_shows_how_it_was_worked_out(demo):
    bills = demo.call(STAFF, "GET", "/bills").json()["items"]
    hourly = next(bill for bill in bills if bill["stuck_hours"])
    worked = hourly["meter_end"] - hourly["meter_start"] - hourly["stuck_hours"]
    assert worked == pytest.approx(hourly["qty"])
    assert hourly["farmer_name"]
    payments = demo.call(STAFF, "GET", "/payments").json()
    assert all(payment["farmer_name"] for payment in payments)


def test_closed_callbacks_are_listed(demo):
    callback = demo.call(STAFF, "POST", "/callbacks", {"phone": KAILASH}).json()["id"]
    assert demo.call(STAFF, "GET", "/callbacks").json()[0]["farmer_name"] == "Kailash Sharma"
    demo.call(STAFF, "PATCH", f"/callbacks/{callback}", {"action": "no_booking"})
    assert demo.call(STAFF, "GET", "/callbacks").json() == []
    closed = demo.call(STAFF, "GET", "/callbacks?status=done").json()
    assert [row["id"] for row in closed] == [callback]


def test_the_job_screen_knows_the_current_meter(demo):
    job = todays_job(demo)
    assert job["engine_hours"] == float(demo.machine("TR-01")["engine_hours"])
    assert demo.call(ADMIN, "GET", "/repairs").json()[0]["reported_by_name"]
    start(demo, {"id": job["booking_id"], "operator_id": job["operator_id"]}, meter=450)
    demo.call(OPERATOR, "POST", f"/jobs/{job['booking_id']}/pause", {"reason": "stuck", "meter_reading": 460})
    shown = demo.call(OPERATOR, "GET", f"/jobs/{job['booking_id']}").json()
    assert (shown["start_meter"], shown["last_meter_reading"], shown["paused_meter"]) == (450, 460, 460)
