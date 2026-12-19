from contextlib import nullcontext
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from config import settings
from core.rbac import MODULES
from core.security import create_token, hash_password
from database import get_db, pool
from main import app
from queries.common import insert_row

PASSWORD = "test-pass"
PASSWORD_HASH = hash_password(PASSWORD)


class FakeCommitConnection:
    def __init__(self, conn):
        self.conn = conn
        self.commits = 0

    def execute(self, *args):
        return self.conn.execute(*args)

    def commit(self):
        self.commits += 1


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def t(client, monkeypatch):
    with pool.connection() as conn:
        test_conn = FakeCommitConnection(conn)

        def get_test_db():
            with conn.transaction():
                yield test_conn

        app.dependency_overrides[get_db] = get_test_db
        test_pool = SimpleNamespace(connection=lambda: nullcontext(test_conn))
        monkeypatch.setattr("services.sms.pool", test_pool)
        monkeypatch.setattr("services.sms.open_connection", test_pool.connection)
        monkeypatch.setattr(settings, "sms_gateway_url", "")
        try:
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
            permit("farmer", "bookings", ["read"], "own")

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
                commits = test_conn.commits
                response = client.request(method, path, headers=headers, json=json)
                if method != "GET" and response.status_code < 400:
                    assert test_conn.commits == commits + 1, "The service did not commit once"
                return response

            def get(path, user_id):
                return call("GET", path, user_id)

            def login(phone, password):
                return client.post("/api/auth/login", json={"phone": phone, "password": password})

            def last_log():
                return conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 1").fetchone()

            yield SimpleNamespace(
                client=client, conn=conn, get=get, call=call, login=login, last_log=last_log,
                admin=admin, staff=staff, farmer=farmer, other=other, roles=roles,
                village=village, field=field, machine_type=machine_type, machine=machine, booking=booking,
            )
        finally:
            app.dependency_overrides.clear()
            conn.rollback()
