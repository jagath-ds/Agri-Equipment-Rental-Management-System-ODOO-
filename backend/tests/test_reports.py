from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

from config import IST
from core.errors import BadRequest
from queries.common import insert_row
from services import reports
from services.csv_export import safe_cell
from services.reports import Period

DAY = date(2001, 5, 10)
PERIOD = Period(DAY, DAY)
START = datetime(2001, 5, 10, 8, tzinfo=IST)


@pytest.fixture
def job(t):
    tractor = insert_row(t.conn, "machines", {"type_id": t.machine_type, "code": "TEST-TR"})
    operator = insert_row(t.conn, "users", {
        "name": "Test Operator", "phone": "0000000021", "password_hash": "x",
        "role_id": t.roles["operator"], "hourly_wage": 200,
    })
    t.conn.execute(
        "UPDATE bookings SET tractor_id = %s, operator_id = %s WHERE id = %s",
        [tractor, operator, t.booking],
    )
    insert_row(t.conn, "job_logs", {
        "booking_id": t.booking, "started_at": START, "ended_at": START + timedelta(hours=4),
        "start_meter": 100, "end_meter": 104, "stuck_minutes": 60,
    })
    bill = insert_row(t.conn, "bills", {
        "farmer_id": t.farmer, "booking_id": t.booking, "description": "Job", "qty": 3,
        "unit": "hour", "rate": 1000, "amount": 3000, "paid_amount": 1000,
        "status": "partly_paid", "created_at": START,
    })
    for amount in (400, 600):
        insert_row(t.conn, "payments", {
            "bill_id": bill, "amount": amount, "mode": "cash",
            "received_by": t.staff, "created_at": START,
        })
    for cost in (300, 200):
        insert_row(t.conn, "diesel_entries", {
            "machine_id": t.machine, "litres": 5, "cost": cost,
            "added_by": operator, "created_at": START,
        })
    for cost in (50, 100, 150):
        insert_row(t.conn, "repairs", {
            "machine_id": t.machine, "type": "service", "issue": "Oil", "cost": cost,
            "status": "done", "reported_by": t.staff, "created_at": START,
            "completed_at": START + timedelta(hours=1),
        })
    insert_row(t.conn, "finances", {
        "type": "loan_emi", "machine_id": t.machine, "title": "EMI", "amount": 500,
        "interest_part": 100, "due_date": DAY, "status": "paid", "paid_at": START,
    })
    return operator


def machine_row(t, code, period=PERIOD):
    return next(row for row in reports.get_machine_report(t.conn, period) if row["code"] == code)


def test_machine_profit_is_not_multiplied_by_joins(t, job):
    row = machine_row(t, "TEST-01")
    assert (row["income"], row["collected"]) == (3000, 1000)
    assert (row["diesel"], row["repairs"], row["op_pay"], row["emis"]) == (500, 300, 800, 500)
    assert (row["cost"], row["profit"]) == (2100, 900)


def test_utilization_leaves_out_repair_days(t, job):
    two_days = Period(DAY, DAY + timedelta(days=1))
    row = machine_row(t, "TEST-01", two_days)
    assert (row["hours"], row["repair_days"], row["utilization"]) == (4, 1, 40)
    assert row["idle"] is False
    assert machine_row(t, "TEST-01")["utilization"] == 0


def test_the_pulling_tractor_is_not_idle_and_is_not_charged_twice(t, job):
    row = machine_row(t, "TEST-TR")
    assert (row["hours"], row["utilization"], row["idle"]) == (4, 40, False)
    assert (row["income"], row["op_pay"]) == (0, 0)


def test_profit_and_loss(t, job):
    result = reports.get_profit_loss(t.conn, PERIOD)
    assert (result["income"], result["collected"], result["total_cost"]) == (3000, 1000, 2100)
    assert (result["profit"], result["true_profit"]) == (900, 1300)


def test_operator_pay_includes_stuck_time(t, job):
    row = next(r for r in reports.get_operator_pay(t.conn, PERIOD) if r["id"] == job)
    assert (row["hours"], row["pay"]) == (4, 800)


def test_other_days_are_empty(t, job):
    day_before = Period(DAY - timedelta(days=1), DAY - timedelta(days=1))
    assert reports.get_profit_loss(t.conn, day_before)["income"] == 0
    assert machine_row(t, "TEST-01", day_before)["idle"] is True


def test_dues_use_the_home_village_and_show_oldest_first(t, job):
    t.conn.execute("UPDATE users SET village_id = %s WHERE id = %s", [t.village, t.farmer])
    farmer = reports.get_dues_by_farmer(t.conn)[0]
    assert (farmer["farmer_id"], farmer["due_amount"]) == (t.farmer, 2000)
    village = reports.get_dues_by_village(t.conn)[0]
    assert (village["village"], village["farmers"], village["due_amount"]) == ("Testpur", 1, 2000)


def test_dashboard_and_csv_routes(t, job):
    dates = "from_date=2001-05-10&to_date=2001-05-10"
    dashboard = t.get(f"/api/reports?{dates}", t.admin).json()
    assert dashboard["pnl"]["profit"] == 900
    assert dashboard["total_dues"] >= 2000
    response = t.get(f"/api/reports/machines?{dates}&format=csv", t.admin)
    assert response.headers["content-type"].startswith("text/csv")
    header, *lines = response.content.decode("utf-8-sig").splitlines()
    assert header.startswith("code,name,income,collected")
    assert any(line.startswith("TEST-01,Test type,3000.00,1000.00") for line in lines)


@pytest.mark.parametrize(
    "path",
    ["", "/machines", "/operator-pay", "/profit-loss", "/dues/farmers", "/dues/villages",
     "/service-due"],
)
def test_every_report_opens_for_admin_only(t, path):
    assert t.get(f"/api/reports{path}", t.admin).status_code == 200
    assert t.get(f"/api/reports{path}", t.staff).status_code == 403


def test_service_due(t):
    rows = {row["code"]: row for row in t.get("/api/reports/service-due", t.admin).json()}
    assert rows["TEST-01"]["blocked"] is False
    t.conn.execute("UPDATE machines SET engine_hours = 200 WHERE id = %s", [t.machine])
    rows = {row["code"]: row for row in t.get("/api/reports/service-due", t.admin).json()}
    assert rows["TEST-01"]["blocked"] is True


@pytest.mark.parametrize(
    "today, start",
    [
        (date(2026, 6, 1), date(2026, 6, 1)),
        (date(2026, 10, 31), date(2026, 6, 1)),
        (date(2026, 11, 1), date(2026, 11, 1)),
        (date(2027, 2, 10), date(2026, 11, 1)),
        (date(2027, 5, 10), date(2026, 11, 1)),
    ],
)
def test_season_start(today, start):
    assert reports.season_start(today) == start


def test_wrong_dates_are_refused():
    with pytest.raises(BadRequest):
        reports.find_period(None, date(2026, 2, 2), date(2026, 2, 1))


def test_csv_cells_cannot_become_formulas():
    assert safe_cell("=1+1") == "'=1+1"
    assert safe_cell(Decimal("-5")) == Decimal("-5")


def test_finances(t):
    new = {"type": "loan_emi", "title": "EMI", "amount": 1000, "interest_part": 200,
           "due_date": "2026-12-26", "machine_id": t.machine}
    finance = t.call("POST", "/api/finances", t.admin, new).json()
    assert (finance["machine_code"], finance["status"], finance["paid_at"]) == (
        "TEST-01", "pending", None)
    path = f"/api/finances/{finance['id']}"
    paid = t.call("PATCH", path, t.admin, {"status": "paid"}).json()
    assert paid["paid_at"].endswith("+05:30")
    again = t.call("PATCH", path, t.admin, {"status": "paid", "title": "New"}).json()
    assert again["paid_at"] == paid["paid_at"]
    assert t.call("PATCH", path, t.admin, {"status": "pending"}).json()["paid_at"] is None
    assert t.call("PATCH", path, t.admin, {"status": "received"}).status_code == 400
    assert t.call("PATCH", path, t.admin, {"interest_part": 5000}).status_code == 400
    assert t.call("PATCH", path, t.admin, {"machine_id": 2147483647}).status_code == 400
    assert t.call("PATCH", path, t.staff, {"status": "paid"}).status_code == 403
    assert t.call("DELETE", path, t.admin).status_code == 204
