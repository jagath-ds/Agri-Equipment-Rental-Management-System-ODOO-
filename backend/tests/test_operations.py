import pytest

from tests.conftest import ADMIN, FARMER, OPERATOR, OTHER, OWNER, STAFF

KAILASH = "9826011004"
MAHESH = "9826011003"


def phone_of(demo, user_id):
    return demo.rows("SELECT phone FROM users WHERE id = %s", user_id)[0]["phone"]


def job_code(demo, booking_id):
    return demo.rows("SELECT job_code FROM bookings WHERE id = %s", booking_id)[0]["job_code"]


def start(demo, booking, meter=100):
    operator = phone_of(demo, booking["operator_id"])
    response = demo.call(operator, "POST", f"/jobs/{booking['id']}/start", {"meter_reading": meter})
    assert response.status_code == 200, response.text
    return operator


def end(demo, operator, booking_id, meter, acres, **extra):
    return demo.call(operator, "POST", f"/jobs/{booking_id}/end", {
        "meter_reading": meter, "actual_acres": acres,
        "confirmation_code": job_code(demo, booking_id), **extra,
    })


def todays_job(demo):
    jobs = demo.call(OPERATOR, "GET", "/jobs").json()
    assert len(jobs) == 1
    return jobs[0]


def test_the_full_loop_from_booking_to_payment(demo):
    booking = demo.book(KAILASH, "Combine Harvester").json()
    path = f"/jobs/{booking['id']}"
    operator = start(demo, booking, meter=118)
    assert demo.machine("CH-02")["status"] == "busy"
    assert demo.call(KAILASH, "PATCH", f"/bookings/{booking['id']}/cancel").status_code == 400

    assert demo.call(operator, "POST", f"{path}/pause", {"reason": "stuck"}).status_code == 200
    assert demo.call(operator, "GET", path).json()["status"] == "paused"
    assert demo.call(operator, "POST", f"{path}/pause", {"reason": "stuck"}).status_code == 409
    assert demo.call(operator, "POST", f"{path}/resume").status_code == 200
    assert demo.call(operator, "POST", f"{path}/resume").status_code == 409

    assert end(demo, operator, booking["id"], 121, 3, confirmation_code="0000").status_code == 400
    assert end(demo, operator, booking["id"], 100, 3).status_code == 422
    assert end(demo, operator, booking["id"], 121, 99).status_code == 422
    done = end(demo, operator, booking["id"], 121, 3).json()
    bill = done["bill"]
    assert (bill["qty"], bill["discount"], bill["amount"], bill["status"]) == (3, 600, 5400, "unpaid")
    assert end(demo, operator, booking["id"], 121, 3).status_code == 409

    assert demo.machine("CH-02")["status"] == "available"
    assert [sms["phone"] for sms in demo.outgoing_sms()[-2:]] == [KAILASH, KAILASH]
    assert "5,400.00" in demo.outgoing_sms()[-2]["text"]
    assert all(len(sms["text"]) < 70 for sms in demo.outgoing_sms())
    types = [n["type"] for n in demo.call(KAILASH, "GET", "/notifications").json()]
    assert "straw_reaper" in types

    payment = {"bill_id": bill["id"], "amount": 2000, "mode": "upi"}
    assert demo.call(KAILASH, "POST", "/payments", payment).status_code == 403
    paid = demo.call(STAFF, "POST", "/payments", payment).json()["bill"]
    assert (paid["status"], paid["due_amount"]) == ("partly_paid", 3400)
    too_much = demo.call(STAFF, "POST", "/payments", {**payment, "amount": 3400.01})
    assert too_much.status_code == 409
    paid = demo.call(STAFF, "POST", "/payments", {**payment, "amount": 3400}).json()["bill"]
    assert (paid["status"], paid["due_amount"]) == ("paid", 0)
    mine = demo.call(KAILASH, "GET", "/payments").json()
    assert [row["amount"] for row in mine if row["bill_id"] == bill["id"]] == [3400, 2000]

    today = demo.call(OWNER, "GET", "/reports?period=today").json()["pnl"]
    assert (today["income"], today["collected"]) == (5400, 5400)


def test_the_stuck_hour_is_not_billed(demo):
    booking = demo.book(FARMER, "Tractor + Rotavator").json()
    operator = start(demo, booking, meter=120)
    path = f"/jobs/{booking['id']}"
    demo.call(operator, "POST", f"{path}/pause", {"reason": "stuck"})
    demo.conn.execute(
        "UPDATE job_logs SET started_at = started_at - INTERVAL '5 hours', "
        "last_event_at = last_event_at - INTERVAL '1 hour', "
        "paused_at = paused_at - INTERVAL '1 hour' WHERE booking_id = %s", [booking["id"]],
    )
    assert demo.call(operator, "POST", f"{path}/resume").json()["stuck_minutes"] == 60
    bill = end(demo, operator, booking["id"], 124.6, 3).json()["bill"]
    assert (bill["qty"], bill["unit"], bill["amount"]) == (3.6, "hour", 3600)


def test_a_seed_drill_job_also_counts_for_the_tractor(demo):
    job = todays_job(demo)
    assert (job["machine_code"], job["tractor_code"], job["village_name"]) == (
        "SD-02", "TR-01", "Depalpur")
    assert "job_code" not in job
    before = {code: demo.machine(code)["engine_hours"] for code in ("SD-02", "TR-01")}
    booking = {"id": job["booking_id"], "operator_id": job["operator_id"]}
    start(demo, booking, meter=120)
    assert {demo.machine(code)["status"] for code in before} == {"busy"}

    bill = end(demo, OPERATOR, job["booking_id"], 124.6, 3).json()["bill"]
    assert bill["amount"] == 2700
    for code, hours in before.items():
        assert float(demo.machine(code)["engine_hours"] - hours) == 4.6
        assert demo.machine(code)["status"] == "available"


def test_the_tractors_own_meter_is_believed(demo):
    booking = demo.book(FARMER, "Tractor + Rotavator").json()
    operator = start(demo, booking, meter=430)
    end(demo, operator, booking["id"], 433, 3)
    code = booking["machine_code"]
    assert demo.machine(code)["engine_hours"] == 433


def test_a_job_that_reaches_the_service_limit_blocks_the_machine(demo):
    job = todays_job(demo)
    demo.conn.execute("UPDATE machines SET service_due_at_hours = engine_hours + 1 WHERE code = 'TR-01'")
    start(demo, {"id": job["booking_id"], "operator_id": job["operator_id"]}, meter=10)
    end(demo, OPERATOR, job["booking_id"], 12, 3)
    assert demo.machine("TR-01")["status"] == "in_repair"
    path = f"/machines/{demo.machines['TR-01']}"
    serviced = demo.call(STAFF, "PATCH", path, {"mark_serviced": True, "status": "available"}).json()
    assert (serviced["status"], serviced["service_warning"]) == ("available", False)


def test_who_may_see_and_run_jobs(demo):
    job_id = todays_job(demo)["booking_id"]
    someone_else = "9826000006"
    for phone in (STAFF, OWNER, ADMIN):
        assert [job["booking_id"] for job in demo.call(phone, "GET", "/jobs").json()] == [job_id]
    assert demo.call(someone_else, "GET", "/jobs").json() == []
    assert demo.call(someone_else, "GET", f"/jobs/{job_id}").status_code == 404
    meter = {"meter_reading": 1}
    assert demo.call(someone_else, "POST", f"/jobs/{job_id}/start", meter).status_code == 404
    assert demo.call(STAFF, "POST", f"/jobs/{job_id}/start", meter).status_code == 403
    assert demo.call(FARMER, "GET", "/jobs").status_code == 403


def test_a_running_job_stays_on_the_list_after_midnight(demo):
    booking = demo.book(FARMER, "Tractor + Rotavator").json()
    operator = phone_of(demo, booking["operator_id"])
    assert booking["id"] not in [j["booking_id"] for j in demo.call(operator, "GET", "/jobs").json()]
    start(demo, booking)
    assert booking["id"] in [j["booking_id"] for j in demo.call(operator, "GET", "/jobs").json()]


def test_a_breakdown_during_a_job(demo):
    job = todays_job(demo)
    later = demo.book(OTHER, "Tractor + Rotavator").json()
    assert later["machine_code"] == "TR-01"
    start(demo, {"id": job["booking_id"], "operator_id": job["operator_id"]})

    report = {"machine_id": demo.machines["TR-01"], "type": "breakdown", "issue": "Oil leak"}
    sent = len(demo.outgoing_sms())
    repair = demo.call(OPERATOR, "POST", "/repairs", report).json()
    assert repair["related_booking_id"] == job["booking_id"]
    assert (repair["machine_status"], repair["notified_count"]) == ("in_repair", 1)
    assert [sms["phone"] for sms in demo.outgoing_sms()[sent:]] == [OTHER]
    assert demo.call("9826000006", "POST", "/repairs", report).status_code == 404

    end(demo, OPERATOR, job["booking_id"], 104, 3)
    assert demo.machine("TR-01")["status"] == "in_repair"
    assert demo.machine("SD-02")["status"] == "available"

    done_path = f"/repairs/{repair['id']}/done"
    assert demo.call(OPERATOR, "POST", done_path, {}).status_code == 403
    done = demo.call(STAFF, "POST", done_path, {"cost": 4200}).json()
    assert (done["status"], done["cost"], done["machine_status"]) == ("done", 4200, "available")
    assert demo.call(STAFF, "POST", done_path, {}).status_code == 409


def test_a_service_resets_the_hours(demo):
    ch = demo.machines["CH-01"]
    assert demo.machine("CH-01")["status"] == "in_repair"
    service = {"machine_id": ch, "type": "service", "issue": "Oil and filters", "cost": 5000}
    assert demo.call(OPERATOR, "POST", "/repairs", service).status_code == 403
    repair = demo.call(STAFF, "POST", "/repairs", service).json()
    assert demo.call(STAFF, "POST", "/repairs", service).status_code == 409
    assert demo.call(STAFF, "POST", f"/repairs/{repair['id']}/done", {}).json()["cost"] == 5000
    machine = demo.machine("CH-01")
    assert (machine["status"], float(machine["service_due_at_hours"])) == ("available", 800.5)


def test_marking_serviced_does_not_hide_an_open_breakdown(demo):
    path = f"/machines/{demo.machines['TR-07']}"
    body = {"mark_serviced": True, "status": "available"}
    assert demo.call(STAFF, "PATCH", path, body).json()["status"] == "in_repair"


def test_the_late_damaged_sprayer_from_the_plan(demo):
    rental = demo.call(STAFF, "GET", "/tools").json()["rentals"][0]
    assert (rental["tool_code"], rental["late_days"]) == ("SP-05", 3)
    path = f"/tools/rentals/{rental['rental_id']}/checkin"
    body = {"condition_in": "Cracked nozzle", "damage_fee": 500}
    result = demo.call(STAFF, "POST", path, body).json()
    settlement = result["settlement"]
    assert [settlement[key] for key in ("rent", "late_fee", "damage_fee", "refund", "extra_to_khata")] == [
        600, 900, 500, 0, 1000]
    assert result["bill"]["amount"] == 1000
    assert result["machine_status"] == "in_repair"
    assert demo.call(STAFF, "POST", path, body).status_code == 409
    due = demo.call(MAHESH, "GET", "/bills").json()["summary"]["total_due"]
    assert due == 3200 + 1000
    assert demo.call(OWNER, "GET", "/reports?period=today").json()["pnl"]["income"] == 2000


def test_a_tool_returned_on_time(demo):
    out = {"machine_id": demo.machines["SP-01"], "farmer_id": demo.people[FARMER],
           "days_booked": 2, "condition_out": "Good"}
    rental = demo.call(STAFF, "POST", "/tools/checkout", out).json()
    assert demo.call(STAFF, "POST", "/tools/checkout", out).status_code == 409
    back = demo.call(STAFF, "POST", f"/tools/rentals/{rental['id']}/checkin", {"condition_in": "Good"})
    assert back.json()["settlement"]["refund"] == 400
    assert back.json()["bill"] is None
    assert demo.machine("SP-01")["status"] == "available"

    assert demo.call(STAFF, "POST", "/tools/checkout", {**out, "machine_id": 1}).status_code == 404
    to_staff = {**out, "farmer_id": demo.people[STAFF]}
    assert demo.call(STAFF, "POST", "/tools/checkout", to_staff).status_code == 404
    assert demo.call(FARMER, "POST", "/tools/checkout", out).status_code == 403


def test_diesel(demo):
    job = todays_job(demo)
    entry = {"machine_id": demo.machines["TR-01"], "booking_id": job["booking_id"],
             "litres": 12.5, "cost": 1150}
    saved = demo.call(OPERATOR, "POST", "/diesel", entry)
    assert (saved.status_code, saved.json()["litres"]) == (201, 12.5)
    assert saved.json()["id"] in [row["id"] for row in demo.call(OPERATOR, "GET", "/diesel").json()]
    other_operator = "9826000006"
    assert saved.json()["id"] not in [
        row["id"] for row in demo.call(other_operator, "GET", "/diesel").json()]
    assert demo.call(other_operator, "POST", "/diesel", entry).status_code == 404
    wrong_machine = {**entry, "machine_id": demo.machines["TR-02"]}
    assert demo.call(OPERATOR, "POST", "/diesel", wrong_machine).status_code == 409
    no_machine = {**entry, "machine_id": 99999, "booking_id": None}
    assert demo.call(OPERATOR, "POST", "/diesel", no_machine).status_code == 409


def test_bills_are_private_and_can_be_reminded(demo):
    bills = demo.call(STAFF, "GET", "/bills").json()
    assert bills["summary"]["count"] == len(bills["items"]) == 20
    unpaid = next(bill for bill in bills["items"] if bill["status"] == "unpaid")
    paid = next(bill for bill in bills["items"] if bill["status"] == "paid")
    owner_phone = phone_of(demo, unpaid["farmer_id"])
    stranger = FARMER if owner_phone != FARMER else OTHER
    assert demo.call(owner_phone, "GET", f"/bills/{unpaid['id']}").status_code == 200
    assert demo.call(stranger, "GET", f"/bills/{unpaid['id']}").status_code == 404
    mine = demo.call(stranger, "GET", "/bills").json()["items"]
    assert {bill["farmer_id"] for bill in mine} == {demo.people[stranger]}

    assert demo.call(STAFF, "POST", "/bills/remind", {"bill_id": unpaid["id"]}).json()["count"] == 1
    assert demo.outgoing_sms()[-1]["phone"] == owner_phone
    newest = demo.call(owner_phone, "GET", "/notifications").json()[0]
    assert newest["type"] == "reminder"
    assert demo.call(STAFF, "POST", "/bills/remind", {"bill_id": paid["id"]}).status_code == 409
    assert demo.call(FARMER, "POST", "/bills/remind", {"bill_id": unpaid["id"]}).status_code == 403


def test_times_are_indian_and_amounts_are_numbers(demo):
    bill = demo.call(STAFF, "GET", "/bills").json()["items"][0]
    assert bill["created_at"].endswith("+05:30")
    assert isinstance(bill["amount"], (int, float))
    job = todays_job(demo)
    assert job["start_at"].endswith("T08:00:00+05:30")


@pytest.mark.parametrize(
    "phone, path, body",
    [
        (OPERATOR, "/jobs/JOB/start", {"meter_reading": 10}),
        (OPERATOR, "/diesel", {"machine_id": 1, "litres": 5, "cost": 460}),
        (STAFF, "/repairs", {"machine_id": 1, "type": "breakdown", "issue": "Leak"}),
        (STAFF, "/repairs", {"machine_id": 2, "type": "service", "issue": "Oil"}),
        (STAFF, "/repairs/2/done", {"cost": 10}),
        (STAFF, "/tools/rentals/1/checkin", {"condition_in": "Bad", "damage_fee": 500}),
        (STAFF, "/payments", {"bill_id": 6, "amount": 10, "mode": "cash"}),
        (STAFF, "/bills/remind", {"bill_id": 6}),
    ],
)
def test_operations_save_everything_or_nothing(demo, monkeypatch, phone, path, body):
    def fail(*args):
        raise RuntimeError("history failed")

    tables = ("bookings", "job_logs", "machines", "repairs", "tool_rentals", "bills", "payments",
              "diesel_entries", "notifications", "sms_messages")

    def snapshot():
        return {name: demo.rows(f"SELECT * FROM {name} ORDER BY id") for name in tables}

    demo.book(FARMER, "Tractor + Rotavator")
    path = path.replace("JOB", str(todays_job(demo)["booking_id"]))
    before = snapshot()
    monkeypatch.setattr("core.audit.audit_q.insert_audit_log", fail)
    with pytest.raises(RuntimeError):
        demo.call(phone, "POST", path, body)
    assert snapshot() == before
