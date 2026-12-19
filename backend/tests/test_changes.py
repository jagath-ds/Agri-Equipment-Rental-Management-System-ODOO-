from datetime import timedelta

import pytest

from services.sms import receive_sms
from tests.conftest import ADMIN, DAY, FARMER, OPERATOR, OTHER, OWNER, STAFF
from tests.test_operations import end, phone_of, start
from tests.test_regressions import TRACTOR, change_machine, inbox, rain_alert, respond, todays_booking


def field_of(demo, phone):
    return demo.rows("SELECT id FROM fields WHERE farmer_id = %s ORDER BY id", demo.people[phone])[0]["id"]


def book_time(demo, phone, machine, start_at, end_at):
    return demo.book(phone, machine, start_at=f"{DAY}T{start_at}:00", end_at=f"{DAY}T{end_at}:00")


def check(demo, phone, machine, start_at, end_at, extra=""):
    query = (f"machine_type_id={demo.types[machine]}&field_id={field_of(demo, phone)}"
             f"&start_at={DAY}T{start_at}:00&end_at={DAY}T{end_at}:00{extra}")
    return demo.call(phone, "GET", f"/availability/check?{query}")


def free_windows(demo, phone, machine, extra=""):
    query = f"machine_type_id={demo.types[machine]}&field_id={field_of(demo, phone)}&date={DAY}{extra}"
    free = demo.call(phone, "GET", f"/availability?{query}").json()["free"]
    return [(window["start_at"][11:16], window["end_at"][11:16]) for window in free]


def leave(demo, operator_id, on_leave=True, phone=STAFF):
    return demo.call(phone, "PATCH", f"/users/{operator_id}/leave", {"on_leave": on_leave})


def pause(demo, operator, booking_id, **body):
    return demo.call(operator, "POST", f"/jobs/{booking_id}/pause", {"reason": "breakdown", **body})


@pytest.mark.parametrize("times", [("06:00", "19:30"), ("09:10", "14:35"), ("19:00", "19:30")])
def test_a_farmer_chooses_any_time(demo, times):
    assert check(demo, FARMER, "Combine Harvester", *times).json()["available"] is True
    booking = book_time(demo, FARMER, "Combine Harvester", *times)
    assert booking.status_code == 201
    assert (booking.json()["start_at"][11:16], booking.json()["end_at"][11:16]) == times


def test_free_times_shrink_around_a_long_booking(demo):
    assert free_windows(demo, OTHER, "Combine Harvester") == [("06:00", "19:30")]
    booking = book_time(demo, FARMER, "Combine Harvester", "09:00", "14:00").json()
    assert free_windows(demo, OTHER, "Combine Harvester") == [("06:00", "08:30"), ("14:30", "19:30")]

    busy = check(demo, OTHER, "Combine Harvester", "10:00", "13:15").json()
    assert busy["available"] is False
    assert busy["next_free_slot"]["start_at"] == f"{DAY}T14:30:00+05:30"
    assert busy["next_free_slot"]["end_at"] == f"{DAY}T17:45:00+05:30"
    refused = book_time(demo, OTHER, "Combine Harvester", "08:00", "15:00")
    assert refused.status_code == 409

    mine = f"&booking_id={booking['id']}"
    assert check(demo, FARMER, "Combine Harvester", "10:00", "13:15", mine).json()["available"] is True
    assert free_windows(demo, FARMER, "Combine Harvester", mine) == [("06:00", "19:30")]
    assert check(demo, OTHER, "Combine Harvester", "10:00", "13:15", mine).status_code == 404


def test_the_time_check_names_the_machine_and_explains_bad_times(demo):
    answer = check(demo, FARMER, "Seed Drill", "08:00", "11:20").json()
    assert answer["machine_code"].startswith("SD-")
    assert answer["tractor_code"].startswith("TR-")
    assert answer["operator_name"]
    late = check(demo, FARMER, "Seed Drill", "18:00", "20:00")
    assert late.status_code == 400
    assert "06:00 and 19:30" in late.json()["detail"]


def test_leave_moves_the_jobs_to_another_operator(demo):
    booking = demo.book(FARMER, TRACTOR).json()
    away = booking["operator_id"]
    result = leave(demo, away).json()
    assert (result["on_leave"], result["jobs_left"]) == (True, 0)
    assert result["moved_jobs"] >= 1
    saved = demo.rows("SELECT * FROM bookings WHERE id = %s", booking["id"])[0]
    assert saved["operator_id"] != away
    assert saved["machine_id"] == booking["machine_id"]
    assert demo.rows(
        "SELECT id FROM bookings WHERE operator_id = %s AND status = 'booked' AND end_at > now()", away
    ) == []
    assert len(inbox(demo, FARMER, "change")) >= 1
    assert "new job" in inbox(demo, phone_of(demo, saved["operator_id"]), "change")[0]["text_en"]
    name = check(demo, FARMER, "Combine Harvester", "08:00", "10:00").json()["operator_name"]
    assert name != demo.rows("SELECT name FROM users WHERE id = %s", away)[0]["name"]


def test_leave_without_a_free_operator_is_shown_to_the_office(demo):
    booking = demo.book(FARMER, TRACTOR).json()
    demo.conn.execute(
        "UPDATE users SET on_leave = TRUE WHERE id <> %s "
        "AND role_id = (SELECT id FROM roles WHERE name = 'operator')", [booking["operator_id"]],
    )
    assert leave(demo, booking["operator_id"]).json()["jobs_left"] >= 1
    assert free_windows(demo, OTHER, TRACTOR) == []
    assert demo.book(OTHER, TRACTOR, hour=14).status_code == 409
    path = f"/bookings/{booking['id']}"
    assert demo.call(STAFF, "GET", path).json()["needs_move"] is True
    assert f"#{booking['id']}" in inbox(demo, STAFF, "change")[0]["text_en"]
    assert demo.call(STAFF, "PATCH", f"{path}/move").status_code == 409

    somebody = demo.rows("SELECT id FROM users WHERE phone = '9826000006'")[0]["id"]
    leave(demo, somebody, on_leave=False)
    moved = demo.call(STAFF, "PATCH", f"{path}/move").json()
    assert (moved["operator_id"], moved["needs_move"]) == (somebody, False)
    assert moved["start_at"] == booking["start_at"]


def test_an_operator_in_a_job_cannot_go_on_leave(demo):
    job = todays_booking(demo)
    start(demo, job)
    assert leave(demo, job["operator_id"]).status_code == 409
    path = f"/users/{job['operator_id']}"
    assert demo.call(ADMIN, "PATCH", path, {"is_active": False}).status_code == 409


def test_deactivating_an_operator_also_moves_the_jobs(demo):
    booking = demo.book(FARMER, TRACTOR).json()
    path = f"/users/{booking['operator_id']}"
    assert demo.call(ADMIN, "PATCH", path, {"is_active": False}).json()["is_active"] is False
    saved = demo.call(FARMER, "GET", f"/bookings/{booking['id']}").json()
    assert saved["operator_id"] != booking["operator_id"]


def test_a_breakdown_stops_the_job_until_the_machine_is_repaired(demo):
    job = todays_booking(demo)
    path = f"/jobs/{job['id']}"
    start(demo, job)
    assert pause(demo, OPERATOR, job["id"]).status_code == 422
    assert pause(demo, OPERATOR, job["id"], machine_id=demo.machines["CH-02"]).status_code == 422
    assert demo.call(OPERATOR, "GET", path).json()["status"] == "in_progress"

    tractor = demo.machines["TR-01"]
    paused = pause(demo, OPERATOR, job["id"], machine_id=tractor, issue="Oil leak", meter_reading=101)
    assert paused.status_code == 200
    assert demo.machine("TR-01")["status"] == "in_repair"
    shown = demo.call(OPERATOR, "GET", path).json()
    assert (shown["status"], shown["pause_reason"], shown["blocked_by"]) == ("paused", "breakdown", "TR-01")
    assert inbox(demo, STAFF, "breakdown")[0]["text_en"] == "Machine TR-01 broke down: Oil leak"
    assert len(inbox(demo, OWNER, "breakdown")) == 1

    resume = {"meter_reading": 101}
    assert demo.call(OPERATOR, "POST", f"{path}/resume", resume).status_code == 409
    repair = paused.json()["repair_id"]
    assert demo.call(STAFF, "POST", f"/repairs/{repair}/done", {"cost": 700}).status_code == 200
    assert demo.machine("TR-01")["status"] == "busy"
    assert "You can resume" in inbox(demo, OPERATOR, "change")[-1]["text_en"]
    assert demo.call(OPERATOR, "POST", f"{path}/resume", resume).status_code == 200
    assert end(demo, OPERATOR, job["id"], 103, 3).status_code == 200


def test_one_machine_needs_no_choice(demo):
    booking = demo.book(FARMER, TRACTOR).json()
    operator = start(demo, booking)
    assert pause(demo, operator, booking["id"]).json()["repair_id"]
    assert demo.machine(booking["machine_code"])["status"] == "in_repair"


def test_the_rest_of_a_broken_job_goes_to_the_office(demo):
    job = todays_booking(demo)
    start(demo, job)
    pause(demo, OPERATOR, job["id"], machine_id=demo.machines["SD-02"])
    bill = end(demo, OPERATOR, job["id"], 101, 1.25).json()["bill"]
    assert bill["amount"] == 1125
    callback = demo.call(STAFF, "GET", "/callbacks").json()[0]
    assert (callback["phone"], callback["note"]) == (
        FARMER, f"Breakdown stopped job #{job['id']}. 1.75 acres left to book.")
    assert demo.machine("SD-02")["status"] == "in_repair"
    assert demo.machine("TR-01")["status"] == "available"


def test_a_broken_job_with_no_work_done_can_be_closed(demo):
    job = todays_booking(demo)
    start(demo, job)
    pause(demo, OPERATOR, job["id"], machine_id=demo.machines["SD-02"])
    bill = end(demo, OPERATOR, job["id"], 100, 0).json()["bill"]
    assert (bill["amount"], bill["status"]) == (0, "paid")


def test_a_breakdown_reported_by_staff_also_stops_the_job(demo):
    job = todays_booking(demo)
    start(demo, job)
    report = {"machine_id": demo.machines["TR-01"], "type": "breakdown", "issue": "Smoke"}
    demo.call(STAFF, "POST", "/repairs", report)
    shown = demo.call(OPERATOR, "GET", f"/jobs/{job['id']}").json()
    assert (shown["status"], shown["pause_reason"]) == ("paused", "breakdown")
    assert demo.call(OPERATOR, "POST", f"/jobs/{job['id']}/resume").status_code == 409


def test_one_operator_runs_one_job_at_a_time(demo):
    first = todays_booking(demo)
    start(demo, first)
    second = demo.book(FARMER, TRACTOR).json()
    demo.conn.execute(
        "UPDATE bookings SET operator_id = %s WHERE id = %s", [first["operator_id"], second["id"]]
    )
    demo.conn.execute("UPDATE machines SET status = 'available'")
    answer = demo.call(OPERATOR, "POST", f"/jobs/{second['id']}/start", {"meter_reading": 1})
    assert (answer.status_code, answer.json()["detail"]) == (409, "End your running job first")


def test_staff_move_a_booking_off_a_broken_machine(demo):
    booking = demo.book(OTHER, "Seed Drill").json()
    path = f"/bookings/{booking['id']}"
    assert demo.call(STAFF, "PATCH", f"{path}/move").status_code == 400
    report = {"machine_id": booking["tractor_id"], "type": "breakdown", "issue": "Clutch"}
    demo.call(STAFF, "POST", "/repairs", report)
    broken = demo.call(STAFF, "GET", path).json()
    assert (broken["needs_move"], broken["delay_flag"]) == (True, "repair")
    assert demo.call(OTHER, "PATCH", f"{path}/move").status_code == 403

    moved = demo.call(STAFF, "PATCH", f"{path}/move").json()
    assert moved["tractor_id"] != booking["tractor_id"]
    assert (moved["machine_id"], moved["operator_id"]) == (booking["machine_id"], booking["operator_id"])
    assert (moved["needs_move"], moved["delay_flag"], moved["start_at"]) == (False, None, booking["start_at"])
    text = demo.outgoing_sms()[-1]
    assert (text["phone"], len(text["text"]) < 70) == (OTHER, True)


def test_the_office_hears_when_a_service_is_due(demo):
    job = todays_booking(demo)
    demo.conn.execute("UPDATE machines SET service_due_at_hours = engine_hours + 1 WHERE code = 'TR-01'")
    start(demo, job)
    end(demo, OPERATOR, job["id"], 102, 3)
    assert inbox(demo, STAFF, "service")[0]["text_en"].startswith("Machine TR-01 is due for service")
    assert change_machine(demo, STAFF, "TR-01", mark_serviced=True).json()["status"] == "available"


@pytest.mark.parametrize("by_sms", [True, False])
def test_rain_from_alert_to_new_time(demo, by_sms):
    booking = demo.book(FARMER, TRACTOR).json()
    assert rain_alert(demo) == 1
    if by_sms:
        receive_sms("rain-1", FARMER, "NEW")
    else:
        respond(demo, FARMER, inbox(demo, FARMER, "rain")[0]["id"], "reschedule")
    assert len(demo.call(STAFF, "GET", "/callbacks").json()) == 1

    next_day = DAY + timedelta(days=1)
    times = {"start_at": f"{next_day}T07:15:00", "end_at": f"{next_day}T12:45:00"}
    moved = demo.call(FARMER, "PATCH", f"/bookings/{booking['id']}/reschedule", times).json()
    assert moved["start_at"] == f"{next_day}T07:15:00+05:30"
    assert demo.call(STAFF, "GET", "/callbacks").json() == []


def test_a_new_time_answers_a_waiting_alert(demo):
    booking = demo.book(FARMER, TRACTOR).json()
    rain_alert(demo)
    times = {"start_at": f"{DAY}T13:00:00", "end_at": f"{DAY}T16:40:00"}
    moved = demo.call(FARMER, "PATCH", f"/bookings/{booking['id']}/reschedule", times).json()
    assert moved["delay_flag"] is None
    assert inbox(demo, FARMER, "rain")[0]["response"] == "reschedule"
