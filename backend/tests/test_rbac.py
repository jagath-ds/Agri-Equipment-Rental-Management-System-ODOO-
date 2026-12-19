from datetime import timedelta

import pytest
from fastapi import Depends, HTTPException

from core.audit import log_action
from core.rbac import Access, allow, apply_scope
from database import get_db
from main import app
from tests.conftest import PASSWORD


@app.get("/test/bookings/{booking_id}")
def read_booking(booking_id: int, conn=Depends(get_db), access=Depends(allow("bookings", "read"))):
    condition, values = apply_scope("bookings", access)
    row = conn.execute(
        f"SELECT id FROM bookings WHERE id = %s AND {condition}", [booking_id, *values]
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Booking not found.")
    return row


@app.get("/test/users")
def admin_only(access=Depends(allow("users", "read"))):
    return {"ok": True}


def test_login_then_me(t):
    response = t.login("+91 00000-00002", PASSWORD)
    assert response.status_code == 200
    body = response.json()
    assert body["role"]["name"] == "farmer"
    assert "password_hash" not in response.text

    headers = {"Authorization": f"Bearer {body['access_token']}"}
    me = t.client.get("/api/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["user"]["id"] == t.farmer
    assert me.json()["permissions"][0]["module"] == "bookings"
    assert "password_hash" not in me.text


@pytest.mark.parametrize(
    "phone, password",
    [
        ("0000000002", "wrong"),
        ("0000000009", PASSWORD),
        ("' OR '1'='1", PASSWORD),
        ("0000000002", "' OR '1'='1"),
        ("0000000002", "क" * 50),
    ],
)
def test_bad_login_is_401(t, phone, password):
    assert t.login(phone, password).status_code == 401


def test_injection_text_is_only_data(t):
    from queries.users import find_login_by_phone

    assert find_login_by_phone(t.conn, "' OR '1'='1") is None


def test_missing_or_fake_token_is_401(t):
    assert t.client.get("/api/me").status_code == 401
    headers = {"Authorization": "Bearer fake"}
    assert t.client.get("/api/me", headers=headers).status_code == 401


def test_expired_token_is_401(t, monkeypatch):
    monkeypatch.setattr("core.security.TOKEN_HOURS", -1)
    assert t.get("/api/me", t.farmer).status_code == 401


def test_deactivated_user_is_401(t):
    assert t.get("/api/me", t.farmer).status_code == 200
    t.conn.execute("UPDATE users SET is_active = FALSE WHERE id = %s", [t.farmer])
    assert t.get("/api/me", t.farmer).status_code == 401
    assert t.login("0000000002", PASSWORD).status_code == 401


def test_farmer_on_admin_route_is_403(t):
    assert t.get("/test/users", t.admin).status_code == 200
    assert t.get("/test/users", t.farmer).status_code == 403


def test_permission_change_works_at_once(t):
    assert t.get(f"/test/bookings/{t.booking}", t.farmer).status_code == 200
    t.conn.execute(
        "UPDATE permissions SET can_read = FALSE WHERE role_id = %s AND module = 'bookings'",
        [t.roles["farmer"]],
    )
    assert t.get(f"/test/bookings/{t.booking}", t.farmer).status_code == 403


def test_other_farmers_booking_is_404(t):
    path = f"/test/bookings/{t.booking}"
    assert t.get(path, t.farmer).status_code == 200
    assert t.get(path, t.admin).status_code == 200
    assert t.get(path, t.other).status_code == 404


def test_own_scope_without_a_rule_is_403():
    access = Access(user={"id": 1, "role": "farmer"}, scope="own")
    with pytest.raises(HTTPException) as error:
        apply_scope("reports", access)
    assert error.value.status_code == 403


def test_every_own_rows_rule_is_valid_sql(t):
    from core.rbac import OWNER_FILTERS

    tables = {"tools": "tool_rentals", "diesel": "diesel_entries", "jobs": "job_logs"}
    for module, rules in OWNER_FILTERS.items():
        for role in rules:
            condition, values = apply_scope(module, Access({"id": t.farmer, "role": role}, "own"))
            t.conn.execute(f"SELECT 1 FROM {tables.get(module, module)} WHERE {condition}", values)


def test_audit_line_is_saved_in_indian_time(t):
    from decimal import Decimal

    log_action(t.conn, {"id": t.admin}, "bookings", t.booking, "update", {"rate": Decimal("900.50")})
    row = t.conn.execute(
        "SELECT details, created_at FROM audit_logs WHERE user_id = %s", [t.admin]
    ).fetchone()
    assert row["details"] == {"rate": "900.50"}
    assert row["created_at"].utcoffset() == timedelta(hours=5, minutes=30)
