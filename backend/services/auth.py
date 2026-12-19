from core.security import create_token, verify_password
from queries import permissions as permissions_q
from queries import users as users_q
from schemas.common import clean_phone


def role_of(user):
    return {"id": user["role_id"], "name": user["role"]}


def login(conn, phone, password):
    account = users_q.find_login_by_phone(conn, clean_phone(phone))
    if account is None or not account["is_active"]:
        return None
    if not verify_password(password, account["password_hash"]):
        return None

    user = users_q.find_user_by_id(conn, account["id"])
    return {"access_token": create_token(user["id"]), "user": user, "role": role_of(user)}


def describe_me(conn, user):
    permissions = permissions_q.list_permissions(conn, user["role_id"])
    return {"user": user, "role": role_of(user), "permissions": permissions}
