from datetime import timedelta
from decimal import Decimal

import pytest

import seed
import seed_history_data as data
from services import reports as reports_service
from services.reports import Period, find_period
from tests.conftest import DAY, undone_connection


@pytest.fixture(scope="module")
def conn(client):
    with undone_connection() as connection:
        seed.fill_demo(connection)
        yield connection


def value(conn, query, values=()):
    return next(iter(conn.execute(query, values).fetchone().values()))


@pytest.mark.parametrize(
    "query, expected",
    [
        ("users JOIN roles ON roles.id = role_id AND roles.name = 'farmer'", 150),
        ("bookings WHERE status = 'done'", 400),
        ("bookings WHERE status = 'booked' AND start_at::date > CURRENT_DATE", 15),
        ("bookings WHERE status = 'booked' AND start_at::date = CURRENT_DATE", 3),
        ("bookings WHERE status = 'cancelled'", 12),
        ("job_logs", 400), ("diesel_entries", 400), ("repairs", 30), ("tool_rentals", 63),
        ("bills WHERE booking_id IS NOT NULL", 400), ("callbacks WHERE status = 'open'", 6),
    ],
)
def test_there_is_enough_to_show(conn, query, expected):
    assert value(conn, f"SELECT COUNT(*) FROM {query}") == expected


def test_the_demo_script_still_finds_its_records(conn):
    first = conn.execute(
        "SELECT job_code, status, users.phone FROM bookings JOIN users ON users.id = operator_id "
        "WHERE start_at::date = CURRENT_DATE ORDER BY bookings.id LIMIT 1"
    ).fetchone()
    assert first == {"job_code": "4821", "status": "booked", "phone": "9826000004"}
    owner = "SELECT name FROM users WHERE id = (SELECT farmer_id FROM bookings WHERE id = 2)"
    assert value(conn, owner) == "Sunita Bai"
    season = reports_service.get_machine_report(conn, find_period("season", None, None))
    assert {"TR-05", "SR-01"} <= {row["code"] for row in season if row["idle"]}


def test_no_day_is_too_busy(conn):
    busiest = """
        SELECT MAX(jobs) FROM (
            SELECT COUNT(*) AS jobs FROM bookings WHERE start_at::date {} CURRENT_DATE
            GROUP BY start_at::date) AS days
    """
    assert value(conn, busiest.format("<=")) <= data.MOST_JOBS_A_DAY
    assert value(conn, busiest.format(">")) <= data.MOST_UPCOMING_A_DAY


def test_nobody_works_twice_at_the_same_time(conn):
    assert value(conn, """
        SELECT COUNT(*) FROM bookings a JOIN bookings b
          ON a.id < b.id AND a.start_at < b.end_at AND b.start_at < a.end_at
         AND (a.operator_id = b.operator_id
              OR ARRAY[a.machine_id, a.tractor_id] && ARRAY[b.machine_id, b.tractor_id])
    """) == 0


def test_nothing_works_while_it_is_in_repair(conn):
    assert value(conn, """
        SELECT COUNT(*) FROM repairs JOIN bookings
          ON repairs.machine_id IN (bookings.machine_id, bookings.tractor_id)
         AND bookings.status IN ('done', 'booked')
         AND bookings.start_at < COALESCE(repairs.completed_at, 'infinity')
         AND bookings.end_at > repairs.created_at
        WHERE repairs.status = 'open' OR repairs.completed_at > repairs.created_at
    """) == 0


def test_upcoming_jobs_have_a_working_machine_and_operator(conn):
    assert value(conn, """
        SELECT COUNT(*) FROM bookings
        JOIN users ON users.id = operator_id
        JOIN machines ON machines.id IN (machine_id, tractor_id)
        WHERE bookings.status = 'booked'
          AND (users.on_leave OR machines.status = 'in_repair')
    """) == 0


def test_bills_payments_and_bookings_agree(conn):
    assert value(conn, """
        SELECT COUNT(*) FROM bills
        WHERE paid_amount <> (SELECT COALESCE(SUM(amount), 0) FROM payments WHERE bill_id = bills.id)
           OR status <> CASE WHEN paid_amount = 0 THEN 'unpaid'
                             WHEN paid_amount < amount THEN 'partly_paid' ELSE 'paid' END
    """) == 0
    assert value(conn, """
        SELECT COUNT(*) FROM bills
        JOIN bookings ON bookings.id = bills.booking_id
        JOIN job_logs ON job_logs.booking_id = bookings.id
        WHERE bills.amount <> ROUND(
            (CASE WHEN bills.unit = 'hour' THEN billable_hours ELSE acres_covered END)
            * bookings.rate * (1 - bookings.group_discount_pct / 100), 2)
    """) == 0


def test_meter_readings_join_up(conn):
    assert value(conn, "SELECT MIN(start_meter) FROM job_logs") >= 0
    assert value(conn, """
        SELECT COUNT(*) FROM (
            SELECT end_meter, machines.engine_hours,
                   LEAD(start_meter) OVER (PARTITION BY machines.id ORDER BY started_at) AS next_start
            FROM job_logs
            JOIN bookings ON bookings.id = job_logs.booking_id
            JOIN machines ON machines.id = COALESCE(bookings.tractor_id, bookings.machine_id)
        ) AS readings
        WHERE end_meter <> COALESCE(next_start, engine_hours)
    """) == 0


def test_nothing_happened_in_the_future_or_before_the_farmer_joined(conn):
    for table, column in (("job_logs", "ended_at"), ("payments", "created_at"),
                          ("bills", "created_at"), ("notifications", "created_at"),
                          ("sms_messages", "created_at"), ("audit_logs", "created_at"),
                          ("bookings", "created_at"), ("callbacks", "created_at")):
        assert value(conn, f"SELECT COUNT(*) FROM {table} WHERE {column} > now()") == 0, table
    assert value(conn, """
        SELECT COUNT(*) FROM bookings JOIN users ON users.id = farmer_id
        WHERE bookings.created_at < users.created_at
    """) == 0


def test_every_sms_is_in_the_farmers_language(conn):
    sms = conn.execute("""
        SELECT text, preferred_lang FROM sms_messages JOIN users ON users.id = user_id
        WHERE direction = 'out'
    """).fetchall()
    assert {row["preferred_lang"] for row in sms} == {"hi", "en"}
    assert all(row["text"].isascii() == (row["preferred_lang"] == "en") for row in sms)


def test_the_owner_sees_a_believable_year(conn):
    year = Period(DAY - timedelta(days=368), DAY - timedelta(days=3))
    result = reports_service.get_profit_loss(conn, year)
    assert Decimal("0.05") < result["profit"] / result["income"] < Decimal("0.6")
    assert result["emis_paid"] > 0
    season = reports_service.get_profit_loss(conn, find_period("season", None, None))
    assert season["income"] > 0
