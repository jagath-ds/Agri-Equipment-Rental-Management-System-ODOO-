import secrets

from core.rbac import require_access
from queries import users as users_q
from schemas.field import FieldCreate
from schemas.user import UserCreate
from services.fields import create_field
from services.users import create_user


def describe(farmer):
    return {**farmer, "village_name": farmer["village"]}


def list_farmers(conn, search):
    return [describe(row) for row in users_q.list_users(conn, search, "farmer") if row["is_active"]]


def create_farmer(conn, user, data):
    pin = f"{secrets.randbelow(10**6):06d}"
    account = UserCreate(
        name=data.name, name_hi=data.name_hi, phone=data.phone, role="farmer",
        village_id=data.village_id, password=pin, preferred_lang=data.preferred_lang,
    )
    with conn.transaction():
        farmer = create_user(conn, user, account)
        if data.field_name:
            require_access(conn, user, "fields", "create")
            field = FieldCreate(
                village_id=data.village_id, name=data.field_name, size=data.size, unit=data.unit
            )
            create_field(conn, user, farmer["id"], field)
    return {**describe(farmer), "pin": pin}
