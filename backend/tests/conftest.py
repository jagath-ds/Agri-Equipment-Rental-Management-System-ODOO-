from contextlib import contextmanager, nullcontext
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import seed
from config import IST, settings
from core.rbac import MODULES
from core.security import create_token, hash_password
from database import create_tables, get_db, pool
from main import app
from queries.common import insert_row
from queries.seed import drop_all_tables

PASSWORD = "test-pass"
PASSWORD_HASH = hash_password(PASSWORD)

ADMIN = "9826000001"
OWNER = "9826000002"
STAFF = "9826000003"
OPERATOR = "9826000004"
FARMER = "9826011001"
OTHER = "9826011002"

DAY = (datetime.now(IST) + timedelta(days=3)).date()


@contextmanager
def undone_connection():
    with pool.connection() as conn, conn.transaction(force_rollback=True):
        same_connection = lambda: nullcontext(conn)
        with pytest.MonkeyPatch.context() as patch:
            patch.setitem(app.dependency_overrides, get_db, lambda: conn)
            patch.setattr("services.sms.pool", SimpleNamespace(connection=same_connection))
            patch.setattr("services.sms.open_connection", same_connection)
            patch.setattr(settings, "sms_gateway_url", "")
            yield conn


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="module")
def seeded(client):
    with undone_connection() as conn:
        seed.fill(conn)
        yield conn


@pytest.fixture
def demo(client, seeded):
    def rows(query, *values):
        return seeded.execute(query, values).fetchall()

    def ids(query):
        return {row["name"]: row["id"] for row in rows(query)}

    people = ids("SELECT phone AS name, id FROM users")
    types = ids("SELECT name, id FROM machine_types")
    machines = ids("SELECT code AS name, id FROM machines")

    def call(phone, method, path, json=None):
        headers = {"Authorization": f"Bearer {create_token(people[phone])}"}
        return client.request(method, f"/api{path}", headers=headers, json=json)

    def book(phone, machine, hour=8, farmer=None, **extra):
        farmer_id = people[farmer or phone]
        field = rows("SELECT id FROM fields WHERE farmer_id = %s ORDER BY id", farmer_id)[0]
        return call(phone, "POST", "/bookings", {
            "farmer_id": farmer_id, "field_id": field["id"], "machine_type_id": types[machine],
            "start_at": f"{DAY}T{hour:02d}:00:00", "end_at": f"{DAY}T{hour + 2:02d}:00:00", **extra,
        })

    def machine(code):
        return rows("SELECT * FROM machines WHERE code = %s", code)[0]

    def outgoing_sms():
        return rows("SELECT phone, text, user_id FROM sms_messages WHERE direction = 'out' ORDER BY id")

    with seeded.transaction(force_rollback=True):
        yield SimpleNamespace(
            conn=seeded, people=people, types=types, machines=machines, call=call, rows=rows,
            book=book, machine=machine, outgoing_sms=outgoing_sms,
        )


@pytest.fixture(scope="module")
def empty_tables(client):
    with undone_connection() as conn:
        drop_all_tables(conn)
        create_tables(conn)
        yield conn


@pytest.fixture
def t(client, empty_tables):
    conn = empty_tables
    with conn.transaction(force_rollback=True):
        roles = {}
        for name in ("admin", "staff", "operator", "farmer"):
            roles[name] = conn.execute(
                "INSERT INTO roles (name) VALUES (%s) "
                "ON CONFLICT (name) DO UPDATE SET name = EXCLUDED.name RETURNING id",
                [name],
            ).fetchone()["id"]
            conn.execute("DELETE FROM permissions WHERE role_id = %s", [roles[name]])

        def permit(role, module, actions, scope="all"):
            flags = {f"can_{action}": True for action in actions}
            insert_row(
                conn, "permissions",
                {"role_id": roles[role], "module": module, "scope": scope, **flags},
            )

        for module in MODULES:
            actions = ["create", "read", "update"]
            permit("admin", module, actions if module == "logs" else [*actions, "delete"])
        permit("staff", "bookings", ["read", "update"])
        permit("staff", "farmers", ["create", "read"])
        permit("staff", "machines", ["read", "update"])
        permit("farmer", "bookings", ["create", "read", "update"], "own")
        permit("farmer", "bills", ["read"], "own")
        permit("farmer", "notifications", ["read", "update"], "own")

        def add_user(name, phone, role):
            return insert_row(
                conn, "users",
                {"name": name, "phone": phone, "password_hash": PASSWORD_HASH,
                 "role_id": roles[role]},
            )

        admin = add_user("Test Admin", "0000000001", "admin")
        farmer = add_user("Test Farmer", "0000000002", "farmer")
        other = add_user("Other Farmer", "0000000003", "farmer")
        staff = add_user("Test Staff", "0000000004", "staff")

        village = insert_row(
            conn, "villages",
            {"name": "Testpur", "district": "Indore", "bigha_to_acre": "0.625"},
        )
        field = insert_row(
            conn, "fields",
            {"farmer_id": farmer, "village_id": village, "name": "Test", "acres": 2},
        )
        machine_type = insert_row(
            conn, "machine_types",
            {"name": "Test type", "unit": "hour", "rate": 1000, "service_interval_hours": 200},
        )
        machine = insert_row(
            conn, "machines",
            {"type_id": machine_type, "code": "TEST-01", "engine_hours": 195,
             "service_due_at_hours": 200},
        )
        booking = conn.execute(
            """
            INSERT INTO bookings (farmer_id, field_id, machine_type_id, machine_id,
                                  start_at, end_at, rate, job_code, queue_no, created_by)
            VALUES (%s, %s, %s, %s, now(), now(), 1000, '0427', 1, %s)
            RETURNING id
            """,
            [farmer, field, machine_type, machine, farmer],
        ).fetchone()["id"]

        def call(method, path, user_id, json=None):
            headers = {"Authorization": f"Bearer {create_token(user_id)}"}
            return client.request(method, path, headers=headers, json=json)

        def get(path, user_id):
            return call("GET", path, user_id)

        def login(phone, password):
            return client.post("/api/auth/login", json={"phone": phone, "password": password})

        def last_log():
            return conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 1").fetchone()

        yield SimpleNamespace(
            client=client, conn=conn, get=get, call=call, login=login, last_log=last_log,
            admin=admin, staff=staff, farmer=farmer, other=other, roles=roles,
            village=village, field=field, machine_type=machine_type, machine=machine,
            booking=booking,
        )
