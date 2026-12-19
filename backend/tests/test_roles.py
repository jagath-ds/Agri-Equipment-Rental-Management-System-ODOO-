from datetime import datetime, timedelta

import pytest

import seed_data
from config import IST
from core.rbac import OWNER_FILTERS, Access, apply_scope
from core.security import create_token

EVERYONE = set(seed_data.ROLES)
VILLAGE = {"name": "Roletestpur", "district": "Indore", "bigha_to_acre": 0.5}
EMI = {"type": "loan_emi", "title": "EMI", "amount": 100, "due_date": "2026-12-26"}

DAY = (datetime.now(IST) + timedelta(days=3)).date()
FIELD = {"farmer_id": 15, "village_id": 1, "name": "New field", "size": 4, "unit": "bigha"}
MORNING = {"start_at": f"{DAY}T08:00:00", "end_at": f"{DAY}T10:00:00"}
LATER = {"start_at": f"{DAY}T11:00:00", "end_at": f"{DAY}T12:00:00"}
EVENING = {"start_at": f"{DAY}T16:00:00", "end_at": f"{DAY}T18:00:00"}
CHECK = f"start_at={DAY}T11:00:00&end_at={DAY}T12:15:00"
BOOKING = {"farmer_id": 15, "field_id": 1, "machine_type_id": 1, **MORNING}
RAIN = {"village_ids": [1], "date": str(DAY)}
MESSAGE = {"target_type": "village", "village_id": 1, "type": "custom",
           "text_hi": "नमस्ते", "text_en": "Hello"}
BREAKDOWN = {"machine_id": 1, "type": "breakdown", "issue": "Leak"}
TOOL = {"machine_id": 18, "farmer_id": 15, "days_booked": 2, "condition_out": "Good"}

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
    ("GET", "/api/fields", None, {"admin", "owner", "staff", "farmer"}),
    ("POST", "/api/fields", FIELD, {"admin", "staff", "farmer"}),
    ("DELETE", "/api/fields/2", None, {"admin"}),
    ("GET", "/api/bookings", None, EVERYONE),
    ("GET", f"/api/bookings/schedule-board?date={DAY}", None, EVERYONE),
    ("POST", "/api/bookings", BOOKING, {"admin", "staff", "farmer"}),
    ("PATCH", "/api/bookings/BOOKED/reschedule", EVENING, {"admin", "staff", "farmer"}),
    ("PATCH", "/api/bookings/BROKEN/move", None, {"admin", "staff"}),
    ("GET", f"/api/availability/check?machine_type_id=1&field_id=1&{CHECK}", None, {"admin", "owner", "staff", "farmer"}),
    ("PATCH", "/api/bookings/BOOKED/cancel", None, {"admin", "staff", "farmer"}),
    ("GET", "/api/bookings/BOOKED", None, EVERYONE),
    ("GET", "/api/farmers", None, {"admin", "owner", "staff"}),
    ("POST", "/api/farmers", {"name": "New", "phone": "9999900001", "village_id": 1}, {"admin", "staff"}),
    ("PATCH", "/api/fields/1", {"village_id": 1, "name": "X", "size": 2}, {"admin", "staff", "farmer"}),
    ("GET", "/api/users/operators", None, {"admin", "owner", "staff", "operator"}),
    ("PATCH", "/api/users/10/leave", {"on_leave": True}, {"admin", "staff"}),
    ("POST", "/api/messages/send", MESSAGE, {"admin", "staff"}),
    ("POST", "/api/bills/remind", None, {"admin", "staff"}),
    ("GET", "/api/callbacks?status=done", None, {"admin", "owner", "staff"}),
    ("GET", "/api/callbacks", None, {"admin", "owner", "staff"}),
    ("POST", "/api/callbacks", {"phone": "9826011001"}, {"admin", "staff"}),
    ("GET", "/api/notifications", None, EVERYONE),
    ("POST", "/api/alerts/rain", RAIN, {"admin", "staff"}),
    ("GET", f"/api/alerts/rain/status?date={DAY}", None, {"admin", "owner", "staff"}),
    ("GET", "/api/jobs", None, {"admin", "owner", "staff", "operator"}),
    ("GET", "/api/jobs/21", None, {"admin", "owner", "staff", "operator"}),
    ("POST", "/api/jobs/21/start", {"meter_reading": 10}, {"operator"}),
    ("GET", "/api/diesel", None, {"admin", "owner", "staff", "operator"}),
    ("POST", "/api/diesel", {"machine_id": 1, "litres": 5, "cost": 460}, {"admin", "staff", "operator"}),
    ("GET", "/api/repairs", None, {"admin", "owner", "staff", "operator"}),
    ("POST", "/api/repairs", BREAKDOWN, {"admin", "owner", "staff", "operator"}),
    ("POST", "/api/repairs/2/done", {"cost": 10}, {"admin", "owner", "staff"}),
    ("GET", "/api/tools", None, {"admin", "owner", "staff"}),
    ("POST", "/api/tools/checkout", TOOL, {"admin", "staff"}),
    ("POST", "/api/tools/rentals/1/checkin", {"condition_in": "Good"}, {"admin", "staff"}),
    ("GET", "/api/bills", None, {"admin", "owner", "staff", "farmer"}),
    ("GET", "/api/bills/1", None, {"admin", "owner", "staff", "farmer"}),
    ("POST", "/api/bills/remind", {"bill_id": 6}, {"admin", "staff"}),
    ("GET", "/api/payments", None, {"admin", "owner", "staff", "farmer"}),
    ("POST", "/api/payments", {"bill_id": 6, "amount": 10, "mode": "upi"}, {"admin", "staff"}),
]

NOT_YOURS = {("admin", "/api/jobs/21/start"): 404,
             ("operator", f"/api/availability/check?machine_type_id=1&field_id=1&{CHECK}"): 404}

TABLES = {"tools": "tool_rentals", "diesel": "diesel_entries", "jobs": "job_logs"}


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


def test_every_role_on_every_endpoint(client, seeded, people, capsys):
    farmer = {"Authorization": f"Bearer {create_token(people['farmer'])}"}
    booked = client.post("/api/bookings", headers=farmer, json=BOOKING).json()["id"]
    broken = client.post("/api/bookings", headers=farmer, json={**BOOKING, **LATER}).json()
    seeded.execute("UPDATE users SET on_leave = TRUE WHERE phone = '9826000006'")
    seeded.execute(
        "UPDATE bookings SET operator_id = (SELECT id FROM users WHERE phone = '9826000006') "
        "WHERE id = %s", [broken["id"]],
    )
    lines, mistakes = [], []
    for method, path, body, allowed in ENDPOINTS:
        path = path.replace("BOOKED", str(booked)).replace("BROKEN", str(broken["id"]))
        cells = []
        for role in seed_data.ROLES:
            headers = {"Authorization": f"Bearer {create_token(people[role])}"}
            with seeded.transaction(force_rollback=True):
                status = client.request(method, path, headers=headers, json=body).status_code
            correct = status < 300 if role in allowed else status in (403, NOT_YOURS.get((role, path)))
            cells.append(f"{status}" if correct else f"{status}!")
            if not correct:
                mistakes.append((role, method, path, status))
        lines.append(f"{method + ' ' + path:<52}" + "".join(f"{cell:<10}" for cell in cells))
    with capsys.disabled():
        print("\n\n" + " " * 52 + "".join(f"{role:<10}" for role in seed_data.ROLES))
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
