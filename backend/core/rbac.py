import logging
from dataclasses import dataclass

from fastapi import Depends, HTTPException

from core.deps import get_current_user
from database import get_db
from queries import permissions as permissions_q

logger = logging.getLogger(__name__)

ACTIONS = ("create", "read", "update", "delete")

MODULES = (
    "bookings", "fields", "farmers", "callbacks", "machines", "tools", "jobs",
    "diesel", "repairs", "bills", "payments", "notifications", "finances",
    "reports", "users", "permissions", "logs",
)

OWNER_FILTERS = {
    "bookings": {
        "farmer": "bookings.farmer_id = %s",
        "operator": "bookings.operator_id = %s",
    },
    "fields": {"farmer": "fields.farmer_id = %s"},
    "bills": {"farmer": "bills.farmer_id = %s"},
    "tools": {"farmer": "tool_rentals.farmer_id = %s"},
    "diesel": {"operator": "diesel_entries.added_by = %s"},
    "repairs": {"operator": "repairs.reported_by = %s"},
    "callbacks": {"staff": "callbacks.created_by = %s"},
    "notifications": {
        "farmer": "notifications.user_id = %s",
        "operator": "notifications.user_id = %s",
    },
    "payments": {
        "farmer": "payments.bill_id IN (SELECT id FROM bills WHERE farmer_id = %s)",
    },
    "jobs": {
        "operator": "job_logs.booking_id IN (SELECT id FROM bookings WHERE operator_id = %s)",
    },
}


@dataclass
class Access:
    user: dict
    scope: str


def find_access(conn, user, module, action):
    permission = permissions_q.find_permission(conn, user["role_id"], module)
    if permission is None or not permission[f"can_{action}"]:
        return None
    return Access(user=user, scope=permission["scope"])


def require_access(conn, user, module, action):
    access = find_access(conn, user, module, action)
    if access is None:
        raise HTTPException(403, "You are not allowed to do this.")
    return access


def allow(module, action):
    if action not in ACTIONS:
        raise ValueError(f"Unknown action: {action}")

    def check(user=Depends(get_current_user), conn=Depends(get_db)):
        return require_access(conn, user, module, action)

    return check


def allow_all(module, action):
    def check(access=Depends(allow(module, action))):
        if access.scope != "all":
            raise HTTPException(403, "You are not allowed to do this.")
        return access

    return check


def can_all(conn, user, module, action):
    access = find_access(conn, user, module, action)
    return access is not None and access.scope == "all"


def own_id(module, access):
    if access.scope == "all":
        return None
    if access.user["role"] not in OWNER_FILTERS.get(module, {}):
        logger.warning("No own-rows rule for module=%s role=%s", module, access.user["role"])
        raise HTTPException(403, "You are not allowed to do this.")
    return access.user["id"]


def apply_scope(module, access):
    user_id = own_id(module, access)
    if user_id is None:
        return "TRUE", []
    return OWNER_FILTERS[module][access.user["role"]], [user_id]
