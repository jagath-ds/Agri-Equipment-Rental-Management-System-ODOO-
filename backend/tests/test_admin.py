import pytest

NEW_USER = {
    "name": "New Person", "phone": "+91 00000 00011", "village": "testpur",
    "role": "staff", "password": "password",
}


def permission(module, **changes):
    row = {
        "module": module, "can_create": True, "can_read": True,
        "can_update": True, "can_delete": False, "scope": "all",
    }
    return {**row, **changes}


def save(t, role, *rows):
    return t.call("PUT", f"/api/permissions/{role}", t.admin, {"permissions": list(rows)})


def test_create_user_then_login(t):
    response = t.call("POST", "/api/users", t.admin, NEW_USER)
    assert response.status_code == 201
    user = response.json()
    assert (user["phone"], user["village"], user["role"]) == ("0000000011", "Testpur", "staff")
    assert user["preferred_lang"] == "en"
    assert "password" not in response.text
    log = t.last_log()
    assert (log["module"], log["action"], log["record_id"]) == ("users", "create", user["id"])
    assert "password" not in str(log["details"])
    assert t.login("0000000011", "password").status_code == 200


@pytest.mark.parametrize(
    "changes, status",
    [
        ({"phone": "0000000002"}, 409),
        ({"phone": "12345"}, 422),
        ({"role": "king"}, 400),
        ({"village": "Nowhere"}, 400),
        ({"village_id": 2147483647}, 400),
        ({"password": "123"}, 422),
        ({"password": "क" * 30}, 422),
        ({"name": "   "}, 422),
        ({"name": "bad\x00name"}, 400),
    ],
)
def test_bad_new_user_is_rejected_with_a_message(t, changes, status):
    response = t.call("POST", "/api/users", t.admin, {**NEW_USER, **changes})
    assert response.status_code == status
    assert isinstance(response.json()["detail"], str)


def test_staff_may_create_only_farmers(t):
    assert t.call("POST", "/api/users", t.staff, {**NEW_USER, "role": "farmer"}).status_code == 201
    admin = {**NEW_USER, "role": "admin", "phone": "0000000012"}
    assert t.call("POST", "/api/users", t.staff, admin).status_code == 403
    assert t.call("POST", "/api/users", t.farmer, {**NEW_USER, "role": "farmer"}).status_code == 403


def test_search_and_filter_users(t):
    def ids(query):
        return [user["id"] for user in t.get(f"/api/users?{query}", t.admin).json()]

    assert ids("search=0000000003") == [t.other]
    assert ids("search=other farmer") == [t.other]
    assert t.staff not in ids("role=farmer")
    assert ids("search=' OR '1'='1") == []
    assert t.get("/api/users", t.staff).status_code == 403


def test_update_and_deactivate_user(t):
    path = f"/api/users/{t.farmer}"
    response = t.call("PATCH", path, t.admin, {"name": "Renamed", "is_active": False})
    assert response.json()["is_active"] is False
    assert t.last_log()["details"]["name"] == {"old": "Test Farmer", "new": "Renamed"}
    assert t.get("/api/me", t.farmer).status_code == 401
    assert t.call("PATCH", path, t.admin, {"name": None}).status_code == 422
    assert t.call("PATCH", path, t.admin, {"phone": "0000000003"}).status_code == 409
    assert t.call("PATCH", "/api/users/2147483647", t.admin, {"name": "X"}).status_code == 404


def test_admin_cannot_lock_themselves_out(t):
    path = f"/api/users/{t.admin}"
    assert t.call("PATCH", path, t.admin, {"is_active": False}).status_code == 400
    assert t.call("PATCH", path, t.admin, {"role": "farmer"}).status_code == 400


def test_reset_password(t):
    path = f"/api/users/{t.farmer}/reset-password"
    assert t.call("POST", path, t.admin, {"password": "new-pass"}).status_code == 204
    assert t.login("0000000002", "new-pass").status_code == 200
    assert "new-pass" not in str(t.last_log()["details"])
    assert t.call("POST", path, t.staff, {"password": "new-pass"}).status_code == 403


def test_grid_shows_every_module_for_every_role(t):
    grid = t.get("/api/permissions", t.admin).json()
    assert len(grid["modules"]) == 17
    assert [row["module"] for row in grid["roles"]["farmer"]] == grid["modules"]


def test_unticking_a_permission_works_at_once_and_is_logged(t):
    assert t.get("/api/machines", t.staff).status_code == 200
    row = permission("machines", can_create=False, can_read=False)
    assert save(t, "staff", row).status_code == 200
    assert t.get("/api/machines", t.staff).status_code == 403
    details = t.last_log()["details"]
    assert details["role"] == "staff"
    assert details["changes"] == {"can_read": {"old": True, "new": False}}


def test_saving_one_module_keeps_the_others(t):
    save(t, "staff", permission("diesel"))
    assert t.get("/api/machines", t.staff).status_code == 200


@pytest.mark.parametrize(
    "role, row",
    [
        ("admin", permission("permissions", can_update=False)),
        ("admin", permission("users", can_read=False)),
        ("admin", permission("permissions", scope="own")),
        ("farmer", permission("logs", can_delete=True)),
        ("staff", permission("spaceships")),
    ],
)
def test_dangerous_permission_changes_are_refused(t, role, row):
    assert save(t, role, row).status_code == 400


def test_a_bad_row_saves_nothing(t):
    response = save(t, "staff", permission("diesel"), permission("logs", can_delete=True))
    assert response.status_code == 400
    grid = t.get("/api/permissions", t.admin).json()
    diesel = next(row for row in grid["roles"]["staff"] if row["module"] == "diesel")
    assert diesel["can_read"] is False


def test_own_scope_does_not_open_admin_lists(t):
    save(t, "staff", permission("users", scope="own"))
    assert t.get("/api/users", t.staff).status_code == 403


def test_new_rate_does_not_change_old_bookings(t):
    path = f"/api/machine-types/{t.machine_type}"
    assert t.call("PATCH", path, t.admin, {"rate": 1200.5}).json()["rate"] == 1200.5
    booking = t.conn.execute("SELECT rate FROM bookings WHERE id = %s", [t.booking]).fetchone()
    assert booking["rate"] == 1000
    assert t.call("PATCH", path, t.admin, {"rate": -5}).status_code == 422
    assert t.call("PATCH", path, t.staff, {"rate": 1}).status_code == 403


def test_staff_may_change_only_machine_status(t):
    path = f"/api/machines/{t.machine}"
    assert t.call("PATCH", path, t.staff, {"status": "in_repair"}).json()["status"] == "in_repair"
    assert t.call("PATCH", path, t.staff, {"engine_hours": 1}).status_code == 403
    assert t.call("PATCH", path, t.staff, {"status": "flying"}).status_code == 422


def test_service_warning_and_mark_serviced(t):
    machines = t.get("/api/machines", t.staff).json()
    machine = next(row for row in machines if row["id"] == t.machine)
    assert machine["service_warning"] is True
    path = f"/api/machines/{t.machine}"
    machine = t.call("PATCH", path, t.staff, {"mark_serviced": True}).json()
    assert (machine["service_due_at_hours"], machine["service_warning"]) == (395, False)


def test_create_and_delete_machine(t):
    new = {"type_id": t.machine_type, "code": "test-02", "engine_hours": 50}
    machine = t.call("POST", "/api/machines", t.admin, new).json()
    assert (machine["code"], machine["service_due_at_hours"]) == ("TEST-02", 250)
    assert t.call("POST", "/api/machines", t.admin, new).status_code == 409
    missing_type = {**new, "code": "TEST-03", "type_id": 2147483647}
    assert t.call("POST", "/api/machines", t.admin, missing_type).status_code == 400
    assert t.call("DELETE", f"/api/machines/{machine['id']}", t.admin).status_code == 204
    assert t.call("DELETE", f"/api/machines/{t.machine}", t.admin).status_code == 409


def test_villages(t):
    new = {"name": "Newpur", "district": "Dhar", "bigha_to_acre": 0.5}
    village = t.call("POST", "/api/villages", t.admin, new).json()
    path = f"/api/villages/{village['id']}"
    assert t.call("PATCH", path, t.admin, {"bigha_to_acre": 0.61}).json()["bigha_to_acre"] == 0.61
    assert village["id"] in [row["id"] for row in t.get("/api/villages", t.farmer).json()]
    assert t.call("POST", "/api/villages", t.staff, new).status_code == 403
    assert t.call("DELETE", path, t.admin).status_code == 204
    assert t.call("DELETE", f"/api/villages/{t.village}", t.admin).status_code == 409


def test_audit_log_filters(t):
    t.call("POST", "/api/users", t.admin, NEW_USER)

    def rows(query):
        return t.get(f"/api/audit-logs?user_id={t.admin}&{query}", t.admin).json()

    assert rows("module=users")[0]["user_name"] == "Test Admin"
    assert rows("module=villages") == []
    assert rows("from_date=2999-01-01") == []
    assert rows("to_date=2000-01-01") == []
    today = t.conn.execute("SELECT CURRENT_DATE AS day").fetchone()["day"]
    assert len(rows(f"from_date={today}&to_date={today}")) == 1
    assert rows("page=2") == []
    assert t.get("/api/audit-logs", t.staff).status_code == 403


def test_sms_log_and_system_status(t):
    before = t.get("/api/system/status", t.admin).json()
    t.conn.execute(
        "INSERT INTO sms_messages (direction, phone, text, status, error) "
        "VALUES ('out', '0000000002', 'hi', 'failed', 'no signal')"
    )
    rows = t.get("/api/sms-messages?status=failed&phone=0000000002", t.admin).json()
    assert [row["error"] for row in rows] == ["no signal"]
    assert t.get("/api/sms-messages?direction=in&phone=0000000002", t.admin).json() == []
    after = t.get("/api/system/status", t.admin).json()
    assert after["db_connected"] is True
    assert after["failed_sms_count"] == before["failed_sms_count"] + 1
    assert after["recent_errors"][0]["error"] == "no signal"
    assert after["bookings_today"] >= 1
    assert after["users_by_role"]["admin"] >= 1
    assert t.get("/api/system/status", t.farmer).status_code == 403
