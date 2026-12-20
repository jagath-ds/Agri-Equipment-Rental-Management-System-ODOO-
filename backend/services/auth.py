from psycopg.errors import UniqueViolation

from core.audit import log_action
from core.errors import BadRequest, Conflict
from core.security import create_token, hash_password, verify_password
from queries import master_data as master_data_q
from queries import permissions as permissions_q
from queries import users as users_q
from queries.common import insert_row
from schemas.common import clean_phone


def role_of(user):
    return {"id": user["role_id"], "name": user["role"]}


def list_public_villages(conn):
    return master_data_q.list_villages(conn)


def login(conn, phone, password):
    account = users_q.find_login_by_phone(conn, clean_phone(phone))
    if account is None or not account["is_active"]:
        return None
    if not verify_password(password, account["password_hash"]):
        return None

    user = users_q.find_user_by_id(conn, account["id"])
    return {"access_token": create_token(user["id"]), "user": user, "role": role_of(user)}


def register_farmer(conn, data):
    role = users_q.find_role_by_name(conn, "farmer")
    if role is None:
        raise BadRequest("Farmer role is not configured.")
    if master_data_q.find_village(conn, data.village_id) is None:
        raise BadRequest("Choose a valid village.")

    values = {
        "name": data.name,
        "name_hi": data.name_hi,
        "phone": data.phone,
        "password_hash": hash_password(data.password),
        "role_id": role["id"],
        "village_id": data.village_id,
        "preferred_lang": data.preferred_lang,
        "group_discount_pct": 0,
        "is_active": True,
    }
    try:
        with conn.transaction():
            user_id = insert_row(conn, "users", values)
            user = users_q.find_user_by_id(conn, user_id)
            details = {"name": data.name, "phone": data.phone, "role": "farmer", "source": "self_register"}
            log_action(conn, user, "users", user_id, "create", details)
    except UniqueViolation:
        raise Conflict("This phone number is already registered.")
    return {"access_token": create_token(user["id"]), "user": user, "role": role_of(user)}


def describe_me(conn, user):
    permissions = permissions_q.list_permissions(conn, user["role_id"])
    return {"user": user, "role": role_of(user), "permissions": permissions}
