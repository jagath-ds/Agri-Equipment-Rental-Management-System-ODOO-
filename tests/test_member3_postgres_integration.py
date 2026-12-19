"""Opt-in PostgreSQL integration tests isolated in a disposable schema.

Set MEMBER3_TEST_DATABASE_URL to a dedicated test database. The fixture refuses
database names without 'test' and only drops the random schema it created.
"""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from uuid import uuid4

import pytest

psycopg = pytest.importorskip("psycopg")
from psycopg import sql
from psycopg.rows import dict_row

from backend.services.member3.errors import Conflict
from backend.services.member3.payments import record_payment
from backend.services.member3.tools import checkout_small_tool


@pytest.fixture
def member3_db():
    database_url = os.environ.get("MEMBER3_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set MEMBER3_TEST_DATABASE_URL to enable isolated PostgreSQL tests")
    schema_name = "member3_test_" + uuid4().hex
    admin = psycopg.connect(database_url, row_factory=dict_row)
    try:
        if "test" not in (admin.info.dbname or "").lower():
            pytest.fail("Refusing PostgreSQL integration tests: database name must include 'test'")
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema_name)))
        admin.commit()

        def connect():
            conn = psycopg.connect(database_url, row_factory=dict_row)
            conn.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema_name)))
            conn.commit()
            return conn

        conn = connect()
        try:
            root = Path(__file__).resolve().parents[1]
            conn.execute((root / "backend" / "schema.sql").read_text(encoding="utf-8"))
            conn.execute((root / "docs" / "proposed_member3_migration_001.sql").read_text(encoding="utf-8"))
            conn.execute("INSERT INTO roles (name) VALUES ('farmer'), ('operator'), ('staff')")
            roles = {row["name"]: row["id"] for row in conn.execute("SELECT id, name FROM roles").fetchall()}
            conn.execute(
                "INSERT INTO users (name, phone, password_hash, role_id, group_discount_pct) VALUES "
                "('Farmer', '1000000001', 'test-hash', %s, 0), "
                "('Operator', '1000000002', 'test-hash', %s, 0), "
                "('Staff', '1000000003', 'test-hash', %s, 0)",
                (roles["farmer"], roles["operator"], roles["staff"]),
            )
            user_ids = {row["phone"]: row["id"] for row in conn.execute("SELECT id, phone FROM users").fetchall()}
            type_id = conn.execute(
                "INSERT INTO machine_types (name, unit, rate, service_interval_hours, is_small_tool) "
                "VALUES ('Test tool', 'day', 300, 100, TRUE) RETURNING id"
            ).fetchone()["id"]
            machine_id = conn.execute(
                "INSERT INTO machines (type_id, code, status, engine_hours, service_due_at_hours) "
                "VALUES (%s, 'TOOL-TEST', 'available', 0, 100) RETURNING id", (type_id,)
            ).fetchone()["id"]
            village_id = conn.execute(
                "INSERT INTO villages (name, district, bigha_to_acre) VALUES ('Test village', 'Test district', 1) RETURNING id"
            ).fetchone()["id"]
            field_id = conn.execute(
                "INSERT INTO fields (farmer_id, village_id, name, acres) VALUES (%s, %s, 'Test field', 2) RETURNING id",
                (user_ids["1000000001"], village_id),
            ).fetchone()["id"]
            booking_id = conn.execute(
                "INSERT INTO bookings (farmer_id, field_id, machine_type_id, machine_id, operator_id, start_at, end_at, rate, job_code, queue_no, created_by) "
                "VALUES (%s, %s, %s, %s, %s, now(), now() + interval '1 day', 300, '0427', 1, %s) RETURNING id",
                (user_ids["1000000001"], field_id, type_id, machine_id, user_ids["1000000002"], user_ids["1000000003"]),
            ).fetchone()["id"]
            conn.commit()
            yield {"connect": connect, "users": user_ids, "machine_id": machine_id, "booking_id": booking_id}
        finally:
            conn.close()
    finally:
        admin.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(schema_name)))
        admin.commit()
        admin.close()


def test_real_postgres_payment_row_lock_rejects_concurrent_overpayment(member3_db):
    connect = member3_db["connect"]
    conn = connect()
    try:
        bill_id = conn.execute(
            "INSERT INTO bills (farmer_id, description, qty, unit, rate, amount) "
            "VALUES (%s, 'test bill', 1, 'hour', 100, 100) RETURNING id",
            (member3_db["users"]["1000000001"],),
        ).fetchone()["id"]
        conn.commit()
    finally:
        conn.close()

    def pay():
        own_conn = connect()
        try:
            return record_payment(own_conn, bill_id, 60, "cash", member3_db["users"]["1000000003"])
        finally:
            own_conn.close()

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(pay), executor.submit(pay)]
        outcomes = []
        for future in futures:
            try:
                future.result()
                outcomes.append("paid")
            except Conflict:
                outcomes.append("rejected")
    assert sorted(outcomes) == ["paid", "rejected"]


def test_real_postgres_tool_row_lock_prevents_duplicate_checkout(member3_db):
    connect = member3_db["connect"]

    def checkout():
        conn = connect()
        try:
            return checkout_small_tool(
                conn,
                machine_id=member3_db["machine_id"],
                farmer_id=member3_db["users"]["1000000001"],
                booked_days=2,
                condition_out="good",
                actor_id=member3_db["users"]["1000000003"],
            )
        finally:
            conn.close()

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(checkout), executor.submit(checkout)]
        outcomes = []
        for future in futures:
            try:
                future.result()
                outcomes.append("checked_out")
            except Conflict:
                outcomes.append("rejected")
    assert sorted(outcomes) == ["checked_out", "rejected"]


def test_real_postgres_unique_bill_index_and_transaction_rollback(member3_db):
    conn = member3_db["connect"]()
    farmer_id = member3_db["users"]["1000000001"]
    try:
        # A deliberately raised error rolls back the bill insert.
        with pytest.raises(RuntimeError):
            with conn.transaction():
                conn.execute(
                    "INSERT INTO bills (farmer_id, booking_id, description, qty, unit, rate, amount) "
                    "VALUES (%s, %s, 'rollback', 1, 'hour', 100, 100)",
                    (farmer_id, member3_db["booking_id"]),
                )
                raise RuntimeError("rollback test")
        assert conn.execute("SELECT count(*) AS n FROM bills WHERE booking_id = %s", (member3_db["booking_id"],)).fetchone()["n"] == 0
        conn.commit()
        # The unique index blocks a duplicate even when a caller races the service.
        with conn.transaction():
            conn.execute(
                "INSERT INTO bills (farmer_id, booking_id, description, qty, unit, rate, amount) "
                "VALUES (%s, %s, 'first', 1, 'hour', 100, 100)", (farmer_id, member3_db["booking_id"])
            )
        with pytest.raises(psycopg.errors.UniqueViolation):
            with conn.transaction():
                conn.execute(
                    "INSERT INTO bills (farmer_id, booking_id, description, qty, unit, rate, amount) "
                    "VALUES (%s, %s, 'duplicate', 1, 'hour', 100, 100)", (farmer_id, member3_db["booking_id"])
                )
    finally:
        conn.close()
