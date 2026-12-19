from decimal import Decimal

import pytest

import seed
import seed_data
from database import pool
from services import auth as auth_service


@pytest.fixture(scope="module")
def conn(client):
    with pool.connection() as connection:
        try:
            seed.fill(connection)
            yield connection
        finally:
            connection.rollback()


def value(conn, query, values=()):
    return next(iter(conn.execute(query, values).fetchone().values()))


@pytest.mark.parametrize(
    "table, expected",
    [
        ("roles", 5), ("villages", 40), ("users", 29), ("machines", 27),
        ("bookings", 20), ("job_logs", 20), ("bills", 20), ("diesel_entries", 20),
        ("repairs", 2), ("finances", 11),
    ],
)
def test_row_counts(conn, table, expected):
    assert value(conn, f"SELECT COUNT(*) FROM {table}") == expected


def test_one_person_of_each_role_can_log_in(conn):
    people = [(role, phone) for role, _, _, phone, _ in seed_data.OFFICE]
    people += [("operator", seed_data.OPERATORS[0][2]), ("farmer", seed_data.FARMERS[0][2])]
    for role, phone in people:
        assert auth_service.login(conn, phone, seed_data.PASSWORD)["role"]["name"] == role


def test_default_permissions(conn):
    def allowed(role, module):
        row = conn.execute(
            "SELECT permissions.* FROM permissions JOIN roles ON roles.id = permissions.role_id "
            "WHERE roles.name = %s AND module = %s", (role, module),
        ).fetchone()
        if row is None:
            return None
        letters = "".join(
            a[0] for a in ("create", "read", "update", "delete") if row[f"can_{a}"]
        )
        return letters, row["scope"]

    assert value(conn, "SELECT COUNT(*) FROM permissions WHERE module = 'logs' AND can_delete") == 0
    assert allowed("admin", "users") == ("crud", "all")
    assert allowed("owner", "bookings") == ("r", "all")
    assert allowed("owner", "finances") == ("cru", "all")
    assert allowed("staff", "machines") == ("ru", "all")
    assert allowed("staff", "users") is None
    assert allowed("operator", "bookings") == ("r", "own")
    assert allowed("farmer", "bookings") == ("cru", "own")


def test_bills_match_the_examples_in_the_plan(conn):
    amounts = [row["amount"] for row in conn.execute("SELECT amount FROM bills").fetchall()]
    for expected in ("3600", "2700", "5400"):
        assert Decimal(expected) in amounts


def test_paid_amounts_and_statuses_agree_with_payments(conn):
    assert value(conn, """
        SELECT COUNT(*) FROM bills
        WHERE paid_amount <> (SELECT COALESCE(SUM(amount), 0) FROM payments WHERE bill_id = bills.id)
           OR status <> CASE WHEN paid_amount = 0 THEN 'unpaid'
                             WHEN paid_amount < amount THEN 'partly_paid' ELSE 'paid' END
    """) == 0
    assert value(conn, "SELECT COUNT(DISTINCT status) FROM bills") == 3


def test_nothing_is_double_booked(conn):
    assert value(conn, """
        SELECT COUNT(*) FROM bookings a JOIN bookings b
          ON a.id < b.id AND a.start_at < b.end_at AND b.start_at < a.end_at
         AND (a.operator_id = b.operator_id
              OR ARRAY[a.machine_id, a.tractor_id] && ARRAY[b.machine_id, b.tractor_id])
    """) == 0


def test_engine_hours_match_the_last_meter_reading(conn):
    assert value(conn, """
        SELECT COUNT(*) FROM machines
        WHERE engine_hours < (SELECT MAX(end_meter) FROM job_logs
                              JOIN bookings ON bookings.id = job_logs.booking_id
                              WHERE bookings.machine_id = machines.id)
    """) == 0


def test_demo_situations_exist(conn):
    overdue = conn.execute(
        "SELECT code FROM machines WHERE engine_hours >= service_due_at_hours"
    ).fetchall()
    assert overdue == [{"code": "CH-01"}]
    assert value(conn, "SELECT code FROM machines WHERE status = 'in_repair'") == "TR-07"
    idle = {row["code"] for row in conn.execute("""
        SELECT code FROM machines JOIN machine_types ON machine_types.id = type_id
        WHERE NOT is_small_tool AND NOT EXISTS (
            SELECT 1 FROM bookings WHERE machines.id IN (machine_id, tractor_id))
    """).fetchall()}
    assert {"TR-05", "SR-01"} <= idle
    assert value(conn, """
        SELECT COUNT(*) FROM finances
        WHERE status = 'pending' AND type = 'loan_emi' AND due_date <= CURRENT_DATE + 7
    """) == 1


def test_nothing_happened_in_the_future(conn):
    for table, column in (("job_logs", "ended_at"), ("payments", "created_at"),
                          ("finances", "paid_at"), ("repairs", "completed_at")):
        assert value(conn, f"SELECT COUNT(*) FROM {table} WHERE {column} > now()") == 0
