"""Bridge Member 3 services to Member 1's shared ``log_action`` helper."""

from collections.abc import Callable

from backend.repositories.member3.audit import write_audit as write_member3_audit


def log_member3_action(
    conn,
    actor_id: int,
    module: str,
    record_id: int,
    action: str,
    details: dict,
    *,
    shared_log_action: Callable | None = None,
):
    """Use the shared helper when wired by the authenticated API layer.

    The local repository fallback keeps isolated business/service tests usable;
    mounted API routes pass Member 1's ``core.audit.log_action`` explicitly.
    """
    if shared_log_action is None:
        return write_member3_audit(conn, actor_id, module, record_id, action, details)
    return shared_log_action(conn, {"id": actor_id}, module, record_id, action, details)
