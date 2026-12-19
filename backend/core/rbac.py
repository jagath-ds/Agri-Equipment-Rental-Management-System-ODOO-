import logging
from dataclasses import dataclass

from fastapi import Depends, HTTPException

from core.deps import get_current_user
from database import get_db
from queries import permissions as permissions_q

logger = logging.getLogger(__name__)

ACTIONS = ("create", "read", "update", "delete")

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


def allow(module, action):
    if action not in ACTIONS:
        raise ValueError(f"Unknown action: {action}")

    def check(user=Depends(get_current_user), conn=Depends(get_db)):
        permission = permissions_q.find_permission(conn, user["role_id"], module)
        if permission is None or not permission[f"can_{action}"]:
            raise HTTPException(403, "You are not allowed to do this.")
        return Access(user=user, scope=permission["scope"])

    return check


def apply_scope(module, access):
    if access.scope == "all":
        return "TRUE", []

    condition = OWNER_FILTERS.get(module, {}).get(access.user["role"])
    if condition is None:
        logger.warning("No own-rows rule for module=%s role=%s", module, access.user["role"])
        raise HTTPException(403, "You are not allowed to do this.")
    return condition, [access.user["id"]]
