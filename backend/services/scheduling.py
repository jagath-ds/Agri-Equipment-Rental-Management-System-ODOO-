from datetime import date, datetime, time, timedelta

import psycopg

from config import IST
from queries import bookings as bookings_q

WORK_START_HOUR = 6
WORK_END_HOUR = 20
TRAVEL_GAP = timedelta(minutes=30)


def ensure_ist(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=IST)
    return dt.astimezone(IST)


def _is_machine_eligible(m: dict) -> bool:
    if m["status"] == "in_repair":
        return False
    if m["service_due_at_hours"] is not None and m["engine_hours"] >= m["service_due_at_hours"]:
        return False
    return True


def _has_conflict(
    bookings: list[dict],
    start_at: datetime,
    end_at: datetime,
    target_village_id: int,
    *,
    machine_id: int | None = None,
    operator_id: int | None = None,
) -> bool:
    for b in bookings:
        matches_resource = False
        if machine_id is not None and (b["machine_id"] == machine_id or b["tractor_id"] == machine_id):
            matches_resource = True
        if operator_id is not None and b["operator_id"] == operator_id:
            matches_resource = True
        if not matches_resource:
            continue

        gap = TRAVEL_GAP if b["village_id"] != target_village_id else timedelta(0)
        b_start = ensure_ist(b["start_at"])
        b_end = ensure_ist(b["end_at"])
        if b_start < end_at + gap and b_end + gap > start_at:
            return True
    return False


def find_candidate_resources(
    conn: psycopg.Connection,
    machine_type_id: int,
    target_village_id: int,
    start_at: datetime,
    end_at: datetime,
    exclude_booking_id: int | None = None,
) -> tuple[int, int | None, int] | None:
    """Return (machine_id, tractor_id, operator_id) if a free combination exists."""
    start_at = ensure_ist(start_at)
    end_at = ensure_ist(end_at)

    m_type = bookings_q.get_machine_type(conn, machine_type_id)
    if not m_type or m_type["is_small_tool"]:
        return None

    machines = bookings_q.get_eligible_machines(conn, machine_type_id)
    if not machines:
        return None

    tractors: list[dict] = []
    if m_type["needs_tractor"]:
        tractors = bookings_q.get_eligible_tractors(conn)
        if not tractors:
            return None

    operators = bookings_q.get_eligible_operators(conn)
    if not operators:
        return None

    bookings = bookings_q.get_active_bookings_in_window(
        conn,
        start_at - TRAVEL_GAP,
        end_at + TRAVEL_GAP,
        exclude_booking_id=exclude_booking_id,
    )

    free_machine = next(
        (m for m in machines if not _has_conflict(bookings, start_at, end_at, target_village_id, machine_id=m["id"])),
        None,
    )
    if not free_machine:
        return None

    free_tractor_id: int | None = None
    if m_type["needs_tractor"]:
        free_tractor = next(
            (
                t
                for t in tractors
                if t["id"] != free_machine["id"]
                and not _has_conflict(bookings, start_at, end_at, target_village_id, machine_id=t["id"])
            ),
            None,
        )
        if not free_tractor:
            return None
        free_tractor_id = free_tractor["id"]

    free_operator = next(
        (op for op in operators if not _has_conflict(bookings, start_at, end_at, target_village_id, operator_id=op["id"])),
        None,
    )
    if not free_operator:
        return None

    return free_machine["id"], free_tractor_id, free_operator["id"]


def find_available_slots(
    conn: psycopg.Connection,
    machine_type_id: int,
    field_id: int,
    target_date: date,
    duration_hours: int,
    step_minutes: int = 60,
) -> list[dict]:
    field = bookings_q.get_field_by_id(conn, field_id)
    if not field or duration_hours <= 0:
        return []

    slots: list[dict] = []
    cursor = datetime.combine(target_date, time(WORK_START_HOUR, 0), tzinfo=IST)
    day_end = datetime.combine(target_date, time(WORK_END_HOUR, 0), tzinfo=IST)
    duration = timedelta(hours=duration_hours)
    step = timedelta(minutes=step_minutes)
    now = datetime.now(IST)

    while cursor + duration <= day_end:
        slot_end = cursor + duration
        candidate = None
        if cursor > now:
            candidate = find_candidate_resources(conn, machine_type_id, field["village_id"], cursor, slot_end)
        if candidate is not None:
            machine_id, tractor_id, operator_id = candidate
            slots.append(
                {
                    "start_at": cursor,
                    "end_at": slot_end,
                    "machine_id": machine_id,
                    "tractor_id": tractor_id,
                    "operator_id": operator_id,
                }
            )
        cursor += step

    return slots


def lock_and_verify_resources(
    conn: psycopg.Connection,
    machine_id: int,
    tractor_id: int | None,
    operator_id: int,
    target_village_id: int,
    start_at: datetime,
    end_at: datetime,
    exclude_booking_id: int | None = None,
) -> bool:
    """Lock machine/tractor/operator rows with FOR UPDATE and re-check overlap."""
    start_at = ensure_ist(start_at)
    end_at = ensure_ist(end_at)

    machine_ids = [machine_id] + ([tractor_id] if tractor_id else [])
    locked_machines = bookings_q.lock_machines_for_update(conn, machine_ids)
    if len(locked_machines) != len(machine_ids) or not all(_is_machine_eligible(m) for m in locked_machines):
        return False

    locked_op = bookings_q.lock_operator_for_update(conn, operator_id)
    if not locked_op:
        return False

    active = bookings_q.get_locked_conflicts(
        conn,
        machine_ids,
        operator_id,
        start_at - TRAVEL_GAP,
        end_at + TRAVEL_GAP,
        exclude_booking_id=exclude_booking_id,
    )
    if _has_conflict(active, start_at, end_at, target_village_id, machine_id=machine_id, operator_id=operator_id):
        return False
    if tractor_id and _has_conflict(active, start_at, end_at, target_village_id, machine_id=tractor_id):
        return False
    return True


def find_next_free_slot(
    conn: psycopg.Connection,
    machine_type_id: int,
    field_id: int,
    after_dt: datetime,
    duration_hours: int,
) -> dict | None:
    after_dt = ensure_ist(after_dt)
    for offset in range(3):
        day = after_dt.date() + timedelta(days=offset)
        for slot in find_available_slots(conn, machine_type_id, field_id, day, duration_hours):
            if slot["start_at"] >= after_dt:
                return {"start_at": slot["start_at"].isoformat(), "end_at": slot["end_at"].isoformat()}
    return None
