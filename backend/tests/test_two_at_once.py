import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql

import seed
from config import IST
from core.errors import AppError
from core.rbac import Access, find_access
from database import CONNECTION_OPTIONS
from queries.common import insert_row
from schemas.booking import BookingCreate
from schemas.job import JobEnd
from schemas.payment import PaymentCreate
from schemas.tool import ToolCheckout
from services import bookings, jobs, payments, tools, users

URL = os.environ.get("TEST_DATABASE_URL", "")
DAY = (datetime.now(IST) + timedelta(days=3)).date()

pytestmark = pytest.mark.skipif(
    "test" not in URL.rsplit("/", 1)[-1],
    reason="Set TEST_DATABASE_URL to a database with 'test' in its name",
)


@pytest.fixture
def connect():
    name = sql.Identifier(f"two_at_once_{uuid4().hex}")
    opened = []

    def open_one():
        conn = psycopg.connect(URL, **CONNECTION_OPTIONS)
        conn.execute(sql.SQL("SET search_path TO {}").format(name))
        opened.append(conn)
        return conn

    with psycopg.connect(URL, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(name))
        try:
            seed.fill(open_one())
            yield open_one
        finally:
            for conn in opened:
                conn.close()
            admin.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(name))


def together(connect, *actions):
    connections = [connect() for _ in actions]

    def run(action, conn):
        try:
            return action(conn)
        except AppError as problem:
            return type(problem).__name__

    with ThreadPoolExecutor(len(actions)) as pool:
        return list(pool.map(run, actions, connections))


def one(connect, query, *values):
    return connect().execute(query, values).fetchone()


def todays_job(connect):
    return one(connect, "SELECT * FROM bookings WHERE status = 'booked'")


def test_two_payments_cannot_pay_more_than_the_bill(connect):
    bill = one(connect, "SELECT * FROM bills WHERE status = 'unpaid' LIMIT 1")
    data = PaymentCreate(bill_id=bill["id"], amount=bill["amount"] * 6 / 10, mode="cash")
    results = together(connect, *[lambda conn: payments.record_payment(conn, {"id": 3}, data)] * 2)
    assert sorted(map(str, map(type, results))) == sorted(map(str, (dict, str)))
    paid = one(connect, "SELECT paid_amount FROM bills WHERE id = %s", bill["id"])
    assert paid["paid_amount"] == data.amount


def test_one_tool_cannot_go_to_two_farmers(connect):
    tool = one(connect, "SELECT id FROM machines WHERE code = 'SP-01'")["id"]

    def take(farmer_id):
        data = ToolCheckout(
            machine_id=tool, farmer_id=farmer_id, days_booked=2, condition_out="Good"
        )
        return lambda conn: tools.checkout_small_tool(conn, {"id": 3}, data)

    results = together(connect, take(15), take(16))
    assert results.count("Conflict") == 1


def test_a_job_is_started_and_billed_only_once(connect):
    job = todays_job(connect)
    operator = {"id": job["operator_id"]}
    start = lambda conn: jobs.start_operator_job(conn, operator, job["id"], 100)
    assert together(connect, start, start, start).count("Conflict") == 2

    data = JobEnd(meter_reading=104, actual_acres=3, confirmation_code=job["job_code"])
    end = lambda conn: jobs.complete_operator_job(conn, operator, job["id"], data)
    assert together(connect, end, end, end).count("Conflict") == 2
    bills = one(connect, "SELECT COUNT(*) AS total FROM bills WHERE booking_id = %s", job["id"])
    assert bills["total"] == 1


def test_a_job_is_either_started_or_cancelled(connect):
    job = todays_job(connect)
    farmer = Access({"id": job["farmer_id"], "role": "farmer"}, "own")
    results = together(
        connect,
        lambda conn: jobs.start_operator_job(conn, {"id": job["operator_id"]}, job["id"], 100),
        lambda conn: bookings.cancel_booking(conn, farmer, job["id"]),
    )
    status = one(connect, "SELECT status FROM bookings WHERE id = %s", job["id"])["status"]
    machine = one(connect, "SELECT status FROM machines WHERE id = %s", job["machine_id"])
    assert (status, machine["status"], results.count("BadRequest"), results.count("Conflict")) in (
        ("in_progress", "busy", 1, 0),
        ("cancelled", "available", 0, 1),
    )


def test_one_harvester_goes_to_one_farmer_and_tractors_to_everyone(connect):
    fields = connect().execute(
        "SELECT farmer_id, MIN(id) AS id FROM fields GROUP BY farmer_id ORDER BY farmer_id LIMIT 5"
    ).fetchall()
    start_at = datetime.combine(DAY, time(8), IST)

    def book(field, machine):
        machine_type = one(connect, "SELECT id FROM machine_types WHERE name = %s", machine)["id"]
        data = BookingCreate(
            farmer_id=field["farmer_id"], field_id=field["id"], machine_type_id=machine_type,
            start_at=start_at, end_at=start_at + timedelta(hours=2),
        )
        access = Access({"id": field["farmer_id"], "role": "farmer"}, "own")
        return lambda conn: bookings.create_booking(conn, access, data)[0]

    results = together(connect, *[book(field, "Combine Harvester") for field in fields])
    assert results.count("Conflict") == 4
    results = together(connect, *[book(field, "Tractor + Rotavator") for field in fields])
    assert len({booking["machine_id"] for booking in results}) == 5
    assert len({booking["queue_no"] for booking in results}) == 5


def booking_request(connect, farmer_id, day, machine="Tractor + Rotavator", **extra):
    field = one(connect, "SELECT id FROM fields WHERE farmer_id = %s LIMIT 1", farmer_id)
    machine_type = one(connect, "SELECT id FROM machine_types WHERE name = %s", machine)
    start_at = datetime.combine(day, time(8), IST)
    return BookingCreate(
        farmer_id=farmer_id, field_id=field["id"], machine_type_id=machine_type["id"],
        start_at=start_at, end_at=start_at + timedelta(hours=2), **extra,
    )


def test_two_bookings_can_swap_days(connect):
    days = [DAY, DAY + timedelta(days=1)]
    farmers = [Access({"id": farmer_id, "role": "farmer"}, "own") for farmer_id in (15, 16)]
    made = [
        bookings.create_booking(
            connect(), access, booking_request(connect, access.user["id"], day)
        )[0]
        for access, day in zip(farmers, days)
    ]

    def move(access, booking, day):
        start_at = datetime.combine(day, time(14), IST)
        return lambda conn: bookings.reschedule_booking(
            conn, access, booking["id"], start_at, start_at + timedelta(hours=2)
        )[0]

    results = together(
        connect, move(farmers[0], made[0], days[1]), move(farmers[1], made[1], days[0])
    )
    assert [booking["start_at"].date() for booking in results] == days[::-1]


def test_one_callback_makes_one_booking(connect):
    staff = connect().execute(
        "SELECT users.id, role_id, roles.name AS role FROM users "
        "JOIN roles ON roles.id = role_id WHERE users.id = 3"
    ).fetchone()
    access = find_access(connect(), staff, "bookings", "create")
    callback = insert_row(connect(), "callbacks", {"phone": "9999900001"})
    book = lambda farmer_id: lambda conn: bookings.create_booking(
        conn, access, booking_request(connect, farmer_id, DAY, callback_id=callback)
    )[0]
    results = together(connect, book(15), book(16))
    assert results.count("Conflict") == 1
    assert one(connect, "SELECT COUNT(*) AS total FROM bookings WHERE start_at > now() + INTERVAL '1 day'")["total"] == 1


def test_leave_and_bookings_at_the_same_moment(connect):
    farmer = lambda farmer_id: Access({"id": farmer_id, "role": "farmer"}, "own")
    made = bookings.create_booking(connect(), farmer(15), booking_request(connect, 15, DAY))[0]
    away = made["operator_id"]
    later = datetime.combine(DAY, time(13), IST)
    results = together(
        connect,
        lambda conn: users.set_leave(conn, {"id": 3}, away, True),
        lambda conn: bookings.create_booking(conn, farmer(16), booking_request(connect, 16, DAY))[0],
        lambda conn: bookings.reschedule_booking(
            conn, farmer(15), made["id"], later, later + timedelta(hours=3)
        )[0],
    )
    assert not any(isinstance(result, str) for result in results)
    left = one(
        connect, "SELECT COUNT(*) AS total FROM bookings WHERE operator_id = %s "
        "AND status = 'booked' AND end_at > now()", away,
    )
    assert left["total"] == 0
