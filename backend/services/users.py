from psycopg.errors import UniqueViolation

from core.audit import log_action
from core.errors import BadRequest, Conflict, Forbidden, NotFound
from core.rbac import can_all
from core.security import hash_password
from queries import master_data as master_data_q
from queries import users as users_q
from queries.common import insert_row, update_row
from services.changes import find_changes

HINDI_FIRST_ROLES = ("farmer", "operator")


def list_users(conn, search, role):
    return users_q.list_users(conn, search, role)


def get_user(conn, user_id):
    user = users_q.find_user_by_id(conn, user_id)
    if user is None:
        raise NotFound("User not found.")
    return user


def get_role_id(conn, name):
    role = users_q.find_role_by_name(conn, name)
    if role is None:
        raise BadRequest("This role does not exist.")
    return role["id"]


def get_village_id(conn, name):
    if not name or not name.strip():
        return None
    villages = master_data_q.find_villages_by_name(conn, name.strip())
    if not villages:
        raise BadRequest("This village does not exist. Add it first.")
    if len(villages) > 1:
        raise BadRequest("More than one village has this name. Send village_id instead.")
    return villages[0]["id"]


def to_columns(conn, data):
    values = data.model_dump(exclude_unset=True)
    if "role" in values:
        values["role_id"] = get_role_id(conn, values.pop("role"))
    if "village" in values:
        name = values.pop("village")
        if values.get("village_id") is None:
            values["village_id"] = get_village_id(conn, name)
    if values.get("village_id") is not None:
        if master_data_q.find_village(conn, values["village_id"]) is None:
            raise BadRequest("This village does not exist. Add it first.")
    return values


def create_user(conn, current_user, data):
    may_create_anyone = can_all(conn, current_user, "users", "create")
    may_create_farmer = data.role == "farmer" and can_all(conn, current_user, "farmers", "create")
    if not may_create_anyone and not may_create_farmer:
        raise Forbidden("You are not allowed to do this.")

    values = to_columns(conn, data)
    values["password_hash"] = hash_password(values.pop("password"))
    values.setdefault("preferred_lang", "hi" if data.role in HINDI_FIRST_ROLES else "en")
    details = {"name": data.name, "phone": data.phone, "role": data.role}
    try:
        with conn.transaction():
            user_id = insert_row(conn, "users", values)
            log_action(conn, current_user, "users", user_id, "create", details)
    except UniqueViolation:
        raise Conflict("This phone number is already registered.")
    return users_q.find_user_by_id(conn, user_id)


def update_user(conn, current_user, user_id, data):
    before = get_user(conn, user_id)
    if user_id == current_user["id"]:
        if data.is_active is False:
            raise BadRequest("You cannot deactivate your own account.")
        if data.role is not None and data.role != before["role"]:
            raise BadRequest("You cannot change your own role.")

    values = to_columns(conn, data)
    if not values:
        return before
    try:
        with conn.transaction():
            update_row(conn, "users", user_id, values)
            after = users_q.find_user_by_id(conn, user_id)
            changes = find_changes(before, after)
            if changes:
                log_action(conn, current_user, "users", user_id, "update", changes)
    except UniqueViolation:
        raise Conflict("This phone number is already registered.")
    return after


def reset_password(conn, current_user, user_id, password):
    get_user(conn, user_id)
    password_hash = hash_password(password)
    with conn.transaction():
        update_row(conn, "users", user_id, {"password_hash": password_hash})
        log_action(conn, current_user, "users", user_id, "update", {"password": "reset"})
