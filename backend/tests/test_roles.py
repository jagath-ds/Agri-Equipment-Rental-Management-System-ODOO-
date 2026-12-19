import pytest

import seed
import seed_data
from core.rbac import OWNER_FILTERS, Access, apply_scope
from core.security import create_token
from database import get_db, pool
from main import app
from tests.conftest import FakeCommitConnection

EVERYONE = set(seed_data.ROLES)
VILLAGE = {"name": "Roletestpur", "district": "Indore", "bigha_to_acre": 0.5}
EMI = {"type": "loan_emi", "title": "EMI", "amount": 100, "due_date": "2026-12-26"}

ENDPOINTS = [
    ("GET", "/api/me", None, EVERYONE),
    ("GET", "/api/villages", None, EVERYONE),
    ("GET", "/api/machine-types", None, EVERYONE),
    ("GET", "/api/machines", None, {"admin", "owner", "staff", "operator"}),
    ("PATCH", "/api/machines/1", {"status": "busy"}, {"admin", "staff"}),
    ("PATCH", "/api/machine-types/1", {"rate": 1100}, {"admin"}),
    ("POST", "/api/villages", VILLAGE, {"admin"}),
    ("DELETE", "/api/finances/1", None, {"admin"}),
    ("GET", "/api/users", None, {"admin", "owner"}),
    ("PATCH", "/api/users/10", {"on_leave": True}, {"admin"}),
    ("POST", "/api/users/10/reset-password", {"password": "new-pass"}, {"admin"}),
    ("GET", "/api/permissions", None, {"admin", "owner"}),
    ("PUT", "/api/permissions/staff", {"permissions": []}, {"admin"}),
    ("GET", "/api/audit-logs", None, {"admin", "owner"}),
    ("GET", "/api/sms-messages", None, {"admin", "owner"}),
    ("GET", "/api/system/status", None, {"admin", "owner"}),
    ("GET", "/api/reports", None, {"admin", "owner"}),
    ("GET", "/api/reports/machines?format=csv", None, {"admin", "owner"}),
    ("GET", "/api/reports/dues/farmers", None, {"admin", "owner"}),
    ("GET", "/api/finances", None, {"admin", "owner"}),
    ("POST", "/api/finances", EMI, {"admin", "owner"}),
    ("PATCH", "/api/finances/4", {"status": "paid"}, {"admin", "owner"}),
]

TABLES = {"tools": "tool_rentals", "diesel": "diesel_entries", "jobs": "job_logs"}


@pytest.fixture(scope="module")
def seeded(client):
    with pool.connection() as conn:
        seed.fill(conn)

        def get_test_db():
            with conn.transaction():
                yield FakeCommitConnection(conn)

        app.dependency_overrides[get_db] = get_test_db
        try:
            yield conn
        finally:
            app.dependency_overrides.clear()
            conn.rollback()


@pytest.fixture(scope="module")
def people(seeded):
    rows = seeded.execute(
        """
        SELECT roles.name AS role, MIN(users.id) AS id
        FROM users JOIN roles ON roles.id = users.role_id
        GROUP BY roles.name
        """
    ).fetchall()
    return {row["role"]: row["id"] for row in rows}


def test_every_role_on_every_endpoint(client, people, capsys):
    lines, mistakes = [], []
    for method, path, body, allowed in ENDPOINTS:
        cells = []
        for role in seed_data.ROLES:
            headers = {"Authorization": f"Bearer {create_token(people[role])}"}
            status = client.request(method, path, headers=headers, json=body).status_code
            correct = status < 300 if role in allowed else status == 403
            cells.append(f"{status}" if correct else f"{status}!")
            if not correct:
                mistakes.append((role, method, path, status))
        lines.append(f"{method + ' ' + path:<42}" + "".join(f"{cell:<10}" for cell in cells))
    with capsys.disabled():
        print("\n\n" + " " * 42 + "".join(f"{role:<10}" for role in seed_data.ROLES))
        print("\n".join(lines))
    assert mistakes == []


def test_nothing_opens_without_a_login(client, seeded):
    for method, path, body, _ in ENDPOINTS:
        assert client.request(method, path, json=body).status_code == 401


def test_own_rows_never_show_another_persons_data(seeded, people):
    for module, rules in OWNER_FILTERS.items():
        table = TABLES.get(module, module)
        total = seeded.execute(f"SELECT COUNT(*) AS total FROM {table}").fetchone()["total"]
        for role in rules:
            members = seeded.execute(
                "SELECT users.id FROM users JOIN roles ON roles.id = role_id WHERE roles.name = %s",
                [role],
            ).fetchall()
            seen = []
            for member in members:
                condition, values = apply_scope(module, Access({**member, "role": role}, "own"))
                rows = seeded.execute(f"SELECT id FROM {table} WHERE {condition}", values)
                seen += [row["id"] for row in rows.fetchall()]
            assert len(seen) == len(set(seen)) <= total, (module, role)
            if module in ("bookings", "bills", "payments", "jobs", "diesel", "fields"):
                assert len(seen) == total, (module, role)
