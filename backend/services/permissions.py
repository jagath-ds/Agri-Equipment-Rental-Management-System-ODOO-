from core.audit import log_action
from core.errors import BadRequest, NotFound
from core.rbac import MODULES
from queries import permissions as permissions_q
from queries import users as users_q
from services.changes import find_changes

ADMIN_MUST_KEEP = ("permissions", "users")


def empty_permission(module):
    return {
        "module": module, "can_create": False, "can_read": False,
        "can_update": False, "can_delete": False, "scope": "own",
    }


def role_rows(conn, role_id):
    saved = {row["module"]: row for row in permissions_q.list_permissions(conn, role_id)}
    return [saved.get(module) or empty_permission(module) for module in MODULES]


def get_grid(conn):
    roles = {role["name"]: role_rows(conn, role["id"]) for role in permissions_q.list_roles(conn)}
    return {"modules": MODULES, "roles": roles}


def check_rules(role_name, rows):
    modules = [row["module"] for row in rows]
    if len(modules) != len(set(modules)):
        raise BadRequest("The same module was sent twice.")
    for row in rows:
        module = row["module"]
        if module not in MODULES:
            raise BadRequest(f"Unknown module: {module}")
        if module == "logs" and row["can_delete"]:
            raise BadRequest("Nobody may delete logs.")
        keeps_access = row["can_read"] and row["can_update"] and row["scope"] == "all"
        if role_name == "admin" and module in ADMIN_MUST_KEEP and not keeps_access:
            raise BadRequest(f"Admin must keep read and update on {module}, or nobody could undo it.")


def save_role(conn, current_user, role_name, rows):
    role = users_q.find_role_by_name(conn, role_name)
    if role is None:
        raise NotFound("Role not found.")
    check_rules(role_name, rows)

    before = {row["module"]: row for row in role_rows(conn, role["id"])}
    with conn.transaction():
        for row in rows:
            changes = find_changes(before[row["module"]], row)
            if not changes:
                continue
            permission_id = permissions_q.save_permission(conn, role["id"], row)
            details = {"role": role_name, "module": row["module"], "changes": changes}
            log_action(conn, current_user, "permissions", permission_id, "update", details)
    return {"role": role_name, "permissions": role_rows(conn, role["id"])}
