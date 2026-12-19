"""Thin adapter for Member 2's machine-breakdown notification hook."""

from collections.abc import Callable


def notify_breakdown(conn, machine_id: int, trigger_repair_alerts: Callable[[object, int], int]) -> int:
    """Delegate notifications; Member 3 does not create notification records."""
    return trigger_repair_alerts(conn, machine_id)
