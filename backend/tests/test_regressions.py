from datetime import datetime, timedelta

import pytest

from config import IST
from services.sms import receive_sms
from tests.conftest import ADMIN, DAY, FARMER, OPERATOR, OTHER, OWNER, STAFF
from tests.test_operations import end, start, todays_job

NEXT_DAY = DAY + timedelta(days=1)
NEHA = "9826000005"
TRACTOR = "Tractor + Rotavator"


def history(demo, module, record_id):
    return demo.rows(
        "SELECT * FROM audit_logs WHERE module = %s AND record_id = %s ORDER BY id", module, record_id
    )


def inbox(demo, phone, kind):
    return demo.rows(
        "SELECT * FROM notifications WHERE user_id = %s AND type = %s ORDER BY id",
        demo.people[phone], kind,
    )


def change_machine(demo, phone, code, **values):
    return demo.call(phone, "PATCH", f"/machines/{demo.machines[code]}", values)


def open_callback(demo, phone="9999900001"):
    return demo.call(STAFF, "POST", "/callbacks", {"phone": phone}).json()["id"]


def todays_booking(demo):
    job = todays_job(demo)
    return {"id": job["booking_id"], "operator_id": job["operator_id"]}


def rain_alert(demo, day=DAY):
    village = demo.rows("SELECT id FROM villages WHERE name = 'Depalpur'")[0]["id"]
    body = {"village_ids": [village], "date": str(day)}
    return demo.call(STAFF, "POST", "/alerts/rain", body).json()["notified_count"]


def respond(demo, phone, notification_id, answer):
    path = f"/notifications/{notification_id}/respond"
    return demo.call(phone, "PATCH", path, {"response": answer})


def test_a_farmer_cannot_close_a_callback(demo):
    callback = open_callback(demo)
    assert demo.book(FARMER, TRACTOR, callback_id=callback).status_code == 403
    assert demo.rows("SELECT status FROM callbacks")[0]["status"] == "open"
    assert demo.rows("SELECT id FROM bookings WHERE start_at > %s", DAY) == []


def test_booking_from_a_callback_is_checked_and_logged(demo):
    assert demo.book(STAFF, TRACTOR, farmer=FARMER, callback_id=99999).status_code == 404
    callback = open_callback(demo)
    booking = demo.book(STAFF, TRACTOR, farmer=FARMER, callback_id=callback).json()
    saved = demo.rows("SELECT * FROM callbacks WHERE id = %s", callback)[0]
    assert (saved["status"], saved["booking_id"], saved["farmer_id"]) == (
        "done", booking["id"], demo.people[FARMER])
    assert history(demo, "callbacks", callback)[-1]["details"]["booking_id"] == booking["id"]
    again = demo.book(STAFF, TRACTOR, hour=12, farmer=FARMER, callback_id=callback)
    assert again.status_code == 409


def test_staff_limited_to_their_own_callbacks_cannot_use_another(demo):
    callback = demo.call(ADMIN, "POST", "/callbacks", {"phone": "9999900001"}).json()["id"]
    demo.conn.execute(
        "UPDATE permissions SET scope = 'own' WHERE module = 'callbacks' "
        "AND role_id = (SELECT id FROM roles WHERE name = 'staff')"
    )
    assert demo.book(STAFF, TRACTOR, farmer=FARMER, callback_id=callback).status_code == 404


@pytest.mark.parametrize("code", ["TR-07", "CH-01"])
@pytest.mark.parametrize("status", ["available", "busy"])
@pytest.mark.parametrize("phone", [STAFF, ADMIN])
def test_a_broken_or_overdue_machine_cannot_be_freed_by_hand(demo, code, status, phone):
    assert change_machine(demo, phone, code, status=status).status_code == 409
    assert demo.machine(code)["status"] == "in_repair"


def test_a_machine_in_a_job_cannot_be_marked_available(demo):
    start(demo, todays_booking(demo))
    assert change_machine(demo, STAFF, "TR-01", status="available").status_code == 409


def test_staff_can_clear_a_damaged_tool(demo):
    rental = demo.call(STAFF, "GET", "/tools").json()["rentals"][0]["rental_id"]
    body = {"condition_in": "Cracked", "damage_fee": 100}
    demo.call(STAFF, "POST", f"/tools/rentals/{rental}/checkin", body)
    assert demo.machine("SP-05")["status"] == "in_repair"
    assert change_machine(demo, STAFF, "SP-05", status="available").json()["status"] == "available"


def test_service_hours_need_a_service_schedule(demo):
    tool = {"type_id": demo.types["Sprayer"], "code": "SP-99", "service_due_at_hours": 50}
    assert demo.call(ADMIN, "POST", "/machines", tool).status_code == 400
    assert change_machine(demo, ADMIN, "SP-01", service_due_at_hours=50).status_code == 400
    assert change_machine(demo, ADMIN, "TR-02", service_due_at_hours=None).status_code == 400

    as_tool = change_machine(demo, ADMIN, "TR-05", type_id=demo.types["Sprayer"]).json()
    assert as_tool["service_due_at_hours"] is None
    as_tractor = change_machine(demo, ADMIN, "SP-01", type_id=demo.types[TRACTOR]).json()
    assert as_tractor["service_due_at_hours"] == 250

    path = f"/machine-types/{demo.types['Sprayer']}"
    assert demo.call(ADMIN, "PATCH", path, {"service_interval_hours": 100}).status_code == 409
    path = f"/machine-types/{demo.types[TRACTOR]}"
    assert demo.call(ADMIN, "PATCH", path, {"service_interval_hours": 300}).status_code == 200


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE machines SET service_due_at_hours = engine_hours WHERE code = 'TR-01'",
        "INSERT INTO repairs (machine_id, type, issue, reported_by) "
        "SELECT id, 'breakdown', 'Leak', 3 FROM machines WHERE code = 'TR-01'",
        "INSERT INTO repairs (machine_id, type, issue, reported_by) "
        "SELECT id, 'service', 'Oil', 3 FROM machines WHERE code = 'TR-01'",
    ],
)
def test_a_job_cannot_start_on_an_unfit_machine(demo, change):
    demo.conn.execute(change)
    assert demo.machine("TR-01")["status"] == "available"
    path = f"/jobs/{todays_booking(demo)['id']}/start"
    assert demo.call(OPERATOR, "POST", path, {"meter_reading": 10}).status_code == 409


@pytest.mark.parametrize("kind", ["confirm", "straw_reaper", "reminder", "bill", "breakdown"])
@pytest.mark.parametrize("answer", ["cancel", "reschedule", "keep"])
def test_only_alerts_can_be_answered(demo, kind, answer):
    booking = demo.book(FARMER, TRACTOR).json()
    message = inbox(demo, FARMER, "confirm")[0]["id"]
    demo.conn.execute("UPDATE notifications SET type = %s WHERE id = %s", [kind, message])
    assert respond(demo, FARMER, message, answer).status_code == 400
    saved = demo.rows("SELECT status FROM bookings WHERE id = %s", booking["id"])[0]
    assert saved["status"] == "booked"
    assert demo.rows("SELECT id FROM callbacks") == []


def test_reschedule_in_the_app_makes_one_logged_callback(demo):
    booking = demo.book(FARMER, TRACTOR).json()
    rain_alert(demo)
    alert = inbox(demo, FARMER, "rain")[0]["id"]
    for answer in ("reschedule", "keep", "reschedule"):
        assert respond(demo, FARMER, alert, answer).status_code == 200
    callbacks = demo.rows("SELECT * FROM callbacks")
    assert len(callbacks) == 1
    assert (callbacks[0]["phone"], callbacks[0]["farmer_id"], callbacks[0]["status"]) == (
        FARMER, demo.people[FARMER], "open")
    assert callbacks[0]["note"] == f"Wants a new date for booking #{booking['id']}"
    assert len(history(demo, "callbacks", callbacks[0]["id"])) == 1

    assert respond(demo, FARMER, alert, "cancel").status_code == 200
    assert respond(demo, FARMER, alert, "keep").status_code == 400


def test_the_bill_above_the_deposit_adds_up(demo):
    rental = demo.call(STAFF, "GET", "/tools").json()["rentals"][0]["rental_id"]
    body = {"condition_in": "Cracked", "damage_fee": 500}
    bill = demo.call(STAFF, "POST", f"/tools/rentals/{rental}/checkin", body).json()["bill"]
    assert bill["qty"] * bill["rate"] - bill["discount"] == bill["amount"] == 1000
    assert bill["unit"] == "lot"
    assert bill["description"] == (
        "Sprayer (SP-05): rent ₹600.00 + late fee ₹900.00 + damage ₹500.00 - deposit ₹1,000.00")


@pytest.mark.parametrize(
    "start_at, end_at",
    [
        ("2020-01-01T08:00:00", "2020-01-01T10:00:00"),
        (f"{DAY}T05:30:00", f"{DAY}T07:30:00"),
        (f"{DAY}T19:00:00", f"{DAY}T19:31:00"),
        (f"{DAY}T08:00:00", f"{DAY}T08:29:00"),
        (f"{DAY}T08:00:00", f"{NEXT_DAY}T10:00:00"),
        (f"{DAY}T22:00:00+00:00", f"{DAY}T23:00:00+00:00"),
    ],
)
def test_bookings_must_be_in_the_future_and_in_working_hours(demo, start_at, end_at):
    times = {"start_at": start_at, "end_at": end_at}
    assert demo.book(FARMER, TRACTOR, **times).status_code == 400
    booking = demo.book(FARMER, TRACTOR).json()
    path = f"/bookings/{booking['id']}/reschedule"
    assert demo.call(FARMER, "PATCH", path, times).status_code == 400


def test_the_whole_working_day_can_be_booked(demo):
    times = {"start_at": f"{DAY}T06:00:00", "end_at": f"{DAY}T19:30:00"}
    assert demo.book(FARMER, TRACTOR, **times).status_code == 201


def test_a_pause_longer_than_the_meter_does_not_block_the_job(demo):
    booking = demo.book(FARMER, TRACTOR).json()
    operator = start(demo, booking, meter=100)
    demo.call(operator, "POST", f"/jobs/{booking['id']}/pause", {"reason": "stuck"})
    demo.conn.execute(
        "UPDATE job_logs SET started_at = started_at - INTERVAL '3 hours', "
        "last_event_at = last_event_at - INTERVAL '2 hours', "
        "paused_at = paused_at - INTERVAL '2 hours' WHERE booking_id = %s", [booking["id"]],
    )
    done = end(demo, operator, booking["id"], 101, 3)
    assert done.status_code == 200
    result = done.json()
    assert (result["engine_hours"], result["billable_hours"], result["stuck_minutes"]) == (1, 0, 120)
    assert (result["bill"]["amount"], result["bill"]["status"]) == (0, "paid")


def test_an_acre_job_needs_more_than_zero_acres(demo):
    booking = todays_booking(demo)
    start(demo, booking)
    assert end(demo, OPERATOR, booking["id"], 102, 0).status_code == 422
    assert demo.rows("SELECT id FROM bills WHERE booking_id = %s", booking["id"]) == []
    assert end(demo, OPERATOR, booking["id"], 102, 1).status_code == 200


def test_a_free_job_is_already_paid(demo):
    demo.conn.execute("UPDATE users SET group_discount_pct = 100 WHERE phone = %s", [FARMER])
    booking = demo.book(FARMER, "Combine Harvester").json()
    operator = start(demo, booking)
    bill = end(demo, operator, booking["id"], 102, 3).json()["bill"]
    assert (bill["amount"], bill["status"]) == (0, "paid")


def test_the_farmer_sees_the_bill_in_the_app(demo):
    booking = todays_booking(demo)
    start(demo, booking)
    end(demo, OPERATOR, booking["id"], 102, 3)
    messages = inbox(demo, FARMER, "bill")
    assert len(messages) == 1
    assert "2,700.00" in messages[0]["text_en"]


def test_a_breakdown_tells_the_office_and_the_running_farmer_in_the_app(demo):
    running = todays_booking(demo)
    later = demo.book(OTHER, TRACTOR).json()
    demo.conn.execute(
        "INSERT INTO bookings (farmer_id, field_id, machine_type_id, machine_id, start_at, end_at, "
        "rate, job_code, queue_no, created_by) SELECT farmer_id, field_id, machine_type_id, "
        "machine_id, now() - INTERVAL '2 days', now() - INTERVAL '47 hours', rate, '1111', 1, "
        "created_by FROM bookings WHERE id = %s", [later["id"]],
    )
    start(demo, running)
    demo.conn.execute("UPDATE users SET is_active = FALSE WHERE phone = %s", [NEHA])
    sent = len(demo.outgoing_sms())
    report = {"machine_id": demo.machines["TR-01"], "type": "breakdown", "issue": "Oil leak"}
    repair = demo.call(OPERATOR, "POST", "/repairs", report).json()

    assert repair["notified_count"] == 1
    assert [row["booking_id"] for row in inbox(demo, OTHER, "repair")] == [later["id"]]
    for phone in (STAFF, OWNER):
        assert [row["text_en"] for row in inbox(demo, phone, "breakdown")] == [
            "Machine TR-01 broke down: Oil leak"]
    assert inbox(demo, NEHA, "breakdown") == []
    assert [row["booking_id"] for row in inbox(demo, FARMER, "breakdown")] == [running["id"]]
    assert inbox(demo, FARMER, "repair") == []
    assert [sms["phone"] for sms in demo.outgoing_sms()[sent:]] == [OTHER]


def test_rain_alerts_are_not_repeated_and_skip_running_jobs(demo):
    booking = demo.book(FARMER, TRACTOR).json()
    assert [rain_alert(demo), rain_alert(demo)] == [1, 0]
    assert len(inbox(demo, FARMER, "rain")) == 1

    demo.conn.execute("UPDATE notifications SET created_at = now() - INTERVAL '2 days'")
    assert rain_alert(demo) == 1
    status = demo.call(STAFF, "GET", f"/alerts/rain/status?date={DAY}").json()
    assert [row["booking_id"] for row in status["pending"]] == [booking["id"]]

    times = {"start_at": f"{NEXT_DAY}T08:00:00", "end_at": f"{NEXT_DAY}T10:00:00"}
    demo.call(STAFF, "PATCH", f"/bookings/{booking['id']}/reschedule", times)
    assert rain_alert(demo, NEXT_DAY) == 1

    start(demo, booking)
    demo.conn.execute("DELETE FROM notifications")
    assert rain_alert(demo, NEXT_DAY) == 0


def test_a_new_day_gives_a_new_queue_number(demo):
    first = demo.book(FARMER, TRACTOR).json()
    second = demo.book(OTHER, TRACTOR).json()
    assert (first["queue_no"], second["queue_no"]) == (1, 2)
    path = f"/bookings/{second['id']}/reschedule"

    same_day = {"start_at": f"{DAY}T14:00:00", "end_at": f"{DAY}T16:00:00"}
    assert demo.call(STAFF, "PATCH", path, same_day).json()["queue_no"] == 2
    next_day = {"start_at": f"{NEXT_DAY}T14:00:00", "end_at": f"{NEXT_DAY}T16:00:00"}
    assert demo.call(STAFF, "PATCH", path, next_day).json()["queue_no"] == 1
    assert demo.call(STAFF, "PATCH", path, same_day).json()["queue_no"] == 2
    assert all(len(sms["text"]) < 70 for sms in demo.outgoing_sms())


def test_the_next_free_slot_is_long_enough(demo):
    half_past = {"end_at": f"{DAY}T10:30:00"}
    assert demo.book(FARMER, "Combine Harvester", **half_past).status_code == 201
    refused = demo.book(OTHER, "Combine Harvester", **half_past).json()["next_free_slot"]
    length = datetime.fromisoformat(refused["end_at"]) - datetime.fromisoformat(refused["start_at"])
    assert length >= timedelta(hours=2, minutes=30)


def test_operators_cannot_choose_times_or_repair_cost(demo):
    past, machine = "2020-01-01T08:00:00", demo.machines["TR-01"]
    diesel = {"machine_id": machine, "litres": 5, "cost": 460, "recorded_at": past}
    report = {"machine_id": machine, "type": "breakdown", "issue": "Leak", "reported_at": past,
              "cost": 900}
    today = str(datetime.now(IST).date())
    assert demo.call(OPERATOR, "POST", "/diesel", diesel).json()["created_at"].startswith(today)
    repair = demo.call(OPERATOR, "POST", "/repairs", report).json()
    assert repair["created_at"].startswith(today)
    assert repair["cost"] == 0
    assert demo.call(STAFF, "POST", "/diesel", diesel).json()["created_at"].startswith("2020-01-01")


@pytest.mark.parametrize(
    "path, body",
    [
        ("/diesel", {"machine_id": 1, "litres": 5, "cost": 460, "recorded_at": "2999-01-01T08:00:00"}),
        ("/repairs", {"machine_id": 1, "type": "breakdown", "issue": "Leak",
                      "reported_at": "2999-01-01T08:00:00+05:30"}),
        ("/repairs/2/done", {"completed_at": "2999-01-01T08:00:00"}),
    ],
)
def test_nothing_can_be_recorded_in_the_future(demo, path, body):
    assert demo.call(STAFF, "POST", path, body).status_code == 422


def test_tools_take_no_diesel(demo):
    entry = {"machine_id": demo.machines["SP-01"], "litres": 5, "cost": 460}
    assert demo.call(STAFF, "POST", "/diesel", entry).status_code == 400


def test_only_farmers_get_fields_bookings_and_callback_links(demo):
    village = demo.rows("SELECT id FROM villages LIMIT 1")[0]["id"]
    field = {"farmer_id": demo.people[OPERATOR], "village_id": village, "name": "New", "size": 1}
    assert demo.call(STAFF, "POST", "/fields", field).status_code == 409
    assert demo.call(STAFF, "POST", "/callbacks", {"phone": OPERATOR}).json()["farmer_id"] is None

    demo.conn.execute("UPDATE users SET role_id = (SELECT id FROM roles WHERE name = 'operator') "
                      "WHERE phone = %s", [FARMER])
    assert demo.book(STAFF, TRACTOR, farmer=FARMER).status_code == 404


def test_sms_new_twice_makes_one_callback(demo):
    demo.book(FARMER, TRACTOR)
    for number in range(2):
        rain_alert(demo)
        receive_sms(f"new-{number}", FARMER, "NEW")
        demo.conn.execute("UPDATE notifications SET created_at = now() - INTERVAL '2 days'")
    assert len(demo.rows("SELECT id FROM callbacks")) == 1


def job_step(demo, operator, booking, step, **body):
    return demo.call(operator, "POST", f"/jobs/{booking['id']}/{step}", body or None)


def make_pause_two_hours_old(demo, booking):
    demo.conn.execute(
        "UPDATE job_logs SET started_at = started_at - INTERVAL '3 hours', "
        "last_event_at = last_event_at - INTERVAL '2 hours', "
        "paused_at = paused_at - INTERVAL '2 hours' WHERE booking_id = %s", [booking["id"]],
    )


@pytest.mark.parametrize(
    "resume_meter, end_meter, stuck_minutes, hours",
    [(103, 104, 0, 4), (104, 104.6, 60, 3.6), (103.1, 105, 6, 4.9)],
)
def test_only_engine_time_while_stuck_is_taken_off(demo, resume_meter, end_meter, stuck_minutes, hours):
    booking = demo.book(FARMER, TRACTOR).json()
    operator = start(demo, booking, meter=100)
    job_step(demo, operator, booking, "pause", reason="stuck", meter_reading=103)
    make_pause_two_hours_old(demo, booking)
    assert job_step(demo, operator, booking, "resume", meter_reading=102).status_code == 409
    resumed = job_step(demo, operator, booking, "resume", meter_reading=resume_meter).json()
    assert resumed["stuck_minutes"] == stuck_minutes
    result = end(demo, operator, booking["id"], end_meter, 3).json()
    assert (result["billable_hours"], result["bill"]["amount"]) == (hours, hours * 1000)


def test_ending_a_paused_job_uses_the_end_meter(demo):
    booking = demo.book(FARMER, TRACTOR).json()
    operator = start(demo, booking, meter=100)
    job_step(demo, operator, booking, "pause", reason="stuck", meter_reading=103)
    make_pause_two_hours_old(demo, booking)
    assert end(demo, operator, booking["id"], 103, 3).json()["bill"]["amount"] == 3000


@pytest.mark.parametrize("readings", [({"meter_reading": 103}, {}), ({}, {"meter_reading": 103})])
def test_one_missing_reading_falls_back_to_clock_time(demo, readings):
    at_pause, at_resume = readings
    booking = demo.book(FARMER, TRACTOR).json()
    operator = start(demo, booking, meter=100)
    job_step(demo, operator, booking, "pause", reason="stuck", **at_pause)
    make_pause_two_hours_old(demo, booking)
    assert job_step(demo, operator, booking, "resume", **at_resume).json()["stuck_minutes"] == 120
    assert end(demo, operator, booking["id"], 105, 3).json()["bill"]["amount"] == 3000


def test_readings_survive_a_second_pause_without_one(demo):
    booking = demo.book(FARMER, TRACTOR).json()
    operator = start(demo, booking, meter=100)
    job_step(demo, operator, booking, "pause", reason="stuck", meter_reading=102)
    job_step(demo, operator, booking, "resume", meter_reading=103)
    job_step(demo, operator, booking, "pause", reason="stuck")
    make_pause_two_hours_old(demo, booking)
    assert job_step(demo, operator, booking, "resume").json()["stuck_minutes"] == 180
    assert end(demo, operator, booking["id"], 106, 3).json()["bill"]["amount"] == 3000


def test_changing_late_days_needs_a_reason_and_is_logged(demo):
    rental = demo.call(STAFF, "GET", "/tools").json()["rentals"][0]["rental_id"]
    path = f"/tools/rentals/{rental}/checkin"
    waive = {"condition_in": "Good", "assessed_late_days": 0}
    assert demo.call(STAFF, "POST", path, waive).status_code == 422
    assert demo.call(STAFF, "POST", path, {**waive, "late_days_reason": "  "}).status_code == 422

    result = demo.call(STAFF, "POST", path, {**waive, "late_days_reason": "Shop was shut"}).json()
    assert (result["settlement"]["late_fee"], result["settlement"]["refund"]) == (0, 400)
    assert result["bill"] is None
    details = history(demo, "tools", rental)[-1]["details"]
    assert (details["counted_late_days"], details["late_days_reason"]) == (3, "Shop was shut")


def test_confirming_the_counted_late_days_needs_no_reason(demo):
    rental = demo.call(STAFF, "GET", "/tools").json()["rentals"][0]["rental_id"]
    body = {"condition_in": "Good", "assessed_late_days": 3}
    result = demo.call(STAFF, "POST", f"/tools/rentals/{rental}/checkin", body)
    assert result.json()["settlement"]["late_fee"] == 900


def test_overnight_breakdown_without_meter_does_not_zero_hourly_bill(demo):
    booking = demo.book(FARMER, TRACTOR).json()
    operator = start(demo, booking, meter=100)
    report = {"machine_id": booking["machine_id"], "type": "breakdown", "issue": "Belt snapped"}
    repair_id = demo.call(STAFF, "POST", "/repairs", report).json()["id"]
    demo.conn.execute(
        "UPDATE job_logs SET started_at = started_at - INTERVAL '20 hours', "
        "last_event_at = last_event_at - INTERVAL '18 hours', "
        "paused_at = paused_at - INTERVAL '18 hours' WHERE booking_id = %s", [booking["id"]],
    )
    assert demo.call(STAFF, "POST", f"/repairs/{repair_id}/done", {"cost": 500}).status_code == 200
    done = end(demo, operator, booking["id"], 102, 3).json()
    assert (done["billable_hours"], done["bill"]["amount"]) == (2, 2000)

    today = demo.call(OWNER, "GET", "/reports?period=today").json()
    op = next(row for row in today["operator_pay"] if row["id"] == booking["operator_id"])
    assert op["hours"] == 2
    mach = next(row for row in today["per_machine"] if row["code"] == booking["machine_code"])
    assert mach["hours"] == 2


def test_photo_reference_cannot_overwrite_real_uploaded_photo(demo, client, tmp_path, monkeypatch):
    from core.security import create_token
    from services import photos

    monkeypatch.setattr(photos, "UPLOADS", tmp_path / "uploads")
    job = todays_booking(demo)
    start(demo, job)
    jpg = b"\xff\xd8\xff\xe0" + b"0" * 64
    headers = {"Authorization": f"Bearer {create_token(job['operator_id'])}", "Content-Type": "image/jpeg"}
    assert client.post(f"/api/jobs/{job['id']}/photo", headers=headers, content=jpg).status_code == 200
    end(demo, OPERATOR, job["id"], 102, 3, photo_reference="typed.jpg")

    assert demo.call(FARMER, "GET", f"/bookings/{job['id']}").json()["has_photo"] is True
    assert demo.call(FARMER, "GET", f"/bookings/{job['id']}/photo").content == jpg


def test_machine_type_and_service_and_update_guards(demo):
    tractor_type = demo.types[TRACTOR]
    for bad in ({"unit": "acre"}, {"is_small_tool": True}, {"needs_tractor": True}):
        assert demo.call(ADMIN, "PATCH", f"/machine-types/{tractor_type}", bad).status_code == 409

    ch = demo.machines["CH-01"]
    service = {"machine_id": ch, "type": "service", "issue": "200h service"}
    assert demo.call(STAFF, "POST", "/repairs", service).status_code == 201
    assert change_machine(demo, STAFF, "CH-01", mark_serviced=True).status_code == 409

    assert change_machine(demo, ADMIN, "TR-01", engine_hours=1).status_code == 400
    overdue = change_machine(demo, ADMIN, "TR-04", engine_hours=600).json()
    assert overdue["status"] == "in_repair"
    assert change_machine(demo, ADMIN, "TR-01", type_id=demo.types["Seed Drill"]).status_code == 409


def test_availability_slots_respect_booking_id(demo):
    booking = demo.book(FARMER, "Combine Harvester").json()
    field_id = booking["field_id"]
    base = f"/availability?machine_type_id={demo.types['Combine Harvester']}&field_id={field_id}&date={DAY}"
    without_id = [s["start_at"][11:16] for s in demo.call(FARMER, "GET", base).json()["slots"]]
    with_id = [s["start_at"][11:16] for s in demo.call(FARMER, "GET", f"{base}&booking_id={booking['id']}").json()["slots"]]
    assert "08:00" not in without_id
    assert "08:00" in with_id


def test_cancel_booking_settles_alerts_closes_callback_and_tells_operator(demo):
    booking = demo.book(FARMER, TRACTOR).json()
    assert rain_alert(demo) == 1
    alert = inbox(demo, FARMER, "rain")[0]["id"]
    assert respond(demo, FARMER, alert, "reschedule").status_code == 200
    assert demo.call(STAFF, "GET", "/callbacks").json() != []

    assert demo.call(FARMER, "PATCH", f"/bookings/{booking['id']}/cancel").status_code == 200
    assert demo.call(STAFF, "GET", "/callbacks").json() == []
    status = demo.call(STAFF, "GET", f"/alerts/rain/status?date={DAY}").json()
    assert status["pending"] == []
    assert inbox(demo, FARMER, "rain")[0]["response"] == "reschedule"
    op_msgs = inbox(demo, demo.rows("SELECT phone FROM users WHERE id = %s", booking["operator_id"])[0]["phone"], "change")
    assert any("no longer assigned" in m["text_en"] for m in op_msgs)


def test_closed_callback_cannot_be_updated_again(demo):
    callback = open_callback(demo)
    assert demo.call(STAFF, "PATCH", f"/callbacks/{callback}", {"action": "no_booking"}).status_code == 200
    assert demo.call(STAFF, "PATCH", f"/callbacks/{callback}", {"action": "not_reachable"}).status_code == 409


def test_diesel_cannot_be_logged_on_cancelled_booking(demo):
    booking = demo.book(FARMER, TRACTOR).json()
    demo.call(STAFF, "PATCH", f"/bookings/{booking['id']}/cancel")
    entry = {"machine_id": booking["machine_id"], "booking_id": booking["id"], "litres": 5, "cost": 460}
    assert demo.call(STAFF, "POST", "/diesel", entry).status_code == 400


def test_field_update_guards_active_bookings(demo):
    job = todays_booking(demo)
    field_id = demo.rows("SELECT field_id FROM bookings WHERE id = %s", job["id"])[0]["field_id"]
    other_village = demo.rows("SELECT id FROM villages WHERE name = 'Sanwer'")[0]["id"]
    body = {"name": "Test", "village_id": other_village, "size": 3, "unit": "acre"}
    assert demo.call(FARMER, "PATCH", f"/fields/{field_id}", body).status_code == 409

    start(demo, job)
    same_village = demo.rows("SELECT id FROM villages WHERE name = 'Depalpur'")[0]["id"]
    shrink = {"name": "Test", "village_id": same_village, "size": 1, "unit": "acre"}
    assert demo.call(FARMER, "PATCH", f"/fields/{field_id}", shrink).status_code == 409


def test_subsidy_rejects_interest_and_reports_subsidies_received(demo):
    bad = {"type": "subsidy", "title": "S", "amount": 1000, "interest_part": 10, "due_date": str(DAY)}
    assert demo.call(OWNER, "POST", "/finances", bad).status_code == 400
    sub_id = demo.rows("SELECT id FROM finances WHERE type = 'subsidy' LIMIT 1")[0]["id"]
    assert demo.call(OWNER, "PATCH", f"/finances/{sub_id}", {"status": "received"}).status_code == 200
    pnl = demo.call(OWNER, "GET", "/reports?period=today").json()["pnl"]
    assert pnl["subsidies_received"] == 640000
    assert pnl["income"] == 0


def test_tools_summary_damage_collected_tracks_actual_payment(demo):
    rental = demo.call(STAFF, "GET", "/tools").json()["rentals"][0]["rental_id"]
    bill = demo.call(
        STAFF, "POST", f"/tools/rentals/{rental}/checkin",
        {"condition_in": "Cracked", "damage_fee": 500},
    ).json()["bill"]
    assert demo.call(OWNER, "GET", "/reports?period=today").json()["tools_summary"]["damage_collected"] == 0
    demo.call(STAFF, "POST", "/payments", {"bill_id": bill["id"], "amount": 1000, "mode": "upi"})
    assert demo.call(OWNER, "GET", "/reports?period=today").json()["tools_summary"]["damage_collected"] == 500


def test_receive_sms_keeps_incoming_row_even_if_handler_raises(demo, monkeypatch):
    def boom(*args):
        raise RuntimeError("boom")

    monkeypatch.setattr("services.sms.handle", boom)
    with pytest.raises(RuntimeError):
        receive_sms("err-1", FARMER, "BOOK ROTA 20-06")
    saved = demo.rows("SELECT direction, text FROM sms_messages WHERE gateway_message_id = 'err-1'")
    assert saved == [{"direction": "in", "text": "BOOK ROTA 20-06"}]


def test_public_farmer_self_registration(client, demo):
    villages = client.get("/api/auth/villages")
    assert villages.status_code == 200
    village_id = villages.json()[0]["id"]
    assert set(villages.json()[0].keys()) == {"id", "name", "district"}

    bad_village = client.post(
        "/api/auth/register",
        json={
            "name": "Test Kisan",
            "phone": "9999988881",
            "password": "secret",
            "village_id": 999999,
        },
    )
    assert bad_village.status_code == 400

    res = client.post(
        "/api/auth/register",
        json={
            "name": "Test Kisan",
            "phone": "9999988881",
            "password": "secret",
            "village_id": village_id,
            "preferred_lang": "en",
            "role": "admin",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["role"]["name"] == "farmer"

    me = client.get("/api/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["role"]["name"] == "farmer"
    assert me.json()["user"]["preferred_lang"] == "en"

    dup = client.post(
        "/api/auth/register",
        json={
            "name": "Duplicate Kisan",
            "phone": "9999988881",
            "password": "secret",
            "village_id": village_id,
        },
    )
    assert dup.status_code == 409

    audit = demo.rows(
        "SELECT details FROM audit_logs WHERE module = 'users' AND record_id = %s AND action = 'create'",
        body["user"]["id"],
    )
    assert audit[0]["details"]["source"] == "self_register"
    assert audit[0]["details"]["role"] == "farmer"
